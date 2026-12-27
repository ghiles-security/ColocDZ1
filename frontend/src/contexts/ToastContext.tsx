import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { ToastStack, type ToastItem } from '../components/ToastStack.tsx';

const TOAST_DURATION_MS = 5000;
const MAX_TOASTS = 4;

interface Toasts {
  pushToast: (tone: ToastItem['tone'], message: string) => void;
}

const ToastContext = createContext<Toasts | null>(null);

/** Notifications temporaires de succès ou d'erreur. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const nextId = useRef(0);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback<Toasts['pushToast']>(
    (tone, message) => {
      nextId.current += 1;
      const id = String(nextId.current);
      setToasts((prev) => [...prev.slice(1 - MAX_TOASTS), { id, tone, message }]);
      setTimeout(() => dismiss(id), TOAST_DURATION_MS);
    },
    [dismiss]
  );

  const value = useMemo(() => ({ pushToast }), [pushToast]);
  return (
    <ToastContext.Provider value={value}>
      {children}
      <ToastStack toasts={toasts} onDismiss={dismiss} />
    </ToastContext.Provider>
  );
}

export function useToasts(): Toasts {
  const value = useContext(ToastContext);
  if (!value) throw new Error('useToasts doit être utilisé dans <ToastProvider>.');
  return value;
}
