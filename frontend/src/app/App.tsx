import { App as AntApp, ConfigProvider, Spin } from "antd";
import zhCN from "antd/locale/zh_CN";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AdminPage } from "../modules/admin/AdminPage";
import {
  AnalyticsPage,
  CodeGraphPage,
  KnowledgeGraphPage,
  KnowledgePage,
  OpenPlatformPage,
  SearchPage,
  SyncPage,
} from "../modules/ModulePages";
import { WorkbenchPage } from "../modules/workbench/WorkbenchPage";
import { useMe } from "../lib/queries";
import { AppLayout } from "./AppLayout";
import { AuthPage } from "./AuthPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 0,
      staleTime: 30_000,
    },
  },
});

function CenteredSpin() {
  return (
    <div className="zhihub-auth" role="status" aria-live="polite">
      <Spin size="large" tip="正在加载 ZhiHub…">
        <div style={{ width: 160, height: 80 }} />
      </Spin>
    </div>
  );
}

function AuthenticatedRoutes() {
  const meQuery = useMe();

  if (meQuery.isLoading) {
    return <CenteredSpin />;
  }
  if (!meQuery.data) {
    return <AuthPage />;
  }

  return (
    <Routes>
      <Route element={<AppLayout me={meQuery.data} />}>
        <Route index element={<Navigate to="/workbench" replace />} />
        <Route path="/workbench" element={<WorkbenchPage />} />
        <Route path="/knowledge" element={<KnowledgePage />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/kg" element={<KnowledgeGraphPage />} />
        <Route path="/code" element={<CodeGraphPage />} />
        <Route path="/sync" element={<SyncPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/open" element={<OpenPlatformPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="*" element={<Navigate to="/workbench" replace />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: "#2563eb",
          borderRadius: 8,
          fontFamily:
            '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
        },
      }}
    >
      <AntApp>
        <QueryClientProvider client={queryClient}>
          <BrowserRouter>
            <AuthenticatedRoutes />
          </BrowserRouter>
        </QueryClientProvider>
      </AntApp>
    </ConfigProvider>
  );
}
