import { useQuery } from "@tanstack/react-query";

import { apiFetch } from "./api";
import type { AuthStatus, Health, Me, Meta } from "./types";

export const queryKeys = {
  me: ["auth", "me"] as const,
  authStatus: ["auth", "status"] as const,
  health: ["platform", "health"] as const,
  meta: ["platform", "meta"] as const,
};

export function useMe() {
  return useQuery({
    queryKey: queryKeys.me,
    queryFn: () => apiFetch<Me>("/auth/me"),
    retry: false,
    staleTime: 60_000,
  });
}

export function useAuthStatus() {
  return useQuery({
    queryKey: queryKeys.authStatus,
    queryFn: () => apiFetch<AuthStatus>("/auth/status"),
    retry: false,
  });
}

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: () => apiFetch<Health>("/health"),
    refetchInterval: 30_000,
    retry: false,
  });
}

export function useMeta() {
  return useQuery({
    queryKey: queryKeys.meta,
    queryFn: () => apiFetch<Meta>("/meta"),
    staleTime: 5 * 60_000,
  });
}
