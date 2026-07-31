"""[L2] 一键流程编排，不绑定 CLI 或具体展示方式。"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable

from .L0_models import PatchState, WorkflowOptions, WorkflowResult
from .L1_binary_patch import BinaryPatcher, PatchError
from .L1_license import LicenseBuilder, LicenseError
from .L1_process import ProcessError, SnipasteProcess
from .L1_ui import LicenseDialogAutomation, UiAutomationError


class ActivationWorkflow:
    def __init__(
        self,
        patcher: BinaryPatcher | None = None,
        builder: LicenseBuilder | None = None,
        process: SnipasteProcess | None = None,
        ui: LicenseDialogAutomation | None = None,
        emit: Callable[[str], None] | None = None,
    ) -> None:
        self.patcher = patcher or BinaryPatcher()
        self.builder = builder or LicenseBuilder()
        self.process = process or SnipasteProcess()
        self.ui = ui or LicenseDialogAutomation()
        self.emit = emit or (lambda _: None)

    def run(self, options: WorkflowOptions, roots: Iterable[Path]) -> WorkflowResult:
        try:
            target = self.process.resolve_target(options.target, roots)
            self.emit(f"目标：{target}")
            others = self.process.other_instances(target)
            if others:
                joined = "，".join(str(path) for path in others)
                return WorkflowResult(False, f"检测到其他 Snipaste 实例：{joined}", target)

            if options.rollback:
                return self._rollback(target, options)

            inspection = self.patcher.inspect(target)
            self.emit(f"检查：{inspection.reason}")
            if inspection.state is PatchState.UNSUPPORTED:
                return WorkflowResult(False, f"目标版本不受支持：{inspection.reason}", target)

            if options.dry_run:
                self.builder.for_host(options.name)
                return WorkflowResult(True, "dry-run 通过：版本和授权构造均已验证", target)

            patch_result = None
            if inspection.state is PatchState.ORIGINAL:
                self.emit("正在正常退出目标进程并建立备份……")
                self.process.stop(target, options.timeout_seconds)
                patch_result = self.patcher.apply(target)
                self.emit(f"patch 完成，备份：{patch_result.backup_path}")
            else:
                self.emit("目标已经 patch，跳过写入。")

            artifact = self.builder.for_host(options.name)
            self.emit("本机设备信息和授权载荷自校验通过。")
            self.process.start(target, options.timeout_seconds)

            if options.no_ui:
                self.ui.copy_serial(artifact.code)
                return WorkflowResult(
                    True,
                    "授权码已复制到剪贴板，按 --no-ui 要求未操作界面",
                    target,
                    bool(patch_result and patch_result.changed),
                    backup_path=patch_result.backup_path if patch_result else None,
                    serial_copied=True,
                )

            self.process.show_purchase_dialog(target)
            activation = self.ui.activate(artifact.code, options.timeout_seconds)
            return WorkflowResult(
                activation.success,
                activation.detail,
                target,
                bool(patch_result and patch_result.changed),
                activation.already_activated,
                patch_result.backup_path if patch_result else None,
                not activation.success,
            )
        except (
            PatchError,
            LicenseError,
            ProcessError,
            UiAutomationError,
            OSError,
            ValueError,
        ) as exc:
            return WorkflowResult(False, str(exc), options.target)

    def _rollback(self, target: Path, options: WorkflowOptions) -> WorkflowResult:
        self.emit("正在执行回滚……")
        self.process.stop(target, options.timeout_seconds)
        result = self.patcher.rollback_latest(target)
        self.process.start(target, options.timeout_seconds)
        return WorkflowResult(
            True,
            "已恢复原始样本并重新启动",
            target,
            result.changed,
            backup_path=result.backup_path,
        )
