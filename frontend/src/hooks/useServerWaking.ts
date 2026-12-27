import { useEffect, useState } from 'react';
import { apiClient } from '../services/apiClient.ts';

const SLOW_AFTER_MS = 1200;
const RETRY_AFTER_MS = 3000;

/** Vrai quand le serveur gratuit met du temps à sortir de veille (« cold start »). */
export function useServerWaking(): boolean {
  const [waking, setWaking] = useState(false);

  useEffect(() => {
    let active = true;
    let retryTimer: ReturnType<typeof setTimeout>;
    const slowTimer = setTimeout(() => setWaking(true), SLOW_AFTER_MS);

    const check = () => {
      apiClient
        .checkHealth()
        .then(() => {
          if (!active) return;
          clearTimeout(slowTimer);
          setWaking(false);
        })
        .catch(() => {
          if (active) retryTimer = setTimeout(check, RETRY_AFTER_MS);
        });
    };
    check();

    return () => {
      active = false;
      clearTimeout(slowTimer);
      clearTimeout(retryTimer);
    };
  }, []);

  return waking;
}
