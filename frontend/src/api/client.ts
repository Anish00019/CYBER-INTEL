import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

export const TOKEN_STORAGE_KEY = "cyber_intel_access_token";
export const USER_STORAGE_KEY = "cyber_intel_user";

export interface ApiErrorMessage {
  code: string;
  message: string;
}

interface StructuredErrorDetail {
  code?: string;
  message?: string;
}

interface BackendErrorResponse {
  detail?: StructuredErrorDetail | StructuredErrorDetail[] | string;
}

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api/v1",
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function parseApiError(error: unknown, fallback = "Something went wrong."): ApiErrorMessage {
  if (!axios.isAxiosError(error)) {
    return { code: "CLIENT_ERROR", message: fallback };
  }

  const axiosError = error as AxiosError<BackendErrorResponse>;
  const status = axiosError.response?.status;
  const detail = axiosError.response?.data?.detail;

  if (typeof detail === "string") {
    return { code: `HTTP_${status ?? "ERROR"}`, message: detail };
  }

  if (Array.isArray(detail)) {
    const first = detail[0];
    if (first) {
      return {
        code: first.code ?? `HTTP_${status ?? "ERROR"}`,
        message: first.message ?? "Please check the highlighted fields.",
      };
    }
  } else if (detail && typeof detail === "object") {
    return {
      code: detail.code ?? `HTTP_${status ?? "ERROR"}`,
      message: detail.message ?? fallback,
    };
  }

  if (axiosError.code === "ERR_NETWORK") {
    return {
      code: "NETWORK_ERROR",
      message: "Unable to reach the CYBER-INTEL API. Confirm the backend is running.",
    };
  }

  return {
    code: `HTTP_${status ?? "ERROR"}`,
    message: axiosError.message || fallback,
  };
}
