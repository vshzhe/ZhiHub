import { Alert, Card, Space, Tag, Typography } from "antd";

interface PlaceholderProps {
  title: string;
  phase: string;
  summary: string;
  bullets: string[];
}

function PlaceholderPage({ title, phase, summary, bullets }: PlaceholderProps) {
  return (
    <Space direction="vertical" size={20} style={{ width: "100%" }}>
      <div className="zhihub-page-header">
        <Space align="center" size={12}>
          <Typography.Title level={2} style={{ margin: 0 }}>
            {title}
          </Typography.Title>
          <Tag color="blue">计划于 {phase}</Tag>
        </Space>
        <Typography.Paragraph type="secondary" style={{ marginTop: 8, marginBottom: 0 }}>
          {summary}
        </Typography.Paragraph>
      </div>

      <Alert
        type="info"
        showIcon
        message="该模块尚未开放"
        description={`当前版本是 P0 基础骨架。此页面确认了导航、页面边界与状态约定，功能将在 ${phase} 按设计接入。`}
      />

      <Card title="将包含的能力">
        <ul style={{ margin: 0, paddingLeft: 20, lineHeight: 2 }}>
          {bullets.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Card>
    </Space>
  );
}

export function KnowledgePage() {
  return (
    <PlaceholderPage
      title="知识库"
      phase="P1"
      summary="把文档变成可检索、可追溯、可授权管理的知识来源。"
      bullets={[
        "空间、目录、上传队列与解析状态（逐文件显示阶段）",
        "文档版本、差异对比、分块检查器与重新解析",
        "负责人、标签、复核到期提示与归档下线",
        "权限继承、单独授权、回收站与审计",
      ]}
    />
  );
}

export function SearchPage() {
  return (
    <PlaceholderPage
      title="搜索问答"
      phase="P1"
      summary="先检索证据，再生成答案；每个结论都要能回到原文。"
      bullets={[
        "向量 + 全文混合召回与 RRF 融合，按范围与权限过滤",
        "SSE 流式问答、断线续传与取消生成",
        "引用角标、原文跳转与高亮，证据不足时明确说明",
        "反馈、历史与检索调试台",
      ]}
    />
  );
}

export function KnowledgeGraphPage() {
  return (
    <PlaceholderPage
      title="知识图谱"
      phase="P3"
      summary="用带证据的实体与关系回答“它们之间是什么关系”。"
      bullets={[
        "本体管理、实体/关系抽取与审核队列",
        "实体消歧、合并与回滚",
        "子图浏览、路径查询与节点/深度上限",
        "文档删除、更新或权限变化后的证据失效",
      ]}
    />
  );
}

export function CodeGraphPage() {
  return (
    <PlaceholderPage
      title="代码图谱"
      phase="P2"
      summary="从代码仓库构建符号与调用关系，支持影响分析并跳转到源码。"
      bullets={[
        "GitHub 仓库（本机已认证 remote）与本地仓库接入",
        "Python / TypeScript 优先索引，SCIP + tree-sitter",
        "符号调用方/被调用方、调用链与影响分析",
        "快照对比、覆盖率与启发式边标识",
      ]}
    />
  );
}

export function SyncPage() {
  return (
    <PlaceholderPage
      title="同步中心"
      phase="P4"
      summary="把外部数据源稳定、幂等、可重放地接入知识库。"
      bullets={[
        "本地目录、GitHub、通用 REST 连接器",
        "增量游标、全量对账、DLQ 与手动重放",
        "冲突处理（外部版本 vs 内部编辑）",
        "同步记录、失败原因与运行时间线",
      ]}
    />
  );
}

export function AnalyticsPage() {
  return (
    <PlaceholderPage
      title="分析中心"
      phase="P4"
      summary="从事件到指标，观察使用、质量、检索、代码、同步与成本。"
      bullets={[
        "问答量、无答案率、引用打开率与反馈分布",
        "检索耗时、排队时长与路由命中率",
        "代码索引覆盖率与同步成功率",
        "指标口径、数据延迟提示与对账",
      ]}
    />
  );
}

export function OpenPlatformPage() {
  return (
    <PlaceholderPage
      title="开放平台"
      phase="P4"
      summary="让脚本和外部系统安全地使用 ZhiHub，也把确定的信息送出去。"
      bullets={[
        "API Key、Scope、限流与过期/吊销",
        "Webhook 订阅、签名、重试与重放",
        "外部动作登记与白名单调用（不允许 LLM 自主触发）",
        "OpenAPI 文档与调用审计",
      ]}
    />
  );
}
