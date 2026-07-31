from __future__ import annotations

import unittest
from pathlib import Path

from one_click.L0_models import (
    ActivationResult,
    LicenseArtifact,
    PatchInspection,
    PatchResult,
    PatchState,
    WorkflowOptions,
)
from one_click.L2_workflow import ActivationWorkflow


TARGET = Path("C:/LOCAL_FIXTURE/Snipaste.exe")


class FakePatcher:
    def __init__(self, state: PatchState) -> None:
        self.state = state
        self.applied = False

    def inspect(self, path: Path) -> PatchInspection:
        return PatchInspection(path, "HASH", self.state, 123 if self.state != PatchState.UNSUPPORTED else None, "fixture")

    def apply(self, path: Path) -> PatchResult:
        self.applied = True
        inspection = PatchInspection(path, "PATCHED", PatchState.PATCHED, 123, "patched")
        return PatchResult(inspection, True, Path("C:/BACKUP/Snipaste.exe"), Path("C:/BACKUP/manifest.json"))


class FakeBuilder:
    def for_host(self, name: str) -> LicenseArtifact:
        return LicenseArtifact("0A-PAYLOAD", name, "WORKGROUP", "MACHINE", {})


class FakeProcess:
    def __init__(self) -> None:
        self.stopped = False
        self.started = False
        self.dialog = False

    def resolve_target(self, explicit: Path | None, roots: object) -> Path:
        return explicit or TARGET

    def other_instances(self, target: Path) -> list[Path]:
        return []

    def stop(self, target: Path, timeout: float) -> bool:
        self.stopped = True
        return True

    def start(self, target: Path, timeout: float) -> None:
        self.started = True

    def show_purchase_dialog(self, target: Path) -> None:
        self.dialog = True


class FakeUi:
    def __init__(self, activated: bool = True) -> None:
        self.activated = activated
        self.copied = False

    def activate(self, serial: str, timeout: float) -> ActivationResult:
        return ActivationResult(self.activated, self.activated, "fixture")

    def copy_serial(self, serial: str) -> None:
        self.copied = True


class WorkflowTests(unittest.TestCase):
    def test_original_path_patches_starts_and_activates(self) -> None:
        patcher = FakePatcher(PatchState.ORIGINAL)
        process = FakeProcess()
        workflow = ActivationWorkflow(patcher, FakeBuilder(), process, FakeUi())
        result = workflow.run(WorkflowOptions(TARGET, "ROLE_A"), [])
        self.assertTrue(result.success)
        self.assertTrue(patcher.applied)
        self.assertTrue(process.stopped)
        self.assertTrue(process.started)
        self.assertTrue(process.dialog)

    def test_patched_path_is_idempotent(self) -> None:
        patcher = FakePatcher(PatchState.PATCHED)
        process = FakeProcess()
        workflow = ActivationWorkflow(patcher, FakeBuilder(), process, FakeUi())
        result = workflow.run(WorkflowOptions(TARGET, "ROLE_A"), [])
        self.assertTrue(result.success)
        self.assertFalse(patcher.applied)
        self.assertFalse(process.stopped)

    def test_unknown_target_stops_before_process_changes(self) -> None:
        patcher = FakePatcher(PatchState.UNSUPPORTED)
        process = FakeProcess()
        workflow = ActivationWorkflow(patcher, FakeBuilder(), process, FakeUi())
        result = workflow.run(WorkflowOptions(TARGET, "ROLE_A"), [])
        self.assertFalse(result.success)
        self.assertFalse(process.stopped)
        self.assertFalse(process.started)


if __name__ == "__main__":
    unittest.main()
