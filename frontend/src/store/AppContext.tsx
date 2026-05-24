import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { getMe } from "../api";
import type { User } from "../types";

type AppState = {
  user: User | null;
  authLoading: boolean;
  currentPlanId: string | null;
  setCurrentPlanId: (id: string | null) => void;
  refreshUser: () => Promise<void>;
  clearUser: () => void;
};

const AppContext = createContext<AppState | undefined>(undefined);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [currentPlanId, setCurrentPlanId] = useState<string | null>(null);

  const refreshUser = useCallback(async () => {
    try {
      const me = await getMe();
      setUser(me);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    refreshUser().finally(() => setAuthLoading(false));
  }, [refreshUser]);

  const clearUser = useCallback(() => setUser(null), []);

  const value = useMemo(
    () => ({
      user,
      authLoading,
      currentPlanId,
      setCurrentPlanId,
      refreshUser,
      clearUser,
    }),
    [user, authLoading, currentPlanId, refreshUser, clearUser],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppState() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useAppState must be inside AppProvider");
  return ctx;
}
