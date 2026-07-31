# 权利、来源与第三方说明

## 1. 上游项目

- 项目：`snipaste_keygen`
- 原作者/仓库所有者：[@1226357697](https://github.com/1226357697)
- 原始仓库：<https://github.com/1226357697/snipaste_keygen>
- 本仓库：由 GitHub 原生 Fork 功能创建，保留父仓库关系和原始提交历史。

本 Fork 的 README、提交记录和 GitHub 仓库关系均持续显示上游来源。引用上游实现、分析结论或素材时，应继续保留上述署名和链接。

## 2. 许可证状态

截至 2026-07-31，上游仓库根目录未检测到 `LICENSE`、`COPYING` 或等效许可证文件。

参考：

- [GitHub Docs：Licensing a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
- [GitHub Terms of Service：License Grant to Other Users](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)

因此本 Fork：

1. 不替上游作者添加或选择许可证；
2. 不将上游代码重新声明为本 Fork 维护者所有；
3. 不对上游内容作“开源许可已授予”的陈述；
4. 仅通过 GitHub 的 Fork 关系保存和展示派生改动；
5. 建议后续使用者在再分发、商用或站外传播前取得上游作者及相关权利人的明确许可。

本 Fork 新增内容的提交作者信息仅表示相应增量改动的来源，不改变上游内容原有权利归属。

## 3. Snipaste

Snipaste 的名称、图标、应用程序、专业版功能及相关知识产权归 Snipaste 权利人所有。本仓库与 Snipaste 官方不存在隶属、赞助或认可关系。

仓库中的分析、测试和自动化流程应限定在使用者有权操作的本地样本和设备范围内。软件购买、商业授权和最终使用条件以 Snipaste 官方条款为准。

## 4. 本 Fork 的增量改动

本 Fork 新增或扩展的主要内容：

- `one_click/` 四层自动化实现；
- 版本/哈希白名单和未知版本停止策略；
- 原子备份、清单、幂等处理和回滚；
- 本机授权数据生成与自校验；
- 最小范围的 Snipaste 授权窗口自动化；
- 双击入口、UAC 启动和 PyInstaller 构建脚本；
- 单元测试、回归验证、PRD、跟踪记录及使用文档；
- 失败日志、剪贴板回退和真实验证边界说明。

## 5. 联系与署名

讨论上游实现时，请优先链接原始仓库并使用 `@1226357697` 署名。涉及上游代码授权范围的问题，应由上游作者确认。
