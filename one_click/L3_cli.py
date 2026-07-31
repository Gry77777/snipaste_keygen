"""[L3] 命令行、UAC、日志和消息框入口。"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .L0_models import STATE_DIR_NAME, WorkflowOptions
from .L2_workflow import ActivationWorkflow


def application_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def is_admin() -> bool:
    return os.name == "nt" and bool(ctypes.windll.shell32.IsUserAnAdmin())


def relaunch_as_admin() -> bool:
    if getattr(sys, "frozen", False):
        executable = sys.executable
        arguments = subprocess.list2cmdline(sys.argv[1:] + ["--elevated"])
    else:
        executable = sys.executable
        arguments = subprocess.list2cmdline([str(Path(sys.argv[0]).resolve())] + sys.argv[1:] + ["--elevated"])
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", executable, arguments, str(application_root()), 1
    )
    return result > 32


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Snipaste v2.11.3 本地样本一键流程")
    parser.add_argument("--target", type=Path, help="Snipaste.exe 或所在目录")
    parser.add_argument("--name", default=os.environ.get("SNIPASTE_LICENSE_NAME", "ikun"))
    parser.add_argument("--dry-run", action="store_true", help="仅检查，不修改或启动")
    parser.add_argument("--rollback", action="store_true", help="恢复最近一次备份")
    parser.add_argument("--no-ui", action="store_true", help="只复制授权码，不操作窗口")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--message-box", action="store_true", help="结束时显示结果消息框")
    parser.add_argument("--no-elevate", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--elevated", action="store_true", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    supplied_argv = list(sys.argv[1:] if argv is None else argv)
    args = build_parser().parse_args(supplied_argv)
    if _is_frozen_double_click(supplied_argv):
        args.message_box = True
    if os.name != "nt":
        print("[失败] 此入口仅支持 Windows。")
        return 2
    if not args.dry_run and not args.no_elevate and not is_admin():
        if not relaunch_as_admin():
            print("[失败] 管理员启动请求未完成。")
            return 3
        return 0

    events: list[str] = []

    def emit(message: str) -> None:
        line = f"[{datetime.now():%H:%M:%S}] {message}"
        events.append(line)
        print(line, flush=True)

    roots = _candidate_roots(application_root())
    options = WorkflowOptions(
        target=args.target,
        name=args.name,
        dry_run=args.dry_run,
        rollback=args.rollback,
        no_ui=args.no_ui,
        timeout_seconds=max(2.0, args.timeout),
    )
    result = ActivationWorkflow(emit=emit).run(options, roots)
    status = "成功" if result.success else "失败"
    emit(f"{status}：{result.detail}")
    if result.backup_path:
        emit(f"备份：{result.backup_path}")
    if result.serial_copied:
        emit("授权码已复制到剪贴板。")
    log_path = _write_log(result.target, application_root(), events, result)
    if log_path:
        emit(f"运行日志：{log_path}")
    if args.message_box:
        message = result.detail
        if log_path:
            message += f"\n\n运行日志：{log_path}"
        _message_box(status, message, result.success)
    return 0 if result.success else 1


def _candidate_roots(root: Path) -> list[Path]:
    values = [
        Path.cwd(),
        root,
        root.parent,
        Path(os.environ.get("LOCALAPPDATA", "")) / "Snipaste",
        Path(os.environ.get("ProgramFiles", "")) / "Snipaste",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Snipaste",
    ]
    return [path.resolve() for path in values if str(path) and path.exists()]


def _is_frozen_double_click(supplied_argv: list[str]) -> bool:
    return bool(getattr(sys, "frozen", False) and not supplied_argv)


def _write_log(
    target: Path | None,
    fallback_root: Path,
    events: list[str],
    result: object,
) -> Path | None:
    roots = [_log_root(target), fallback_root]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        roots.append(Path(local_app_data) / "SnipasteOneClick")

    payload = {
        "finished_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "events": events,
        "result": {
            "success": getattr(result, "success", False),
            "detail": getattr(result, "detail", ""),
            "patch_changed": getattr(result, "patch_changed", False),
            "already_activated": getattr(result, "already_activated", False),
        },
    }
    for root in (path for path in roots if path is not None):
        try:
            state = root / STATE_DIR_NAME
            state.mkdir(parents=True, exist_ok=True)
            log_path = state / "last-run.json"
            log_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            return log_path
        except OSError:
            continue
    return None


def _log_root(target: Path | None) -> Path | None:
    if target is None:
        return None
    expanded = target.expanduser()
    return expanded if expanded.is_dir() else expanded.parent


def _message_box(title: str, message: str, success: bool) -> None:
    flags = 0x40 if success else 0x10
    ctypes.windll.user32.MessageBoxW(None, message, f"Snipaste 一键流程 - {title}", flags)


if __name__ == "__main__":
    raise SystemExit(main())
