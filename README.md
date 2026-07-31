# Snipaste 离线授权研究与一键流程

> 原项目与主要研究成果来自 [@1226357697](https://github.com/1226357697) 的
> [1226357697/snipaste_keygen](https://github.com/1226357697/snipaste_keygen)。
> 本仓库通过 GitHub 原生 Fork 保留父仓库关系、提交历史和作者信息；自动化流程、测试、构建入口及补充文档属于本 Fork 的增量改动。

## 权利与署名

- 原项目作者：[@1226357697](https://github.com/1226357697)
- 原项目地址：[1226357697/snipaste_keygen](https://github.com/1226357697/snipaste_keygen)
- 方案参考：[Snipaste-2.10.8-x64 离线激活记录](https://www.cnblogs.com/DirWang/p/19258416)
- 截至本次 Fork，父仓库未提供 `LICENSE` 文件。本 Fork 不擅自替原作者选择许可证，也不声称取得原代码的著作权。
- Snipaste 名称、程序及相关权利归其权利人所有。详细说明见 [NOTICE.md](NOTICE.md)。

## 当前状态

本 Fork 为 Windows Snipaste v2.11.3 x64 本地样本补齐了可回滚的一键流程：

1. 自动发现正在运行、启动项或显式指定的 Snipaste；
2. 校验目标 SHA-256 和唯一补丁特征；
3. 正常退出进程并建立带清单的原子备份；
4. 幂等应用补丁，已处理文件不会重复写入；
5. 读取本机设备信息，生成并自校验授权数据；
6. 启动客户端并尝试操作离线授权窗口；
7. 验证“专业版已激活”，UI 自动化不匹配时将授权码复制到剪贴板；
8. 支持 dry-run、运行日志和一键回滚。

### 支持矩阵

| 目标 | 状态 | 行为 |
|---|---|---|
| Snipaste 2.11.3 x64，已验证原始 SHA-256 | 支持 | 备份、补丁、生成授权数据并启动验证 |
| Snipaste 2.11.3 x64，已验证补丁 SHA-256 | 支持 | 幂等跳过写入，继续生成和验证 |
| Snipaste 2.8.4 x64，SHA-256 `9986ECE1…283DF4E70` | 不支持 | 安全停止，不改写文件 |
| Microsoft Store/MSIX、x86、ARM64、其他版本或哈希 | 未适配 | 安全停止，不猜测补丁偏移 |

> 当前实机证据覆盖 2.11.3 x64 的补丁、幂等、回滚和“已经激活”识别。
> 全新电脑的授权窗口可能进入剪贴板回退，此时仍需手动粘贴并提交一次。

## 快速使用

### 方式一：源码双击

1. 安装 Windows x64 Python 3.11 或更高版本；
2. 将仓库放在本地磁盘；
3. 双击 `一键启动.cmd`；
4. 首次运行会安装 `requirements.txt` 中的依赖；
5. 在标准 Windows UAC 窗口中确认管理员启动；
6. 等待最终的“成功”或“失败”消息。

### 方式二：构建单文件

```powershell
powershell -ExecutionPolicy Bypass -File .\构建单文件.ps1
```

输出文件：

```text
dist\Snipaste一键流程.exe
```

构建后的 EXE 裸双击会显示最终结果消息框；失败前尚未解析到目标时，也会在 EXE 同目录或 `%LOCALAPPDATA%\SnipasteOneClick` 写入运行日志。

### 显式指定目标

自动发现失败时，可显式传入程序文件或所在目录：

```powershell
python one_click_main.py --target "D:\snipaste\Snipaste.exe"
```

常用命令：

```powershell
# 只检查，不修改文件
python one_click_main.py --dry-run --target "D:\snipaste\Snipaste.exe"

# 恢复最近一次备份
python one_click_main.py --rollback --target "D:\snipaste\Snipaste.exe"

# 不操作授权窗口，仅复制授权码
python one_click_main.py --no-ui --target "D:\snipaste\Snipaste.exe"

# 自定义授权显示名称
python one_click_main.py --name "LOCAL_USER" --target "D:\snipaste\Snipaste.exe"
```

## 成功判定

只有同时满足以下条件才算完整成功：

1. 控制台或消息框显示 `成功`；
2. Snipaste“关于”页面显示 `PRO` 或“专业版已激活”；
3. 退出并重新启动 Snipaste 后状态仍然保留。

出现“授权码已复制到剪贴板”表示补丁和授权构造已完成，但 UI 自动提交未完成；在离线授权输入框按 `Ctrl+V` 并提交后，再按上述三项复验。

## 备份、日志与回滚

目标程序旁会创建：

```text
.snipaste-one-click\
├─ backups\
│  └─ 时间戳\
│     ├─ Snipaste.exe
│     └─ manifest.json
└─ last-run.json
```

- `manifest.json` 记录原始/补丁哈希、偏移和备份位置；
- `last-run.json` 记录步骤、结果和失败原因；
- 回滚仅使用本工具建立且通过哈希验证的备份。

## 验证

```powershell
python -m unittest discover -s tests -v
python -m compileall -q one_click keygen tests one_click_main.py
ruff check one_click tests one_click_main.py
```

已覆盖：

- 已知原始、已处理和未知目标状态；
- 原子备份、幂等处理和回滚；
- 授权数据编码、校验与设备字段；
- UI 控件选择、已激活识别及剪贴板回退；
- 目标发现前失败仍写入日志；
- 三轮补丁/重复执行/回滚哈希复验。

## 文档

- [详细使用说明](docs/使用说明.md)
- [优化与验证说明](docs/优化说明.md)
- [一键流程 PRD](docs/prd/Snipaste一键流程-PRD.md)
- [实现跟踪记录](docs/incident/INC-20260731-Snipaste一键流程-跟踪记录.md)
- [权利、来源与第三方说明](NOTICE.md)

## 原始手动入口

原项目的独立生成入口仍保留：

```powershell
pip install -r requirements.txt
python keygen\main.py
python keygen\main.py -n LOCAL_USER -d LICENSE_BLOB
```

## TODO

- [x] 自动发现、备份并幂等处理 Snipaste 程序
- [x] 自动生成授权数据、衔接离线授权窗口并验证状态
- [x] 提供 dry-run、运行清单和一键回滚
- [x] 裸双击显示结果，早期失败也保留日志
- [ ] 在第二台全新 2.11.3 x64 电脑上完成零手工 UI 提交验收
- [ ] 为其他版本建立独立的哈希与补丁配置；禁止复用未知偏移

## 效果图

![效果图](./assets/效果图.png)

## 补丁图

仅修改目标校验函数中的一个返回值：

![补丁图](./assets/补丁图.png)
