"""[L1] Snipaste 授权窗口的最小范围 UI Automation 适配。"""

from __future__ import annotations

import re
import time
from typing import Any, Iterable

from .L0_models import ActivationResult


ACTIVATED_MARKERS = ("专业版已激活", "PRO Activated")
WINDOW_TITLE_MARKERS = ("解锁专业版", "Unlock PRO", "Activate Snipaste", "Snipaste 2 PRO")
ENTER_LICENSE_MARKERS = ("输入授权码", "输入许可证", "Enter license")
OFFLINE_PAGE_MARKERS = ("离线激活", "Offline activation")
CLOSE_MARKERS = ("好的", "确定", "OK")
FINAL_ACTIVATE_PATTERNS = (
    re.compile(r"^(?:离线)?激活\s*Snipaste", re.I),
    re.compile(r"^Activate\s+Snipaste", re.I),
    re.compile(r"^离线激活$", re.I),
)


class UiAutomationError(RuntimeError):
    pass


class LicenseDialogAutomation:
    def activate(self, serial: str, timeout: float) -> ActivationResult:
        try:
            window = self._wait_window(timeout)
        except Exception as exc:
            self.copy_serial(serial)
            return ActivationResult(False, False, f"未定位授权窗口：{exc}")

        texts = self._texts(window)
        if self._contains_activated(texts):
            self._click_named(window, CLOSE_MARKERS, optional=True)
            return ActivationResult(True, True, "客户端已经显示专业版已激活", tuple(texts))

        try:
            self._open_offline_page(window)
            window = self._wait_window(timeout)
            edit = self._choose_license_edit(window)
            self.copy_serial(serial)
            self._set_serial(edit, serial)
            self._click_final_activate(window)
        except Exception as exc:
            self.copy_serial(serial)
            return ActivationResult(
                False,
                False,
                f"自动填写未完成，授权码已复制到剪贴板：{exc}",
                tuple(self._texts(window)),
            )

        deadline = time.monotonic() + timeout
        latest: list[str] = []
        while time.monotonic() < deadline:
            try:
                window = self._wait_window(1.0)
                latest = self._texts(window)
                if self._contains_activated(latest):
                    self._click_named(window, CLOSE_MARKERS, optional=True)
                    return ActivationResult(True, False, "离线授权界面返回已激活", tuple(latest))
            except Exception:
                pass
            time.sleep(0.4)
        return ActivationResult(
            False, False, "界面未在超时内显示已激活，授权码已复制到剪贴板", tuple(latest)
        )

    @staticmethod
    def copy_serial(serial: str) -> None:
        try:
            import win32clipboard

            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(serial)
            finally:
                win32clipboard.CloseClipboard()
        except Exception as clipboard_error:
            try:
                import tkinter

                root = tkinter.Tk()
                root.withdraw()
                root.clipboard_clear()
                root.clipboard_append(serial)
                root.update()
                root.destroy()
            except Exception as tkinter_error:
                raise UiAutomationError(
                    f"写入剪贴板失败：{type(clipboard_error).__name__} / "
                    f"{type(tkinter_error).__name__}"
                ) from tkinter_error

    def _wait_window(self, timeout: float) -> Any:
        try:
            from pywinauto import Desktop
        except ImportError as exc:
            raise UiAutomationError("缺少 pywinauto 依赖") from exc

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for window in Desktop(backend="uia").windows():
                title = window.window_text().strip()
                if "Snipaste" in title and any(marker in title for marker in WINDOW_TITLE_MARKERS):
                    if window.is_visible():
                        return window
            time.sleep(0.25)
        raise UiAutomationError("等待 Snipaste 授权窗口超时")

    def _open_offline_page(self, window: Any) -> None:
        texts = self._texts(window)
        if any("Offline license code" in text or "离线授权码" in text for text in texts):
            return
        self._click_named(window, ENTER_LICENSE_MARKERS, optional=True)
        time.sleep(0.4)
        refreshed = self._wait_window(2.0)
        if any(
            "Offline license code" in text or "离线授权码" in text
            for text in self._texts(refreshed)
        ):
            return
        self._click_named(refreshed, OFFLINE_PAGE_MARKERS, optional=False)
        time.sleep(0.5)

    def _choose_license_edit(self, window: Any) -> Any:
        edits = [
            control
            for control in window.descendants(control_type="Edit")
            if control.is_visible() and control.is_enabled()
        ]
        if not edits:
            raise UiAutomationError("离线授权页中没有可编辑控件")
        preferred = [
            edit
            for edit in edits
            if any(
                marker in edit.window_text().lower()
                for marker in ("license", "授权", "许可证")
            )
        ]
        choices = preferred or edits
        return max(choices, key=lambda item: item.rectangle().width() * item.rectangle().height())

    @staticmethod
    def _set_serial(edit: Any, serial: str) -> None:
        try:
            edit.set_edit_text(serial)
        except Exception:
            edit.click_input()
            edit.type_keys("^a^v", set_foreground=True)

    def _click_final_activate(self, window: Any) -> None:
        controls = self._clickable_controls(window)
        for pattern in FINAL_ACTIVATE_PATTERNS:
            for control in controls:
                if pattern.search(control.window_text().strip()):
                    control.click_input()
                    return
        raise UiAutomationError("没有找到离线激活提交按钮")

    def _click_named(self, window: Any, markers: Iterable[str], optional: bool) -> bool:
        for control in self._clickable_controls(window):
            name = control.window_text().strip()
            if any(marker.casefold() == name.casefold() for marker in markers):
                control.click_input()
                return True
        if optional:
            return False
        raise UiAutomationError(f"没有找到控件：{' / '.join(markers)}")

    @staticmethod
    def _clickable_controls(window: Any) -> list[Any]:
        return [
            control
            for control in window.descendants()
            if control.element_info.control_type in {"Button", "Hyperlink", "Text"}
            and control.is_visible()
            and control.is_enabled()
        ]

    @staticmethod
    def _texts(window: Any) -> list[str]:
        values = [window.window_text().strip()]
        for control in window.descendants():
            text = control.window_text().strip()
            if text and text not in values:
                values.append(text)
        return values[:80]

    @staticmethod
    def _contains_activated(texts: Iterable[str]) -> bool:
        return any(marker in text for text in texts for marker in ACTIVATED_MARKERS)
