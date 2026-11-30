import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { TOKEN_KEY } from "./api";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(!localStorage.getItem(TOKEN_KEY));

  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) return;
    api.get("/auth/me/").then((r) => setUser(r.data)).catch(() => {}).finally(() => setReady(true));
  }, []);

  useEffect(() => {
    const onLogout = () => setUser(null);
    window.addEventListener("artmind:logout", onLogout);
    return () => window.removeEventListener("artmind:logout", onLogout);
  }, []);

  const accept = useCallback((data) => {
    localStorage.setItem(TOKEN_KEY, data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const value = useMemo(
    () => ({
      user,
      ready,
      setUser,
      login: async (identifier, password) => accept((await api.post("/auth/login/", { identifier, password })).data),
      register: async (payload) => accept((await api.post("/auth/register/", payload)).data),
      logout: async () => {
        try { await api.post("/auth/logout/"); } catch { /* token may already be invalid */ }
        localStorage.removeItem(TOKEN_KEY);
        setUser(null);
      },
    }),
    [user, ready, accept]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
