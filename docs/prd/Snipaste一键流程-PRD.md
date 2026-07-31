# Snipaste 一键流程 PRD

## 目标与非目标

- 目标：为仓库现有 Windows v2.11.3 本地样本补齐一键流程，包括目标发现、版本校验、进程退出、原子备份、幂等 patch、设备信息采集、授权载荷生成、客户端启动、离线授权界面填写、状态验证和回滚入口。
- 目标：双击入口在获得一次 Windows 管理员确认后自动执行，不要求用户复制粘贴授权码。
- 非目标：适配未经验证的 Snipaste 版本、修改官方在线服务、绕过 Windows UAC，或在程序运行时上传设备信息。
- 非目标：在验证过程中主动反激活用户当前状态。

## 验收标准

1. 对仓库提供的原始样本，准确定位唯一 `CHECK_FN` 特征并将 `OFFSET` 处原始字节替换为 `PATCH_BYTE`。
2. 对已 patch 样本重复运行时保持幂等，不重复备份或改写。
3. 对未知哈希、特征不唯一、文件正在被其他进程写入等情况停止并给出明确错误。
4. 修改前生成带 SHA-256、偏移和时间戳的备份清单；回滚后字节与原始文件完全一致。
5. 使用本机设备信息生成 `SERIAL`，并在写入界面前完成生成端自校验。
6. 启动目标程序并优先识别“已经激活”；未激活时自动打开离线授权页、填写授权码并触发验证。
7. 自动化失败时保留授权码和日志，不伪报成功，不自动反激活。
8. 提供可双击入口、命令行 `--dry-run`、`--rollback` 和显式 `--target`。

## 影响范围与方案

- 新增 `one_click/`：L0 常量/模型、L1 二进制 patch/授权构造/进程/UI 适配、L2 流程编排、L3 CLI 入口。
- 新增 `tests/`：patch、授权载荷、工作流错误路径测试。
- 新增双击入口及 PyInstaller 构建脚本。
- 修改 `requirements.txt`：增加 Windows UI Automation 依赖。
- 修改 `README.md`：记录一键入口、版本边界、回滚和验证方式。
- 目标二进制只允许已知原始 SHA-256，或已知补丁 SHA-256；不对未知版本做猜测性修改。
- patch 使用临时文件写入、哈希复验和 `os.replace`，避免半写入状态。
- UI 自动化运行在与目标相同的管理员完整性级别；UAC 由用户正常确认。

## 关键接口

- `BinaryPatcher.inspect(path) -> PatchInspection`
- `BinaryPatcher.apply(path) -> PatchResult`
- `BinaryPatcher.rollback(path, manifest) -> RollbackResult`
- `LicenseBuilder.for_host(name) -> LicenseArtifact`
- `SnipasteProcess.stop/start/show_purchase_dialog`
- `LicenseDialogAutomation.activate(serial) -> ActivationResult`
- `ActivationWorkflow.run(options) -> WorkflowResult`

## 风险、停止条件与回滚

- 风险：错误版本写入。控制：哈希白名单、上下文特征唯一性、原始字节复验。
- 风险：目标进程仍占用文件。控制：先走官方 `exit` 命令，超时停止。
- 风险：UI 文案变化。控制：中英文名称匹配、控件类型回退、失败时输出诊断而不点击未知控件。
- 风险：用户已有文件被覆盖。控制：备份目录独立、只处理显式目标、未知状态停止。
- 风险：管理员权限。控制：仅通过标准 UAC 提升，不自动操作认证对话框。
- 停止条件：目标哈希未知、patch 特征不唯一、备份或原子替换失败、授权自校验失败、窗口身份不明确。
- 回滚：读取同目录 `.snipaste-one-click/backups/*/manifest.json`，核对当前文件与清单后原子恢复。

## 验证计划

1. 对原始样本副本执行 dry-run、apply、重复 apply、rollback，并逐次核对 SHA-256。
2. 对篡改和随机样本验证拒绝路径。
3. 对生成的 `SERIAL` 执行外层格式、校验字符、Base64、gzip/XOR、Ed25519 自校验和设备字段断言。
4. 对当前已激活实例运行“已 patch + 已激活”真实路径，确认不改写二进制。
5. UI 未激活路径不通过反激活当前用户状态测试；使用适配器单元测试和控件诊断覆盖，标记真实未激活环境验证范围。

## 两轮自审

- 第一轮：需求覆盖了 TODO 和用户提出的双击全自动目标；版本边界、错误路径和回滚接口明确。
- 第二轮：未知版本默认停止，用户文件先备份，UAC 不自动化，现有激活状态不被反激活；真实未激活 UI 路径需保留验证限制。
