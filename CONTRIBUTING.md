# 贡献指南

感谢你考虑为 ZhiHub 做贡献。请在提交前阅读以下约定。

## 开始之前

- 先搜索现有 issue，避免重复。
- 大改动请先开 issue 讨论范围与方案；设计取舍记录在 `docs/adr/`。
- 所有贡献按 Apache-2.0 授权。提交即表示你同意以该许可证发布你的贡献。

## 本地开发

```bash
# 后端
cd backend
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app

# 前端
cd frontend
pnpm install
pnpm build
pnpm test
```

## 代码约定

- Python 3.12、类型注解、Ruff 格式化（行宽 100）。
- 前端使用 TypeScript 严格模式，组件与 API 调用集中在对应模块。
- 接口变更必须同步更新 OpenAPI 类型与测试。
- 数据库变更必须附带 Alembic 迁移，并保证升级可回滚。
- 审计、权限、引用溯源、幂等的测试不能因功能迭代被删除或放宽。

## 提交与 PR

- 使用 Conventional Commits（如 `feat:`, `fix:`, `docs:`, `chore:`）。
- 一个 PR 聚焦一件事，说明动机、变更与验证方式。
- 新增依赖需说明许可证（默认只接受 MIT / Apache-2.0 / BSD / PostgreSQL License）。
- 不要提交密钥、个人邮箱、真实文档、代码仓库快照、模型权重、数据库或备份。
- 提交前运行 `git diff` 自查，CI 会运行 gitleaks 与测试。

## 报告问题

功能缺陷请使用 issue 模板；安全问题请遵循 [SECURITY.md](SECURITY.md)。
