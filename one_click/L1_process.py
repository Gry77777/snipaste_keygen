"""[L1] Windows 进程发现和 Snipaste 官方命令行适配。"""

from __future__ import annotations

import ctypes
import subprocess
import time
from ctypes import wintypes
from pathlib import Path
from typing import Iterable

from .L1_target_discovery import startup_shortcut_targets


TH32CS_SNAPPROCESS = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
CREATE_NO_WINDOW = 0x08000000
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
MAX_PATH_CHARS = 32768
SNIPASTE_PROCESS_NAMES = {
    "snipaste.exe",
    "snipaste_patched.exe",
    "snipaste_original.exe",
}


class ProcessError(RuntimeError):
    pass


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def running_snipaste_processes() -> list[tuple[int, Path]]:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32NextW.restype = wintypes.BOOL
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == INVALID_HANDLE_VALUE:
        return []
    results: list[tuple[int, Path]] = []
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            exe_name = entry.szExeFile.lower()
            if exe_name in SNIPASTE_PROCESS_NAMES:
                path = _query_process_path(kernel32, int(entry.th32ProcessID))
                if path is not None:
                    results.append((int(entry.th32ProcessID), path))
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return results


def _query_process_path(kernel32: ctypes.WinDLL, pid: int) -> Path | None:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buffer = ctypes.create_unicode_buffer(MAX_PATH_CHARS)
        size = wintypes.DWORD(len(buffer))
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return Path(buffer.value).resolve()
    finally:
        kernel32.CloseHandle(handle)


class SnipasteProcess:
    def resolve_target(self, explicit: Path | None, roots: Iterable[Path]) -> Path:
        if explicit is not None:
            candidate = explicit.expanduser().resolve()
            if candidate.is_dir():
                candidate = self._choose_in_directory(candidate)
            if not candidate.is_file():
                raise ProcessError(f"目标不存在：{candidate}")
            return candidate

        running = running_snipaste_processes()
        if running:
            return running[0][1]

        for shortcut_target in startup_shortcut_targets(SNIPASTE_PROCESS_NAMES):
            if shortcut_target.is_file():
                return shortcut_target

        for root in roots:
            if root.is_dir():
                try:
                    return self._choose_in_directory(root)
                except ProcessError:
                    continue
        raise ProcessError("未发现正在运行或同目录下的 Snipaste 可执行文件")

    def is_running(self, target: Path) -> bool:
        resolved = target.resolve()
        return any(path == resolved for _, path in running_snipaste_processes())

    def other_instances(self, target: Path) -> list[Path]:
        resolved = target.resolve()
        return [path for _, path in running_snipaste_processes() if path != resolved]

    def stop(self, target: Path, timeout: float) -> bool:
        if not self.is_running(target):
            return False
        self._command(target, "exit")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.is_running(target):
                return True
            time.sleep(0.2)
        raise ProcessError("目标进程未在超时内正常退出，未继续覆盖文件")

    def start(self, target: Path, timeout: float) -> None:
        if not self.is_running(target):
            subprocess.Popen(
                [str(target)],
                cwd=str(target.parent),
                creationflags=CREATE_NO_WINDOW,
                close_fds=True,
            )
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.is_running(target):
                return
            time.sleep(0.2)
        raise ProcessError("启动后未检测到目标进程")

    def show_purchase_dialog(self, target: Path) -> None:
        self._command(target, "show-purchase-dialog")

    @staticmethod
    def _command(target: Path, command: str) -> None:
        completed = subprocess.run(
            [str(target), command],
            cwd=str(target.parent),
            creationflags=CREATE_NO_WINDOW,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if completed.returncode != 0:
            raise ProcessError(f"命令 {command!r} 返回 {completed.returncode}")

    @staticmethod
    def _choose_in_directory(directory: Path) -> Path:
        candidates = [
            directory / "Snipaste.exe",
            directory / "Snipaste_patched.exe",
            directory / "Snipaste_original.exe",
        ]
        existing = [path.resolve() for path in candidates if path.is_file()]
        if not existing:
            raise ProcessError(f"目录中没有 Snipaste 可执行文件：{directory}")
        return existing[0]
