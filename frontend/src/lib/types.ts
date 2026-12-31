export interface User {
  id: string;
  email: string;
  display_name: string;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
}

export interface Me {
  user: User;
  workspace: Workspace;
  role: string;
}

export interface AuthStatus {
  bootstrapped: boolean;
}

export interface Health {
  status: "ok" | "degraded";
  version: string;
  checks: Record<string, string>;
}

export interface Meta {
  name: string;
  version: string;
  model_profile: "light" | "quality";
  max_upload_bytes: number;
}
