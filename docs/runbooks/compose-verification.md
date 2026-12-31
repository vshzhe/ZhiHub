# Compose 部署验证记录

- 日期：2026-12-31
- 环境：Windows 11 Pro / Docker Desktop 29.3.1 / Docker Compose v5.1.1 / WSL2
- 代码版本：`737d768` + 本次修复（外键顺序、Dockerfile 语法头、Ollama 宿主端口可配置）
- 默认端口：web `127.0.0.1:8080`、api `127.0.0.1:8000`、postgres `127.0.0.1:5432`、Ollama 宿主 `127.0.0.1:11435`（本机 11434 已被占用）

## 启动

```bash
cp .env.example .env
# 修改 SESSION_SECRET、POSTGRES_PASSWORD；如 11434 被占用，设置 OLLAMA_HOST_PORT=11435
docker compose --env-file .env -f deploy/compose/compose.yaml build
docker compose --env-file .env -f deploy/compose/compose.yaml up -d
docker compose --env-file .env -f deploy/compose/compose.yaml ps
```

预期 7 个服务：`postgres`、`valkey`、`api`、`worker`、`beat`、`web`、`ollama`。除 `worker`、`beat` 外均有健康检查。

## 已验证项

| 检查 | 方式 | 结果 |
|---|---|---|
| 镜像构建 | `compose build` | api / worker / beat / web 构建成功 |
| 数据库迁移 | api 启动命令 `alembic upgrade head` | 10 张业务表 + `alembic_version` 创建成功 |
| 服务健康 | `compose ps`、`/api/v1/health` | 全部 healthy 或 running；health 返回 ok |
| Nginx 代理 | `GET http://127.0.0.1:8080/api/v1/health` | 200，透传请求 ID 与安全头 |
| 前端壳 | `GET http://127.0.0.1:8080/` | 返回 `ZhiHub` 页面，CSP 头存在 |
| Ollama 可达 | `GET http://127.0.0.1:11435/api/version` | 返回版本，健康 |
| CSRF 防护 | 初始化请求不带 `X-Requested-With` | 403 `csrf_header_required` |
| 初始化管理员 | `POST /api/v1/auth/bootstrap` | 201，创建用户、工作空间、管理员成员关系与审计记录 |
| 会话 | `/auth/me`、登出、错误密码、正确密码登录 | 200 / 204 / 401 / 200 |
| 审计链 | `/api/v1/audit/verify` | 4 条记录全部 valid |
| 签名锚点 | `POST /api/v1/audit/anchors` | 201，容器内生成 `/data/anchors/anchor-000000000001.json` |
| Celery | worker 内 `ping.delay().get()` | 返回 `pong` |
| 备份脚本 | `sh deploy/scripts/backup.sh` | 生成 `postgres.dump`、`SHA256SUMS` 与 `/data` 副本 |
| 持久化 | `compose down`（不删卷）后 `up -d` | 数据仍在，`bootstrapped:true`，可再次登录 |

## 验证中发现并修复的问题

1. **PostgreSQL 外键顺序**：初始化时 `workspace`、`user`、`membership` 一次性 `add_all`，PostgreSQL 强制外键导致 membership 先插入而失败。SQLite 测试默认不启用外键，因此未暴露。
   - 修复：先 flush workspace 与 user，再插入 membership。
   - 测试：SQLite 测试连接开启 `PRAGMA foreign_keys=ON`，与 PostgreSQL 行为一致。
2. **Ollama 端口冲突**：本机 11434 已被占用，Compose 绑定失败。宿主端口改为 `${OLLAMA_HOST_PORT:-11434}`。
3. **Dockerfile 语法头**：`# syntax=docker/dockerfile:1.7` 依赖外部镜像，镜像源异常时构建失败。移除该指令，基础功能不依赖它。

## 尚未验证

- 拉取模型并用 CPU 进行问答（P0 模型档位基准测试）。
- 浏览器端完整交互（登录、审计页、占位页导航）的自动化 E2E。
- 从备份恢复数据库与本地目录。
- 关闭系统代理/代理异常时的镜像拉取与 GitHub 访问。

## 清理

```bash
# 停止但保留数据
docker compose --env-file .env -f deploy/compose/compose.yaml down
# 彻底清理（会删除数据库、对象与模型卷）
docker compose --env-file .env -f deploy/compose/compose.yaml down -v
```
