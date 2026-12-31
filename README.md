# ZhiHub

ZhiHub 是一个面向研发团队的知识平台：把**知识库**、**知识图谱**与**代码图谱**放进同一个可溯源、可审计的检索入口。项目当前处于 **P0 基础骨架**阶段。

- 后端：Python 3.12 · FastAPI · PostgreSQL（业务/向量/全文/图谱同库）· Valkey · Celery
- 前端：React 18 · TypeScript · Vite · Ant Design 5 · AntV G6
- 模型：Ollama（CPU）· Qwen3 量化模型 · bge 系列 Embedding
- 部署：Docker Compose 单节点，适配 Windows 11 + WSL2，无需独立 GPU

> 设计目标、范围与验收标准见 `docs/` 与仓库的历史设计讨论。当前代码只实现了 P0 的第一批能力，功能页面为占位壳。

## 当前已实现

- 公开仓库基线：Apache-2.0、贡献/安全/行为准则、CI 配置
- FastAPI 应用骨架：配置、JSON 日志、请求 ID、RFC 9457 错误体、安全响应头
- 单管理员初始化（bootstrap）、登录/登出/会话查询；Argon2 密码哈希
- 工作空间与成员角色模型；纯函数权限策略（角色 + 资源 ACL）
- 追加式审计日志：哈希链、防篡改校验、HMAC 签名锚点文件
- 事务性 Outbox 表与模型；Alembic 初始迁移
- React 前端壳：导航、登录/初始化页、工作台、各模块占位页
- Docker Compose 与 Nginx 反向代理（默认 7 个服务）

## 快速开始

### 1. 前置条件

- Docker Desktop（WSL2 后端）与 Docker Compose
- Git 2.53+、GitHub CLI（`gh`）
- 可选：`uv`（后端本地开发）、`pnpm` 与 Node 20+（前端本地开发）

首次运行前启动 Docker Desktop，并确认 `docker version` 可用。

> 如果本机已有 Ollama 占用 `11434` 端口，在 `.env` 中设置 `OLLAMA_HOST_PORT=11435`。
> 容器内部仍通过 `ollama:11434` 通信，只有宿主机访问端口会变化。

### 2. 启动后端与数据库

```bash
cp .env.example .env
# 编辑 .env，至少替换 SESSION_SECRET、POSTGRES_PASSWORD
docker compose -f deploy/compose/compose.yaml up -d --build postgres valkey api
```

打开 <http://127.0.0.1:8000/api/docs> 查看 OpenAPI，或访问 `/api/v1/health`。

首次使用在页面完成管理员初始化，或调用：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/bootstrap \
  -H "Content-Type: application/json" -H "X-Requested-With: ZhiHub" \
  -d '{"email":"admin@example.com","password":"change-this-password","display_name":"Admin","workspace_name":"Default"}'
```

### 3. 启动前端与模型

```bash
docker compose -f deploy/compose/compose.yaml up -d web ollama
# 首次拉取模型（示例，实际以 P0 实测档位为准）
docker compose -f deploy/compose/compose.yaml exec ollama ollama pull qwen3:4b
```

访问 <http://127.0.0.1:8080>。模型档位与拉取命令会在 P0 基准测试后固定。

### 4. 本地开发

```bash
# 后端（在 backend/ 下）
uv sync
uv run pytest
uv run uvicorn app.main:app --reload

# 前端（在 frontend/ 下）
pnpm install
pnpm dev
```

本地开发默认连接 `localhost` 上的 PostgreSQL 与 Valkey，可用 `.env` 中的
`ZHIHUB_DATABASE_URL` / `ZHIHUB_VALKEY_URL` 覆盖。未启动数据库时
`/api/v1/health/live` 仍可用，`/api/v1/health/ready` 会返回 503。

## 仓库结构

```
backend/           FastAPI 模块化单体、Worker、迁移与测试
frontend/          React SPA
deploy/            Compose、Nginx、运维脚本
docs/              ADR 与设计文档
.github/           CI、CodeQL、安全扫描
```

后端按领域分模块：`backend/app/modules/<domain>/`，模块内部使用
`router → service → repository → model/schema`。跨模块只调用对方的 service。

## 安全与数据

- 不要把 `.env`、`data/`、模型权重、真实文档或代码快照提交到仓库。
- 审计日志是追加式的；应用路径只追加，不更新、不删除。
- 默认服务仅监听 `127.0.0.1`；开放到局域网前必须启用 HTTPS 与登录保护。
- 发现安全问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要公开开 issue。

## P0 已知限制

- 当前只实现了基础骨架；知识库、检索问答、图谱、同步、开放平台页面为占位页。
- 模型网关只有配置项与 Ollama 容器，尚未接入问答流程；P0 后续先完成本机模型档位基准测试。
- 登录尚无失败次数限制、密码重置与 OIDC；适合本机单管理员场景，不要直接暴露到公网。
- 备份脚本只写本地 `data/backups`，与数据同盘；外置盘/NAS/异地备份暂不处理。
- 任务与通知表尚未实现，当前只有 Celery 骨架与 `ping` 任务。
- 公开仓库已启用 `main` 分支保护、secret scanning / push protection、Dependabot 与 CodeQL；Actions 已固定到 commit SHA，由 Dependabot 持续更新。
- 已完成 Docker Compose 全栈验证（2026-12-31）：镜像构建、迁移、7 服务健康、Nginx 反向代理、初始化/登录、审计链与锚点、Celery 任务、本地备份、重启后数据持久化；详见 `docs/runbooks/compose-verification.md`。
- 尚未验证：Ollama 模型拉取与 CPU 推理基准、浏览器端完整 E2E、备份恢复演练。

## 文档

- 架构决策记录：[`docs/adr/0001-single-node-open-source-foundation.md`](docs/adr/0001-single-node-open-source-foundation.md)

## 许可证

本项目采用 [Apache License 2.0](LICENSE)。
