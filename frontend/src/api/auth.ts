import { apiClient } from "./client";
import type {
  LoginPayload,
  LogoutResponse,
  RegisterPayload,
  RegisterResponse,
  TokenResponse,
  UserPublic,
} from "../types/auth";

export async function registerCitizen(payload: RegisterPayload): Promise<RegisterResponse> {
  const response = await apiClient.post<RegisterResponse>("/auth/register", payload);
  return response.data;
}

export async function login(payload: LoginPayload): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>("/auth/login", payload);
  return response.data;
}

export async function getCurrentUser(): Promise<UserPublic> {
  const response = await apiClient.get<UserPublic>("/auth/me");
  return response.data;
}

export async function logout(): Promise<LogoutResponse> {
  const response = await apiClient.post<LogoutResponse>("/auth/logout");
  return response.data;
}
