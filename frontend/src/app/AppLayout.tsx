import {
  ApiOutlined,
  BarChartOutlined,
  BookOutlined,
  CodeOutlined,
  DashboardOutlined,
  LogoutOutlined,
  SearchOutlined,
  SettingOutlined,
  ShareAltOutlined,
  SyncOutlined,
} from "@ant-design/icons";
import { App, Avatar, Badge, Button, Dropdown, Input, Layout, Menu, Tooltip, Typography } from "antd";
import type { InputRef, MenuProps } from "antd";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";

import { apiFetch, errorMessage } from "../lib/api";
import { queryKeys, useHealth } from "../lib/queries";
import type { Me } from "../lib/types";

const { Header, Sider, Content } = Layout;

const NAV_ITEMS: MenuProps["items"] = [
  { key: "/workbench", icon: <DashboardOutlined />, label: "工作台" },
  { key: "/knowledge", icon: <BookOutlined />, label: "知识库" },
  { key: "/search", icon: <SearchOutlined />, label: "搜索问答" },
  { key: "/kg", icon: <ShareAltOutlined />, label: "知识图谱" },
  { key: "/code", icon: <CodeOutlined />, label: "代码图谱" },
  { key: "/sync", icon: <SyncOutlined />, label: "同步中心" },
  { key: "/analytics", icon: <BarChartOutlined />, label: "分析中心" },
  { key: "/open", icon: <ApiOutlined />, label: "开放平台" },
  { key: "/admin", icon: <SettingOutlined />, label: "系统管理" },
];

function selectedKey(pathname: string): string {
  const match = NAV_ITEMS?.find(
    (item) => item && "key" in item && typeof item.key === "string" && pathname.startsWith(item.key),
  );
  return match && "key" in match && typeof match.key === "string" ? match.key : "/workbench";
}

export function AppLayout({ me }: { me: Me }) {
  const navigate = useNavigate();
  const location = useLocation();
  const healthQuery = useHealth();
  const queryClient = useQueryClient();
  const { message } = App.useApp();
  const searchRef = useRef<InputRef>(null);
  const [collapsed, setCollapsed] = useState(false);

  const logout = useMutation({
    mutationFn: () => apiFetch<void>("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      queryClient.clear();
      navigate("/workbench", { replace: true });
    },
    onError: (error) => message.error(errorMessage(error)),
  });

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const healthState = useMemo(() => {
    if (healthQuery.isError) {
      return { status: "error" as const, label: "后端离线" };
    }
    if (healthQuery.data?.status === "degraded") {
      return { status: "warning" as const, label: "服务降级" };
    }
    if (healthQuery.data?.status === "ok") {
      return { status: "success" as const, label: "服务正常" };
    }
    return { status: "processing" as const, label: "检查中" };
  }, [healthQuery.data, healthQuery.isError]);

  const userMenu: MenuProps = {
    items: [
      {
        key: "identity",
        disabled: true,
        label: (
          <div>
            <Typography.Text strong>{me.user.display_name}</Typography.Text>
            <br />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {me.user.email} · {me.role}
            </Typography.Text>
          </div>
        ),
      },
      { type: "divider" },
      {
        key: "logout",
        icon: <LogoutOutlined />,
        label: "退出登录",
        onClick: () => logout.mutate(),
      },
    ],
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <a href="#main-content" className="skip-link">
        跳转到主要内容
      </a>
      <Sider
        className="zhihub-sider"
        theme="light"
        breakpoint="lg"
        collapsedWidth={64}
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={224}
        style={{ borderRight: "1px solid #e5e7eb" }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            height: 64,
            padding: collapsed ? "0 20px" : "0 20px",
            overflow: "hidden",
          }}
        >
          <div
            aria-hidden="true"
            style={{
              width: 32,
              height: 32,
              borderRadius: 8,
              background: "#2563eb",
              color: "#fff",
              fontWeight: 700,
              display: "grid",
              placeItems: "center",
              flex: "0 0 auto",
            }}
          >
            Z
          </div>
          {!collapsed && (
            <div>
              <Typography.Text strong style={{ fontSize: 16 }}>
                ZhiHub
              </Typography.Text>
              <div>
                <Typography.Text type="secondary" style={{ fontSize: 11 }}>
                  {me.workspace.name}
                </Typography.Text>
              </div>
            </div>
          )}
        </div>
        <Menu
          mode="inline"
          selectedKeys={[selectedKey(location.pathname)]}
          items={NAV_ITEMS}
          onClick={({ key }) => navigate(key)}
          aria-label="主导航"
        />
      </Sider>

      <Layout>
        <Header
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 16,
            height: 64,
            padding: "0 20px",
            background: "#fff",
            borderBottom: "1px solid #e5e7eb",
          }}
        >
          <Input
            ref={searchRef}
            allowClear
            prefix={<SearchOutlined />}
            placeholder="搜索或提问（Ctrl / ⌘ + K）"
            aria-label="全局搜索或提问"
            style={{ maxWidth: 420 }}
            onPressEnter={() =>
              message.info("搜索与问答界面将在 P1 开放；当前 P0 先完成基础骨架。")
            }
          />
          <div style={{ display: "flex", alignItems: "center", gap: 16, flex: "0 0 auto" }}>
            <Tooltip title={healthQuery.data ? `版本 ${healthQuery.data.version}` : "等待后端响应"}>
              <span aria-live="polite">
                <Badge status={healthState.status} text={healthState.label} />
              </span>
            </Tooltip>
            <Dropdown menu={userMenu} trigger={["click"]} placement="bottomRight">
              <Button type="text" style={{ height: 40, paddingInline: 8 }} aria-label="打开用户菜单">
                <Avatar size={28} style={{ background: "#dbeafe", color: "#1d4ed8" }}>
                  {me.user.display_name.slice(0, 1).toUpperCase()}
                </Avatar>
                <span style={{ marginLeft: 8 }}>{me.user.display_name}</span>
              </Button>
            </Dropdown>
          </div>
        </Header>

        <Content>
          <main id="main-content" className="zhihub-main" tabIndex={-1}>
            <Outlet />
          </main>
        </Content>
      </Layout>
    </Layout>
  );
}
