import { Alert, Button, Card, Form, Input, Result, Space, Spin, Typography } from "antd";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { apiFetch, errorMessage } from "../lib/api";
import { queryKeys, useAuthStatus } from "../lib/queries";
import type { Me } from "../lib/types";

interface BootstrapValues {
  email: string;
  display_name: string;
  workspace_name: string;
  password: string;
  confirm: string;
}

interface LoginValues {
  email: string;
  password: string;
}

export function AuthPage() {
  const statusQuery = useAuthStatus();
  const queryClient = useQueryClient();
  const [form] = Form.useForm<BootstrapValues>();
  const bootstrapped = statusQuery.data?.bootstrapped ?? false;

  const authMutation = useMutation({
    mutationFn: async (values: BootstrapValues | LoginValues) => {
      const endpoint = bootstrapped ? "/auth/login" : "/auth/bootstrap";
      const body = bootstrapped
        ? { email: values.email, password: values.password }
        : {
            email: values.email,
            password: values.password,
            display_name: (values as BootstrapValues).display_name,
            workspace_name: (values as BootstrapValues).workspace_name,
          };
      return apiFetch<Me>(endpoint, { method: "POST", body });
    },
    onSuccess: async (me) => {
      queryClient.setQueryData(queryKeys.me, me);
      await queryClient.invalidateQueries({ queryKey: queryKeys.authStatus });
    },
  });

  if (statusQuery.isLoading) {
    return (
      <div className="zhihub-auth">
        <Spin size="large" tip="正在检查初始化状态…">
          <div style={{ width: 240, height: 80 }} />
        </Spin>
      </div>
    );
  }

  if (statusQuery.isError) {
    return (
      <div className="zhihub-auth">
        <Card className="zhihub-auth-card">
          <Result
            status="warning"
            title="暂时无法连接后端"
            subTitle={errorMessage(statusQuery.error)}
            extra={
              <Button type="primary" onClick={() => void statusQuery.refetch()}>
                重试
              </Button>
            }
          />
        </Card>
      </div>
    );
  }

  return (
    <div className="zhihub-auth">
      <Card className="zhihub-auth-card">
        <Space direction="vertical" size={4} style={{ marginBottom: 20 }}>
          <Typography.Title level={3} style={{ margin: 0 }}>
            ZhiHub
          </Typography.Title>
          <Typography.Text type="secondary">
            {bootstrapped
              ? "登录你的研发知识空间"
              : "首次使用：创建第一位管理员与默认工作空间"}
          </Typography.Text>
        </Space>

        {!bootstrapped && (
          <Alert
            type="info"
            showIcon
            style={{ marginBottom: 16 }}
            message="初始化只能执行一次"
            description="此页面只会出现在没有任何用户时；创建完成后该入口自动关闭。"
          />
        )}

        {authMutation.isError && (
          <Alert
            type="error"
            showIcon
            style={{ marginBottom: 16 }}
            message={errorMessage(authMutation.error)}
          />
        )}

        <Form
          form={form}
          layout="vertical"
          requiredMark={bootstrapped ? false : "optional"}
          initialValues={{ workspace_name: "Default" }}
          onFinish={(values) => authMutation.mutate(values)}
        >
          <Form.Item
            label="邮箱"
            name="email"
            rules={[
              { required: true, message: "请输入邮箱" },
              { type: "email", message: "邮箱格式不正确" },
            ]}
          >
            <Input autoComplete="email" placeholder="you@example.com" />
          </Form.Item>

          {!bootstrapped && (
            <>
              <Form.Item
                label="显示名称"
                name="display_name"
                rules={[{ required: true, message: "请输入显示名称" }]}
              >
                <Input autoComplete="name" placeholder="例如：管理员" />
              </Form.Item>
              <Form.Item
                label="工作空间名称"
                name="workspace_name"
                rules={[{ required: true, message: "请输入工作空间名称" }]}
              >
                <Input placeholder="Default" />
              </Form.Item>
            </>
          )}

          <Form.Item
            label="密码"
            name="password"
            extra={bootstrapped ? undefined : "至少 12 个字符，不要以空格开头或结尾"}
            rules={
              bootstrapped
                ? [{ required: true, message: "请输入密码" }]
                : [
                    { required: true, message: "请输入密码" },
                    { min: 12, message: "密码至少 12 个字符" },
                  ]
            }
          >
            <Input.Password
              autoComplete={bootstrapped ? "current-password" : "new-password"}
              placeholder="输入密码"
            />
          </Form.Item>

          {!bootstrapped && (
            <Form.Item
              label="确认密码"
              name="confirm"
              dependencies={["password"]}
              rules={[
                { required: true, message: "请再次输入密码" },
                ({ getFieldValue }) => ({
                  validator(_, value: string) {
                    if (!value || getFieldValue("password") === value) {
                      return Promise.resolve();
                    }
                    return Promise.reject(new Error("两次输入的密码不一致"));
                  },
                }),
              ]}
            >
              <Input.Password autoComplete="new-password" placeholder="再次输入密码" />
            </Form.Item>
          )}

          <Button type="primary" htmlType="submit" block loading={authMutation.isPending}>
            {bootstrapped ? "登录" : "创建管理员并进入"}
          </Button>
        </Form>

        <Typography.Paragraph type="secondary" style={{ marginTop: 16, marginBottom: 0 }}>
          默认仅监听本机地址。公开到局域网前，请启用 HTTPS 并设置安全 Cookie。
        </Typography.Paragraph>
      </Card>
    </div>
  );
}
