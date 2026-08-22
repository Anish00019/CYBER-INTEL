import {
  createContext,
  PropsWithChildren,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { getCurrentUser, login as loginRequest, logout as logoutRequest } from "../api/auth";
import { TOKEN_STORAGE_KEY, USER_STORAGE_KEY } from "../api/client";
import type { LoginPayload, UserPublic } from "../types/auth";

interface AuthContextValue {
  user: UserPublic | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function readStoredUser(): UserPublic | null {
  const raw = localStorage.getItem(USER_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserPublic;
  } catch {
    localStorage.removeItem(USER_STORAGE_KEY);
    return null;
  }
}

export function AuthProvider({ children }: PropsWithChildren) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState<UserPublic | null>(() => readStoredUser());
  const [isLoading, setIsLoading] = useState<boolean>(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)));

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const storeSession = useCallback((nextToken: string, nextUser: UserPublic) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, nextToken);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  }, []);

  const refreshUser = useCallback(async () => {
    const current = await getCurrentUser();
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(current));
    setUser(current);
  }, []);

  useEffect(() => {
    let active = true;
    const tokenAtStart = token;

    async function bootstrap() {
      if (!tokenAtStart) {
        setIsLoading(false);
        return;
      }

      try {
        const current = await getCurrentUser();
        if (active) {
          localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(current));
          setUser(current);
        }
      } catch {
        // Avoid a stale startup /auth/me request clearing a newer token created
        // by a successful login in another render cycle.
        if (active && localStorage.getItem(TOKEN_STORAGE_KEY) === tokenAtStart) {
          clearSession();
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }

    void bootstrap();
    return () => {
      active = false;
    };
  }, [clearSession, token]);

  const login = useCallback(
    async (payload: LoginPayload) => {
      // Remove stale tokens before login so follow-up protected requests cannot
      // be affected by an old invalid session.
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
      setToken(null);
      setUser(null);
      setIsLoading(false);

      const response = await loginRequest(payload);
      storeSession(response.access_token, response.user);
    },
    [storeSession],
  );

  const logout = useCallback(async () => {
    try {
      if (token) await logoutRequest();
    } finally {
      clearSession();
    }
  }, [clearSession, token]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(token && user),
      isLoading,
      login,
      logout,
      refreshUser,
    }),
    [isLoading, login, logout, refreshUser, token, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
