import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { errorMessage, apiClient } from '../services/apiClient.ts';
import type { GroupDetailResponse, GroupSummary } from '../types/coloc.ts';
import { useAuthenticatedUser } from './AuthContext.tsx';

interface Groups {
  groups: GroupSummary[];
  loadingGroups: boolean;
  activeGroupId: number | null;
  activeGroup: GroupSummary | null;
  /** Détail du groupe actif, ou null tant qu'il n'est pas chargé. */
  groupDetail: GroupDetailResponse | null;
  isOwner: boolean;
  loadError: string | null;
  selectGroup: (groupId: number) => void;
  /** Recharge la liste ; choisit `preferredId`, sinon garde le groupe actif s'il existe encore. */
  reloadGroups: (preferredId?: number) => Promise<void>;
  /** Recharge la liste et le détail du groupe actif après une modification. */
  refresh: () => Promise<void>;
}

const GroupContext = createContext<Groups | null>(null);

/** Groupes de l'utilisateur et détail du groupe actif. */
export function GroupProvider({ children }: { children: ReactNode }) {
  const user = useAuthenticatedUser();
  const [groups, setGroups] = useState<GroupSummary[] | null>(null);
  const [activeGroupId, setActiveGroupId] = useState<number | null>(null);
  const [detail, setDetail] = useState<GroupDetailResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  // Numéro de la dernière demande de détail : une réponse plus ancienne est ignorée.
  const latestRequest = useRef(0);

  const reloadGroups = useCallback(
    (preferredId?: number) =>
      apiClient
        .listGroups()
        .then(({ groups: loaded }) => {
          setGroups(loaded);
          setLoadError(null);
          setActiveGroupId((current) => {
            const wanted = [preferredId, current].find((id) => loaded.some((g) => g.id === id));
            return wanted ?? loaded[0]?.id ?? null;
          });
        })
        .catch((err: unknown) => {
          setGroups((current) => current ?? []);
          setLoadError(errorMessage(err));
        }),
    []
  );

  const loadDetail = useCallback((groupId: number) => {
    latestRequest.current += 1;
    const request = latestRequest.current;
    return apiClient
      .getGroupDetail(groupId)
      .then((loaded) => {
        if (request !== latestRequest.current) return;
        setDetail(loaded);
        setLoadError(null);
      })
      .catch((err: unknown) => {
        if (request === latestRequest.current) setLoadError(errorMessage(err));
      });
  }, []);

  const refresh = useCallback(async () => {
    await Promise.all([
      reloadGroups(),
      activeGroupId === null ? Promise.resolve() : loadDetail(activeGroupId),
    ]);
  }, [activeGroupId, loadDetail, reloadGroups]);

  useEffect(() => {
    void reloadGroups();
  }, [reloadGroups]);

  useEffect(() => {
    if (activeGroupId !== null) void loadDetail(activeGroupId);
  }, [activeGroupId, loadDetail]);

  const value = useMemo<Groups>(() => {
    const groupDetail = detail?.group.id === activeGroupId ? detail : null;
    return {
      groups: groups ?? [],
      loadingGroups: groups === null,
      activeGroupId,
      activeGroup: groups?.find((g) => g.id === activeGroupId) ?? null,
      groupDetail,
      isOwner:
        groupDetail?.members.some((m) => m.userId === user.id && m.role === 'OWNER') ?? false,
      loadError,
      selectGroup: setActiveGroupId,
      reloadGroups,
      refresh,
    };
  }, [groups, activeGroupId, detail, loadError, user.id, reloadGroups, refresh]);

  return <GroupContext.Provider value={value}>{children}</GroupContext.Provider>;
}

export function useGroups(): Groups {
  const value = useContext(GroupContext);
  if (!value) throw new Error('useGroups doit être utilisé dans <GroupProvider>.');
  return value;
}
