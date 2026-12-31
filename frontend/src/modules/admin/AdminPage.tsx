import { SafetyCertificateOutlined, SafetyOutlined } from "@ant-design/icons";
import {
  Alert,
  App,
  Button,
  Card,
  Col,
  Row,
  Space,
  Statistic,
  Table,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch, errorMessage } from "../../lib/api";
import { formatUtc, shortHash } from "../../lib/format";
import { useMe } from "../../lib/queries";

interface AuditLog {
  id: string;
  seq: number;
  actor_type: string;
  actor_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  result: string;
  summary: Record<string, unknown> | null;
  request_id: string;
  ip_address: string;
  created_at: string;
  prev_hash: string;
  entry_hash: string;
}

interface AuditList {
  items: AuditLog[];
  next_after_seq: number;
  has_more: boolean;
}

interface AuditVerify {
  valid: boolean;
  count: number;
  state_seq: number | null;
  first_invalid_seq: number | null;
  reason: string | null;
}

interface AuditAnchor {
  id: string;
  seq: number;
  entry_hash: string;
  signature: string;
  file_path: string;
  created_at: string;
}

export function AdminPage() {
  const { message } = App.useApp();
  const meQuery = useMe();
  const queryClient = useQueryClient();

  const logsQuery = useQuery({
    queryKey: ["audit", "logs"],
    queryFn: () => apiFetch<AuditList>("/audit/logs?limit=50"),
  });

  const verifyQuery = useQuery({
    queryKey: ["audit", "verify"],
    queryFn: () => apiFetch<AuditVerify>("/audit/verify"),
  });

  const anchorMutation = useMutation({
    mutationFn: () => apiFetch<AuditAnchor>("/audit/anchors", { method: "POST" }),
    onSuccess: async (anchor) => {
      message.success(`已为第 ${anchor.seq} 条审计记录生成签名锚点`);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["audit", "logs"] }),
        queryClient.invalidateQueries({ queryKey: ["audit", "verify"] }),
      ]);
    },
    onError: (error) => message.error(errorMessage(error)),
  });

  const columns: ColumnsType<AuditLog> = [
    { title: "序号", dataIndex: "seq", width: 72, fixed: "left" },
    {
      title: "时间（本地）",
      dataIndex: "created_at",
      width: 190,
      render: (value: string) => formatUtc(value),
    },
    { title: "操作者", dataIndex: "actor_id", width: 120, ellipsis: true },
    {
      title: "动作",
      dataIndex: "action",
      width: 150,
      render: (value: string) => <Tag color="blue">{value}</Tag>,
    },
    {
      title: "资源",
      key: "resource",
      width: 190,
      render: (_, row) => `${row.resource_type} / ${row.resource_id}`,
      ellipsis: true,
    },
    {
      title: "结果",
      dataIndex: "result",
      width: 90,
      render: (value: string) =>
        value === "success" ? <Tag color="green">成功</Tag> : <Tag color="red">{value}</Tag>,
    },
    {
      title: "请求 ID",
      dataIndex: "request_id",
      width: 150,
      ellipsis: true,
    },
    {
      title: "条目哈希",
      dataIndex: "entry_hash",
      width: 160,
      render: (value: string) => (
        <Tooltip title={value}>
          <Typography.Text code>{shortHash(value)}</Typography.Text>
        </Tooltip>
      ),
    },
  ];

  const verify = verifyQuery.data;
  const valid = verify?.valid === true;

  return (
    <Space direction="vertical" size={20} style={{ width: "100%" }}>
      <div className="zhihub-page-header">
        <Typography.Title level={2} style={{ marginTop: 0, marginBottom: 4 }}>
          系统管理
        </Typography.Title>
        <Typography.Text type="secondary">
          {meQuery.data?.user.email} · {meQuery.data?.role} · 当前 P0 仅开放审计与系统状态
        </Typography.Text>
      </div>

      {verifyQuery.isError && (
        <Alert type="error" showIcon message="无法获取审计校验结果" description={errorMessage(verifyQuery.error)} />
      )}

      <Row gutter={[16, 16]}>
        <Col xs={24} md={8}>
          <Card>
            <Statistic
              title="审计链状态"
              value={verify ? (valid ? "完整" : "异常") : "检查中"}
              prefix={
                valid ? (
                  <SafetyCertificateOutlined style={{ color: "#16a34a" }} />
                ) : (
                  <SafetyOutlined style={{ color: verify ? "#dc2626" : "#9ca3af" }} />
                )
              }
              valueStyle={{ color: verify ? (valid ? "#16a34a" : "#dc2626") : undefined }}
            />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            <Statistic title="已校验记录数" value={verify?.count ?? "—"} />
            <Typography.Text type="secondary">链头序号 {verify?.state_seq ?? "—"}</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            <Space direction="vertical">
              <Button
                icon={<SafetyCertificateOutlined />}
                loading={anchorMutation.isPending}
                onClick={() => anchorMutation.mutate()}
              >
                生成签名锚点
              </Button>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                锚点文件在 data/anchors 下；请随备份一起复制到独立存储。
              </Typography.Text>
            </Space>
          </Card>
        </Col>
      </Row>

      {verify && !verify.valid && (
        <Alert
          type="error"
          showIcon
          message="审计哈希链校验失败"
          description={`首个异常序号：${verify.first_invalid_seq ?? "未知"}，原因：${verify.reason ?? "未知"}。请立即停止写入并排查。`}
        />
      )}

      {verify?.valid && (
        <Alert type="success" showIcon message="审计链完整，未发现篡改痕迹" />
      )}

      <Card
        title="审计日志"
        extra={
          <Button
            onClick={() => {
              void logsQuery.refetch();
              void verifyQuery.refetch();
            }}
            loading={logsQuery.isFetching || verifyQuery.isFetching}
          >
            刷新
          </Button>
        }
      >
        {logsQuery.isError ? (
          <Alert type="error" showIcon message="加载审计日志失败" description={errorMessage(logsQuery.error)} />
        ) : (
          <Table<AuditLog>
            rowKey="id"
            size="small"
            loading={logsQuery.isLoading}
            columns={columns}
            dataSource={logsQuery.data?.items ?? []}
            scroll={{ x: 1100 }}
            pagination={false}
            locale={{ emptyText: "暂无审计记录" }}
          />
        )}
      </Card>
    </Space>
  );
}
