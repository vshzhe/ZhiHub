## 变更说明

<!-- 这个 PR 解决什么问题？ -->

## 验证方式

<!-- 列出运行的测试、手工验证步骤或截图 -->

- [ ] `cd backend && uv run pytest`
- [ ] `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app`
- [ ] `cd frontend && pnpm build && pnpm test`

## 检查清单

- [ ] 未提交密钥、个人邮箱、真实数据、模型权重、数据库或备份
- [ ] 权限、审计、引用溯源或幂等相关行为有测试覆盖
- [ ] 新增依赖的许可证为 MIT / Apache-2.0 / BSD / PostgreSQL License（或已在说明中单独论证）
- [ ] 涉及接口/数据库变更时同步更新了 OpenAPI 或 Alembic 迁移
