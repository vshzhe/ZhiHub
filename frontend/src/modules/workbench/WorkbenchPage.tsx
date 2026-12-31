import { ArrowRightOutlined } from "@ant-design/icons";
import { Alert, Button, Card, Col, List, Row, Space, Tag, Typography } from "antd";
import { Link, useNavigate } from "react-router-dom";

import { useMe, useMeta } from "../../lib/queries";

const CAPABILITIES = [
  {
    key: "knowledge",
    title: "知识库与检索问答",
    phase: "P1",
    color: "blue",
    description: "上传、解析、版本与分块；混合检索、流式回答与引用溯源。",
    path: "/knowledge",
  },
  {
    key: "code",
    title: "代码图谱",
    phase: "P2",
    color: "purple",
    description: "GitHub 仓库索引、符号与调用关系、调用链与影响分析。",
    path: "/code",
  },
  {
    key: "kg",
    title: "知识图谱",
    phase: "P3",
    color: "cyan",
    description: "本体、抽取、审核、消歧，以及带证据的路径与子图查询。",
    path: "/kg",
  },
  {
    key: "sync",
    title: "同步与开放接口",
    phase: "P4",
    color: "gold",
    description: "本地目录、GitHub、REST 同步；开放 API、Webhook 与外部动作。",
    path: "/sync",
  },
] as const;

export function WorkbenchPage() {
  const navigate = useNavigate();
  const meQuery = useMe();
  const metaQuery = useMeta();
  const displayName = meQuery.data?.user.display_name ?? "你好";

  return (
    <Space direction="vertical" size={20} style={{ width: "100%" }}>
      <div className="zhihub-page-header">
        <Typography.Title level={2} style={{ marginTop: 0, marginBottom: 4 }}>
          {displayName}，欢迎回来
        </Typography.Title>
        <Typography.Text type="secondary">
          {meQuery.data?.workspace.name ?? "工作空间"} · 模型档位{" "}
          {metaQuery.data?.model_profile === "quality" ? "质量档" : "轻量档"}
        </Typography.Text>
      </div>

      <Alert
        type="info"
        showIcon
        message="当前是 P0 基础骨架"
        description="已打通登录、权限判定、审计与任务/通知基础。知识库、图谱与同步页面为规划占位，将在 P1–P4 逐步替换为可用功能。"
        action={
          <Button size="small" type="primary" onClick={() => navigate("/admin")}>
            查看审计
          </Button>
        }
      />

      <Row gutter={[16, 16]}>
        {CAPABILITIES.map((item) => (
          <Col xs={24} sm={12} xl={6} key={item.key}>
            <Link
              to={item.path}
              style={{ display: "block", height: "100%", color: "inherit", textDecoration: "none" }}
              aria-label={`${item.title}（${item.phase}）`}
            >
              <Card hoverable style={{ height: "100%" }}>
                <Space direction="vertical" size={8} style={{ width: "100%" }}>
                  <Space style={{ justifyContent: "space-between", width: "100%" }}>
                    <Typography.Text strong>{item.title}</Typography.Text>
                    <Tag color={item.color}>{item.phase}</Tag>
                  </Space>
                  <Typography.Paragraph type="secondary" style={{ marginBottom: 8, minHeight: 44 }}>
                    {item.description}
                  </Typography.Paragraph>
                  <Typography.Text style={{ color: "#2563eb" }}>
                    查看规划 <ArrowRightOutlined />
                  </Typography.Text>
                </Space>
              </Card>
            </Link>
          </Col>
        ))}
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="P0 已具备的能力">
            <List
              size="small"
              dataSource={[
                "单管理员初始化、登录、登出与 HttpOnly 会话",
                "工作空间与角色 + 资源 ACL 权限策略",
                "追加式审计：哈希链、篡改检测、签名锚点",
                "事务性 Outbox 表与 Alembic 初始迁移",
                "请求 ID、RFC 9457 错误体、安全响应头与 JSON 日志",
                "本机 CPU 模型网关配置（Ollama）",
              ]}
              renderItem={(item) => <List.Item>{item}</List.Item>}
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="接下来的顺序">
            <List
              size="small"
              dataSource={[
                "P0：模型档位基准测试、任务与通知、GitHub 公开仓库与 CI",
                "P1：文档解析、分块、pgvector + 全文混合检索、SSE 问答与引用",
                "P2：GitHub 仓库接入、Python/TS 索引、调用链与影响分析",
                "P3：知识图谱本体、抽取审核与证据链",
                "P4：同步中心、开放 API、Webhook、外部动作与分析看板",
              ]}
              renderItem={(item) => <List.Item>{item}</List.Item>}
            />
          </Card>
        </Col>
      </Row>
    </Space>
  );
}
