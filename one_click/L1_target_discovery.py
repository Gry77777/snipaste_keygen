"""[L1] 从 Windows 启动目录发现便携式程序目标。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Collection


def startup_shortcut_targets(process_names: Collection[str]) -> list[Path]:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return []
    startup = (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
    )
    if not startup.is_dir():
        return []
    try:
        import win32com.client

        shell = win32com.client.Dispatch("WScript.Shell")
        targets: list[Path] = []
        for shortcut in startup.glob("*.lnk"):
            link = shell.CreateShortcut(str(shortcut))
            target = Path(link.TargetPath).expanduser()
            if target.name.lower() in process_names:
                targets.append(target.resolve())
        return targets
    except Exception:
        return []
