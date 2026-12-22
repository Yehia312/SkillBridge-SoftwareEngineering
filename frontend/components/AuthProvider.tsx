"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  apiClaimGuestData,
  apiGetMe,
  apiLogin,
  apiLogout,
  apiRegister,
  getStoredGuestToken,
  getStoredToken,
  setStoredGuestToken,
  setStoredToken,
  type User,
} from "../lib/api";

type AuthContextValue = {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (name: string, email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateSession: (nextToken: string, nextUser?: User) => void;
  clearSession: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

async function claimPendingGuestSession(token: string) {
  const guestToken = getStoredGuestToken();
  if (!guestToken) return;
  try {
    await apiClaimGuestData(token, guestToken);
  } catch {
    // Ignore stale or already-claimed guest tokens so sign-in still succeeds.
  } finally {
    setStoredGuestToken(null);
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const clearSession = useCallback(() => {
    setStoredToken(null);
    setToken(null);
    setUser(null);
  }, []);

  const updateSession = useCallback((nextToken: string, nextUser?: User) => {
    setStoredToken(nextToken);
    setToken(nextToken);
    if (nextUser) {
      setUser(nextUser);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const stored = getStoredToken();
    if (!stored) {
      clearSession();
      return;
    }
    try {
      const me = await apiGetMe(stored);
      setToken(stored);
      setUser(me);
    } catch {
      clearSession();
    }
  }, [clearSession]);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      const stored = getStoredToken();
      if (!stored) {
        if (active) setLoading(false);
        return;
      }
      try {
        const me = await apiGetMe(stored);
        if (active) {
          setToken(stored);
          setUser(me);
        }
      } catch {
        if (active) {
          clearSession();
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void hydrate();
    return () => {
      active = false;
    };
  }, [clearSession]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await apiLogin(email, password);
    setStoredToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    await claimPendingGuestSession(data.access_token);
    return data.user;
  }, []);

  const register = useCallback(
    async (name: string, email: string, password: string) => {
      const data = await apiRegister(name, email, password);
      setStoredToken(data.access_token);
      setToken(data.access_token);
      setUser(data.user);
      await claimPendingGuestSession(data.access_token);
      return data.user;
    },
    [],
  );

  const logout = useCallback(async () => {
    const activeToken = token ?? getStoredToken();
    try {
      if (activeToken) {
        await apiLogout(activeToken);
      }
    } catch {
      // Clear local session even if the server is unreachable or token expired.
    } finally {
      clearSession();
    }
  }, [clearSession, token]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      loading,
      login,
      register,
      logout,
      refreshUser,
      updateSession,
      clearSession,
    }),
    [user, token, loading, login, register, logout, refreshUser, updateSession, clearSession],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
