"""[L1] 已知样本的检查、原子 patch、备份与回滚。"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from .L0_models import (
    MANIFEST_NAME,
    ORIGINAL_BYTES,
    ORIGINAL_PATTERN,
    ORIGINAL_SHA256,
    PATCH_BYTES,
    PATCHED_PATTERN,
    PATCHED_SHA256,
    STATE_DIR_NAME,
    PatchInspection,
    PatchResult,
    PatchState,
)


class PatchError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _find_all(data: bytes, pattern: bytes) -> list[int]:
    matches: list[int] = []
    start = 0
    while (offset := data.find(pattern, start)) >= 0:
        matches.append(offset)
        start = offset + 1
    return matches


class BinaryPatcher:
    def inspect(self, path: Path) -> PatchInspection:
        path = path.resolve()
        if not path.is_file():
            return PatchInspection(path, "", PatchState.UNSUPPORTED, None, "目标文件不存在")

        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest().upper()
        original_matches = _find_all(data, ORIGINAL_PATTERN)
        patched_matches = _find_all(data, PATCHED_PATTERN)

        if digest == ORIGINAL_SHA256 and len(original_matches) == 1:
            return PatchInspection(
                path, digest, PatchState.ORIGINAL, original_matches[0], "已识别 v2.11.3 原始样本"
            )
        if digest == PATCHED_SHA256 and len(patched_matches) == 1:
            return PatchInspection(
                path, digest, PatchState.PATCHED, patched_matches[0], "目标已经 patch"
            )

        evidence = (
            f"原始特征={len(original_matches)}，补丁特征={len(patched_matches)}，"
            f"SHA-256={digest or 'N/A'}"
        )
        return PatchInspection(path, digest, PatchState.UNSUPPORTED, None, evidence)

    def apply(self, path: Path) -> PatchResult:
        inspection = self.inspect(path)
        if inspection.state is PatchState.PATCHED:
            return PatchResult(inspection=inspection, changed=False)
        if inspection.state is not PatchState.ORIGINAL or inspection.offset is None:
            raise PatchError(f"目标版本不受支持：{inspection.reason}")

        target = inspection.path
        backup_dir = self._new_backup_dir(target)
        backup_path = backup_dir / target.name
        manifest_path = backup_dir / MANIFEST_NAME
        shutil.copy2(target, backup_path)
        if sha256_file(backup_path) != ORIGINAL_SHA256:
            raise PatchError("备份 SHA-256 复验失败，已停止写入")

        manifest = {
            "schema": 1,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "target": str(target),
            "backup": str(backup_path),
            "offset": inspection.offset,
            "original_bytes": ORIGINAL_BYTES.hex().upper(),
            "patch_bytes": PATCH_BYTES.hex().upper(),
            "original_sha256": ORIGINAL_SHA256,
            "patched_sha256": PATCHED_SHA256,
        }
        self._write_json_atomic(manifest_path, manifest)

        data = bytearray(target.read_bytes())
        current = bytes(data[inspection.offset : inspection.offset + len(ORIGINAL_BYTES)])
        if current != ORIGINAL_BYTES:
            raise PatchError("写入前原始字节复验失败")
        data[inspection.offset : inspection.offset + len(PATCH_BYTES)] = PATCH_BYTES
        self._replace_bytes_atomic(target, bytes(data))

        patched = self.inspect(target)
        if patched.state is not PatchState.PATCHED:
            self._restore_from_backup(target, backup_path)
            raise PatchError("patch 后哈希复验失败，已自动恢复备份")
        return PatchResult(patched, True, backup_path, manifest_path)

    def rollback_latest(self, path: Path) -> PatchResult:
        target = path.resolve()
        manifests = sorted(
            (target.parent / STATE_DIR_NAME / "backups").glob(f"*/{MANIFEST_NAME}"),
            reverse=True,
        )
        if not manifests:
            raise PatchError("没有找到可用的备份清单")
        manifest_path = manifests[0]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        backup = Path(manifest["backup"])
        if not backup.is_file() or sha256_file(backup) != manifest["original_sha256"]:
            raise PatchError("备份文件缺失或哈希不匹配")

        current = self.inspect(target)
        if current.sha256 == manifest["original_sha256"]:
            return PatchResult(current, False, backup, manifest_path)
        if current.sha256 != manifest["patched_sha256"]:
            raise PatchError("当前目标不等于清单记录的补丁版，停止覆盖")

        self._restore_from_backup(target, backup)
        restored = self.inspect(target)
        if restored.state is not PatchState.ORIGINAL:
            raise PatchError("回滚后原始哈希复验失败")
        return PatchResult(restored, True, backup, manifest_path)

    @staticmethod
    def _new_backup_dir(target: Path) -> Path:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup_dir = target.parent / STATE_DIR_NAME / "backups" / stamp
        backup_dir.mkdir(parents=True, exist_ok=False)
        return backup_dir

    @staticmethod
    def _replace_bytes_atomic(target: Path, data: bytes) -> None:
        stat = target.stat()
        fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temp_name, stat.st_mode)
            os.replace(temp_name, target)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    @classmethod
    def _restore_from_backup(cls, target: Path, backup: Path) -> None:
        cls._replace_bytes_atomic(target, backup.read_bytes())
        shutil.copystat(backup, target)

    @staticmethod
    def _write_json_atomic(path: Path, value: dict[str, object]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, path)
