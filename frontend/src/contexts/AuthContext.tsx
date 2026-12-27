import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { ApiError, apiClient } from '../services/apiClient.ts';
import type { PublicUser } from '../types/coloc.ts';
import { clearToken, readToken, saveToken } from '../utils/session.ts';
import { useToasts } from './ToastContext.tsx';

interface Auth {
  user: PublicUser | null;
  /** Vrai pendant la vérification du token conservé dans l'onglet. */
  restoring: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<Auth | null>(null);

/** Session de l'utilisateur. Le token vit dans l'onglet et est revérifié par le serveur. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const { pushToast } = useToasts();
  const [user, setUser] = useState<PublicUser | null>(null);
  const [restoring, setRestoring] = useState(() => readToken() !== null);

  const logout = useCallback(() => {
    clearToken();
    apiClient.setToken(null);
    setUser(null);
  }, []);

  // Un 401 sur une route privée signifie que la session a expiré.
  useEffect(() => {
    apiClient.onUnauthorized = (message) => {
      logout();
      pushToast('error', message);
    };
    return () => {
      apiClient.onUnauthorized = null;
    };
  }, [logout, pushToast]);

  useEffect(() => {
    const token = readToken();
    if (!token) return;
    apiClient.setToken(token);
    apiClient
      .getProfile()
      .then((res) => setUser(res.user))
      .catch((err: unknown) => {
        // 401 : déjà traité ci-dessus. Sinon, le token reste valable pour un prochain essai.
        if (err instanceof ApiError && err.status !== 401) pushToast('error', err.message);
      })
      .finally(() => setRestoring(false));
  }, [pushToast]);

  const openSession = useCallback(
    (session: { user: PublicUser; token: string }) => {
      saveToken(session.token);
      apiClient.setToken(session.token);
      setUser(session.user);
      pushToast('success', `Bienvenue, ${session.user.fullName}.`);
    },
    [pushToast]
  );

  const value = useMemo<Auth>(
    () => ({
      user,
      restoring,
      login: async (email, password) => openSession(await apiClient.login(email, password)),
      register: async (fullName, email, password) =>
        openSession(await apiClient.register(fullName, email, password)),
      logout,
    }),
    [user, restoring, openSession, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth doit être utilisé dans <AuthProvider>.');
  return value;
}

/** À utiliser dans l'espace de travail, qui n'est affiché qu'une fois connecté. */
export function useAuthenticatedUser(): PublicUser {
  const { user } = useAuth();
  if (!user) throw new Error('Aucun utilisateur connecté.');
  return user;
}
