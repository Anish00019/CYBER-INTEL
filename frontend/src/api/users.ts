import { apiClient } from "./client";
import type { UserPublic } from "../types/auth";

export async function listInvestigators(): Promise<UserPublic[]> {
  const response = await apiClient.get<UserPublic[]>("/users/investigators");
  return response.data;
}
