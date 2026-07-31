# Snipaste 离线授权研究与一键流程

> 上游项目及主要逆向研究成果来自 [@1226357697](https://github.com/1226357697) 的
> [1226357697/snipaste_keygen](https://github.com/1226357697/snipaste_keygen)。
> 本仓库是 GitHub 原生 Fork：保留上游关系、提交历史和作者信息；下方标为
> **本 Fork 新增** 的自动化流程、测试、构建入口及文档是相对上游的增量内容。

## 运行前必读：仅适配指定版本

> [!IMPORTANT]
> 当前流程仅适配 **Snipaste 2.11.3（2026.01.18）Windows 桌面版（64 位）**。
> 打开 Snipaste“首选项 → 关于”，确认版本号、发布日期、桌面版和 64 位四项完全一致。
> 如果不是该版本，请先通过 Snipaste 官方渠道升级或安装到上述版本，再运行本工具。
> 本工具不会自动下载、安装或升级 Snipaste。

## 本 Fork 相对上游新增了什么

上游主要提供手动替换、设备信息读取和授权数据生成方案。本 Fork 在其基础上补齐以下内容：

| 本 Fork 新增 | 实现位置 | 作用 |
|---|---|---|
| 一键工作流 | `one_click/L2_workflow.py` | 串联发现、校验、备份、处理、授权构造和结果验证 |
| 自动发现目标 | `one_click/L1_target_discovery.py` | 检查运行进程、启动项、常见目录和显式路径 |
| 严格版本保护 | `one_click/L1_binary_patch.py` | SHA-256 白名单、唯一特征和原始字节复验 |
| 原子备份与回滚 | `one_click/L1_binary_patch.py` | 修改前备份、清单记录、原子替换及恢复 |
| 幂等重复执行 | `one_click/L1_binary_patch.py` | 已处理文件不会重复写入或重复备份 |
| 授权数据自校验 | `one_click/L1_license.py` | 写入 UI 前核对编码、签名和设备字段 |
| 窗口自动化 | `one_click/L1_ui.py` | 尝试打开离线授权页、填写、提交及识别结果 |
| 剪贴板回退 | `one_click/L1_ui.py` | UI 控件不匹配时复制授权码并明确提示人工提交 |
| Windows 双击入口 | `一键启动.cmd`、`one_click_main.py` | 自动请求标准 UAC 并显示最终结果 |
| 日志与诊断 | `one_click/L3_cli.py` | 保存完整步骤、错误原因和 `last-run.json` |
| 单文件构建 | `构建单文件.ps1` | 使用隔离环境生成 PyInstaller 单文件 |
| 自动化测试 | `tests/` | 覆盖处理、授权、UI、工作流、日志和回滚 |
| 完整文档 | `docs/`、`NOTICE.md` | 使用、优化、验证、来源、权利和已知边界 |

原始研究内容与新增实现通过 Git 提交历史和 GitHub Fork 关系区分。

## 下载 EXE

- Release 页面：[Snipaste 一键流程 v0.2.0](../../releases/tag/v0.2.0)
- 直接下载：[Snipaste-OneClick-v0.2.0.exe](../../releases/download/v0.2.0/Snipaste-OneClick-v0.2.0.exe)
- SHA-256：`4A01066CC773F57E275C3550605CEA38341EC052C2DF9B696F879E2CF9BAD337`
- 文件大小：`18,776,489 bytes`（约 `17.91 MiB`）

该 EXE 由本仓库源码通过 `构建单文件.ps1` 构建，当前没有商业代码签名。Windows
SmartScreen 或安全软件可能显示未知发布者提示；运行前可在 PowerShell 核对：

```powershell
Get-FileHash .\Snipaste-OneClick-v0.2.0.exe -Algorithm SHA256
```

## 适用范围

| 目标 | 状态 | 程序行为 |
|---|---|---|
| Snipaste 2.11.3（2026.01.18）Windows 桌面版 x64，已验证原始 SHA-256 | 支持 | 备份、处理、生成授权数据并启动验证 |
| Snipaste 2.11.3（2026.01.18）Windows 桌面版 x64，已验证处理后 SHA-256 | 支持 | 幂等跳过写入，继续生成和验证 |
| Snipaste 2.8.4 x64，SHA-256 `9986ECE1…283DF4E70` | 不支持 | 停止并报告，不改写文件 |
| Store/MSIX、x86、ARM64、其他版本或哈希 | 未适配 | 停止并报告，不猜测偏移 |

版本、发布日期、发行类型或架构不一致时，请先通过 Snipaste 官方渠道升级或安装到
**2.11.3（2026.01.18）Windows 桌面版（64 位）**。使用前关闭正在进行的截图、贴图编辑
或其他未保存操作。

## EXE 详细使用方法

### 1. 下载并放到本地

1. 从上方 Release 下载 `Snipaste-OneClick-v0.2.0.exe`；
2. 将文件放到普通本地目录，不要直接在压缩包预览器中运行；
3. 使用上方命令核对 SHA-256。

### 2. 直接双击

1. 双击 EXE；
2. 在 Windows UAC 窗口确认管理员启动；
3. 程序自动发现目标并计算 SHA-256；
4. 目标受支持时，程序先建立备份，再执行后续流程；
5. 等待“成功”“失败”或“授权码已复制到剪贴板”的结果框。

目标发现失败时，在 EXE 所在目录打开 PowerShell，显式指定程序：

```powershell
.\Snipaste-OneClick-v0.2.0.exe --target "D:\snipaste\Snipaste.exe"
```

### 3. 剪贴板回退

如果结果提示“自动填写未完成，授权码已复制到剪贴板”：

1. 打开 Snipaste 托盘菜单中的“解锁/购买专业版”；
2. 进入离线授权输入页面；
3. 在授权码输入框按 `Ctrl+V`；
4. 点击提交，随后按下一节复验。

这表示备份、目标处理和授权数据构造已经完成，但当前界面控件没有完成自动提交，
不代表完整激活已经验证成功。

### 4. 验证结果

完整成功需同时满足：

1. 工具显示成功；
2. Snipaste“关于”页面显示 `PRO` 或“专业版已激活”；
3. 完全退出并重新启动 Snipaste 后状态仍保留。

## 日志、备份与回滚

目标目录旁会创建：

```text
.snipaste-one-click\
├─ backups\
│  └─ 时间戳\
│     ├─ Snipaste.exe
│     └─ manifest.json
└─ last-run.json
```

回滚最近一次经过哈希验证的备份：

```powershell
.\Snipaste-OneClick-v0.2.0.exe --rollback --target "D:\snipaste\Snipaste.exe"
```

发现目标之前发生错误时，日志会写入 EXE 同目录或：

```text
%LOCALAPPDATA%\SnipasteOneClick\.snipaste-one-click\last-run.json
```

## 从源码运行和构建

```powershell
python -m pip install -r requirements.txt
python one_click_main.py --dry-run --target "D:\snipaste\Snipaste.exe"
python one_click_main.py --target "D:\snipaste\Snipaste.exe"
powershell -ExecutionPolicy Bypass -File .\构建单文件.ps1
```

源码双击入口为 `一键启动.cmd`，回滚入口为 `一键回滚.cmd`。

## 验证状态

```powershell
python -m unittest discover -s tests -v
python -m compileall -q one_click keygen tests one_click_main.py
ruff check one_click tests one_click_main.py
```

当前自动化测试为 16 项，并完成了已知样本的处理、重复执行、回滚三轮验证。第二台全新
2.11.3 x64 电脑已验证到授权数据构造阶段；未激活窗口仍可能进入剪贴板回退。

## 来源、权利与边界

- 上游作者：[@1226357697](https://github.com/1226357697)
- 上游仓库：[1226357697/snipaste_keygen](https://github.com/1226357697/snipaste_keygen)
- 本 Fork 不把上游内容声明为自己的原创，也不替上游作者选择许可证；
- Snipaste 名称、程序、专业版功能及相关权利归其权利人所有；
- 本仓库与 Snipaste 官方不存在隶属、赞助或认可关系；
- 详细说明见 [NOTICE.md](NOTICE.md)。

## 更多文档

- [EXE 与源码详细使用说明](docs/使用说明.md)
- [故障排查与回滚](docs/故障排查与回滚.md)
- [本 Fork 优化和验证说明](docs/优化说明.md)
- [一键流程 PRD](docs/prd/Snipaste一键流程-PRD.md)
- [v0.2.0 发布 PRD](docs/prd/Snipaste一键流程-v0.2发布-PRD.md)
- [实现跟踪记录](docs/incident/INC-20260731-Snipaste一键流程-跟踪记录.md)

## 效果图

![效果图](./assets/效果图.png)

## 补丁图

![补丁图](./assets/补丁图.png)
