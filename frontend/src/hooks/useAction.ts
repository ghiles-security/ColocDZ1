import { useCallback } from 'react';
import { useToasts } from '../contexts/ToastContext.tsx';
import { errorMessage } from '../services/apiClient.ts';

/** Exécute une action, puis affiche une notification de succès ou l'erreur du serveur. */
export function useAction() {
  const { pushToast } = useToasts();
  return useCallback(
    async (action: () => Promise<void>, successMessage: string): Promise<void> => {
      try {
        await action();
        pushToast('success', successMessage);
      } catch (err) {
        pushToast('error', errorMessage(err));
      }
    },
    [pushToast]
  );
}
