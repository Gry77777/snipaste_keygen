from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from one_click.L3_cli import _is_frozen_double_click, _write_log


class CliTests(unittest.TestCase):
    def test_frozen_double_click_enables_result_dialog(self) -> None:
        with patch.object(sys, "frozen", True, create=True):
            self.assertTrue(_is_frozen_double_click([]))
            self.assertFalse(_is_frozen_double_click(["--dry-run"]))

    def test_failure_before_target_discovery_still_writes_log(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            result = SimpleNamespace(
                success=False,
                detail="fixture failure",
                patch_changed=False,
                already_activated=False,
            )

            path = _write_log(None, root, ["fixture event"], result)

            self.assertIsNotNone(path)
            assert path is not None
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["events"], ["fixture event"])
            self.assertEqual(payload["result"]["detail"], "fixture failure")

    def test_target_log_has_priority_over_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target" / "Snipaste.exe"
            target.parent.mkdir()
            fallback = root / "fallback"
            result = SimpleNamespace(success=True, detail="ok")

            path = _write_log(target, fallback, [], result)

            self.assertEqual(path, target.parent / ".snipaste-one-click" / "last-run.json")


if __name__ == "__main__":
    unittest.main()
