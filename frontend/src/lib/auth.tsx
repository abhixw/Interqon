import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useMemo, type ReactNode } from "react";
import { api } from "./api";
import type { User } from "./types";

interface AuthValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  // Drop every cached view of the previous user's data, but keep the session query itself
  // (its observer lives here) and set it directly.
  const switchUser = (user: User | null) => {
    qc.removeQueries({ predicate: (q) => q.queryKey[0] !== "me" });
    qc.setQueryData(["me"], user);
  };
  const me = useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      const res = await api.get<{ user: User | null }>("/auth/session");
      return res.user;
    },
    staleTime: Infinity,
    retry: false,
  });

  const value = useMemo<AuthValue>(
    () => ({
      user: me.data ?? null,
      loading: me.isLoading,
      async login(email, password) {
        switchUser(await api.post<User>("/auth/login", { email, password }));
      },
      async register(name, email, password) {
        switchUser(await api.post<User>("/auth/register", { name, email, password }));
      },
      async logout() {
        await api.post("/auth/logout");
        switchUser(null);
      },
    }),
    [me.data, me.isLoading],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
