export type RoleName = "CITIZEN" | "INVESTIGATOR" | "ADMIN" | string;

export interface UserPublic {
  id: string;
  full_name: string;
  email: string;
  phone_number?: string | null;
  role: RoleName;
  permissions: string[];
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  phone_number?: string | null;
  password: string;
}

export interface RegisterResponse {
  message: string;
  user: UserPublic;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_at: string;
  user: UserPublic;
}

export interface LogoutResponse {
  message: string;
}
