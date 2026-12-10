# S5 发布验收清单

目标：冻结可演示的光学 POC，而非宣称所有科学场景完全验证。

- [ ] 运行 `python3 scripts/verify_s5.py`，确认最终回归与32例离线评测通过；检查跳过项。
- [ ] 启动最新工作台，按 S5_DEMO 检查结果、JSON/Markdown导出及缺参拦截；如需补验真实AI辅助分支，单独标记，不混入离线统计。
- [ ] 检查 `git status --short`，仅暂存经审核的代码、文档、测试和示例。不要提交 `workspace/`、本地生成的 `workspace_s*.json`、密钥、日志和保密数据。
- [ ] 提交后 `git push`，用 `gh run list --limit 5` 检查对应最新提交的 CI 结果。
- [ ] 公开前核查雇主知识产权、开源许可、第三方数据再分发权；未确认时维持私有。

旧 `RELEASE_MANIFEST.json` 仅用于原 RC1 快照，不能作为当前增量版本的完整性证明。用 Git commit 标识冻结版本；可选在CI通过后创建标签 `v1.0.0-rc2`（须先确认未占用）。未关闭门槛见 S5_DELIVERY.md；不得以冻结POC为由标记全部通过。
