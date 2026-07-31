from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from one_click.L0_models import ORIGINAL_SHA256, PATCHED_SHA256, PatchState
from one_click.L1_binary_patch import BinaryPatcher, PatchError, sha256_file


ROOT = Path(__file__).resolve().parents[1]


class BinaryPatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.patcher = BinaryPatcher()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def copy_sample(self, name: str, target_name: str = "Snipaste.exe") -> Path:
        target = self.root / target_name
        shutil.copy2(ROOT / name, target)
        return target

    def test_apply_is_idempotent_and_rollback_restores_exact_hash(self) -> None:
        target = self.copy_sample("Snipaste_original.exe")
        initial = self.patcher.inspect(target)
        self.assertEqual(PatchState.ORIGINAL, initial.state)
        self.assertEqual(ORIGINAL_SHA256, initial.sha256)

        result = self.patcher.apply(target)
        self.assertTrue(result.changed)
        self.assertEqual(PATCHED_SHA256, sha256_file(target))
        self.assertIsNotNone(result.backup_path)
        backup_count = len(list((target.parent / ".snipaste-one-click").rglob("manifest.json")))

        repeated = self.patcher.apply(target)
        self.assertFalse(repeated.changed)
        self.assertEqual(
            backup_count,
            len(list((target.parent / ".snipaste-one-click").rglob("manifest.json"))),
        )

        rolled_back = self.patcher.rollback_latest(target)
        self.assertTrue(rolled_back.changed)
        self.assertEqual(ORIGINAL_SHA256, sha256_file(target))

    def test_known_patched_sample_is_detected(self) -> None:
        target = self.copy_sample("Snipaste_patched.exe")
        inspection = self.patcher.inspect(target)
        self.assertEqual(PatchState.PATCHED, inspection.state)
        self.assertEqual(PATCHED_SHA256, inspection.sha256)

    def test_unknown_file_is_rejected_without_write(self) -> None:
        target = self.root / "Snipaste.exe"
        target.write_bytes(b"MZ" + b"\x00" * 200)
        before = target.read_bytes()
        inspection = self.patcher.inspect(target)
        self.assertEqual(PatchState.UNSUPPORTED, inspection.state)
        with self.assertRaises(PatchError):
            self.patcher.apply(target)
        self.assertEqual(before, target.read_bytes())


if __name__ == "__main__":
    unittest.main()
