"""[L0] 不访问外部系统的常量、状态和结果模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


ORIGINAL_SHA256 = "29AAC14ECA91AA8FE3D44207212078599800509D3381123FD0DEF34D0B19B33A"
PATCHED_SHA256 = "37E73E116F866615BBB8E1F3DDF731798167F51C00E6782E89DC1AAF9F9FD340"

CHECK_CONTEXT_SUFFIX = bytes.fromhex("4C896C2448488D05")
ORIGINAL_BYTES = bytes.fromhex("0FB6D8")
PATCH_BYTES = bytes.fromhex("B30190")
ORIGINAL_PATTERN = ORIGINAL_BYTES + CHECK_CONTEXT_SUFFIX
PATCHED_PATTERN = PATCH_BYTES + CHECK_CONTEXT_SUFFIX

STATE_DIR_NAME = ".snipaste-one-click"
MANIFEST_NAME = "manifest.json"


class PatchState(str, Enum):
    ORIGINAL = "original"
    PATCHED = "patched"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class PatchInspection:
    path: Path
    sha256: str
    state: PatchState
    offset: int | None
    reason: str


@dataclass(frozen=True)
class PatchResult:
    inspection: PatchInspection
    changed: bool
    backup_path: Path | None = None
    manifest_path: Path | None = None


@dataclass(frozen=True)
class LicenseArtifact:
    code: str
    name: str
    workgroup: str
    machine_id: str
    payload: dict[str, Any] = field(repr=False)


@dataclass(frozen=True)
class ActivationResult:
    success: bool
    already_activated: bool
    detail: str
    diagnostics: tuple[str, ...] = ()


@dataclass(frozen=True)
class WorkflowOptions:
    target: Path | None
    name: str
    dry_run: bool = False
    rollback: bool = False
    no_ui: bool = False
    timeout_seconds: float = 15.0


@dataclass(frozen=True)
class WorkflowResult:
    success: bool
    detail: str
    target: Path | None = None
    patch_changed: bool = False
    already_activated: bool = False
    backup_path: Path | None = None
    serial_copied: bool = False
