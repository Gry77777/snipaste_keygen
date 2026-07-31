from __future__ import annotations

import unittest
from unittest.mock import patch

from one_click.L1_ui import LicenseDialogAutomation


class Rect:
    def __init__(self, width: int, height: int) -> None:
        self._width = width
        self._height = height

    def width(self) -> int:
        return self._width

    def height(self) -> int:
        return self._height


class Info:
    def __init__(self, control_type: str) -> None:
        self.control_type = control_type


class Control:
    def __init__(self, name: str, control_type: str, width: int = 100) -> None:
        self.name = name
        self.element_info = Info(control_type)
        self.clicked = False
        self.value = ""
        self._rect = Rect(width, 30)

    def window_text(self) -> str:
        return self.name

    def is_visible(self) -> bool:
        return True

    def is_enabled(self) -> bool:
        return True

    def rectangle(self) -> Rect:
        return self._rect

    def click_input(self) -> None:
        self.clicked = True

    def set_edit_text(self, value: str) -> None:
        self.value = value


class Window:
    def __init__(self, controls: list[Control]) -> None:
        self.controls = controls

    def descendants(self, control_type: str | None = None) -> list[Control]:
        if control_type is None:
            return self.controls
        return [item for item in self.controls if item.element_info.control_type == control_type]

    def window_text(self) -> str:
        return "解锁专业版 - Snipaste"


class UiAutomationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ui = LicenseDialogAutomation()

    def test_offline_page_control_is_clicked_by_exact_name(self) -> None:
        button = Control("离线激活", "Button")
        window = Window([Control("购买", "Button"), button])
        self.assertTrue(self.ui._click_named(window, ("离线激活",), optional=False))
        self.assertTrue(button.clicked)

    def test_largest_visible_edit_is_selected_and_filled(self) -> None:
        small = Control("", "Edit", width=80)
        large = Control("离线授权码", "Edit", width=320)
        selected = self.ui._choose_license_edit(Window([small, large]))
        self.assertIs(large, selected)
        self.ui._set_serial(selected, "0A-PAYLOAD")
        self.assertEqual("0A-PAYLOAD", large.value)

    def test_final_activate_button_does_not_match_deactivate(self) -> None:
        deactivate = Control("反激活", "Button")
        navigation = Control("离线激活", "Button")
        activate = Control("离线激活 Snipaste 2 专业版", "Button")
        self.ui._click_final_activate(Window([deactivate, navigation, activate]))
        self.assertFalse(deactivate.clicked)
        self.assertFalse(navigation.clicked)
        self.assertTrue(activate.clicked)

    def test_activation_timeout_copies_serial_for_manual_fallback(self) -> None:
        window = Window([])
        edit = Control("离线授权码", "Edit")
        with (
            patch.object(self.ui, "_wait_window", return_value=window),
            patch.object(self.ui, "_open_offline_page"),
            patch.object(self.ui, "_choose_license_edit", return_value=edit),
            patch.object(self.ui, "_click_final_activate"),
            patch.object(self.ui, "copy_serial") as copy_serial,
        ):
            result = self.ui.activate("0A-PAYLOAD", timeout=0)

        self.assertFalse(result.success)
        self.assertIn("已复制到剪贴板", result.detail)
        copy_serial.assert_called_once_with("0A-PAYLOAD")


if __name__ == "__main__":
    unittest.main()
