import { ArrowRight, Check, CheckCircle2, Clock, Plus, XCircle } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import { useState } from 'react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { useAction } from '../../hooks/useAction.ts';
import { apiClient } from '../../services/apiClient.ts';
import type { GroupDetailResponse, SettlementItem } from '../../types/coloc.ts';
import { PAYMENT_METHOD_LABELS, formatMoney } from '../../utils/format.ts';
import {
  SETTLEMENT_FILTERS,
  filterSettlements,
  type SettlementFilter,
} from '../../utils/settlements.ts';
import { LuminousButton } from '../MotionPrimitives.tsx';

interface SettlementsTabProps {
  groupDetail: GroupDetailResponse;
  onCreateSettlement: () => void;
}

/** Historique des règlements. Le serveur revérifie chaque droit et chaque montant. */
export function SettlementsTab({ groupDetail, onCreateSettlement }: SettlementsTabProps) {
  const { locale, tr } = usePreferences();
  const user = useAuthenticatedUser();
  const { isOwner, refresh } = useGroups();
  const runAction = useAction();
  const prefersReducedMotion = useReducedMotion();
  const [pendingId, setPendingId] = useState<number | null>(null);
  const [filter, setFilter] = useState<SettlementFilter>('ALL');
  const visibleSettlements = filterSettlements(groupDetail.settlements, filter);

  async function handleTransition(settlement: SettlementItem, status: 'CONFIRME' | 'ANNULE') {
    setPendingId(settlement.id);
    await runAction(
      async () => {
        await apiClient.transitionSettlement(settlement.groupId, settlement.id, status);
        await refresh();
      },
      status === 'CONFIRME'
        ? tr(
            'Règlement confirmé. Les dettes ont été recalculées.',
            'تم تأكيد التسوية وإعادة حساب الديون.'
          )
        : tr('Règlement annulé.', 'تم إلغاء التسوية.')
    );
    setPendingId(null);
  }

  return (
    <motion.div
      key={`tab-settlements-${groupDetail.group.id}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      className="space-y-4"
    >
      <div className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 shadow-xs">
        <div>
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">
            {locale === 'fr' ? 'Cycle de vie des règlements' : 'دورة حياة التسويات'}
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            {tr(
              'Un règlement proposé doit être confirmé par le bénéficiaire. Seuls les règlements confirmés modifient les soldes.',
              'يجب أن يؤكد المستفيد التسوية المقترحة. التسويات المؤكدة وحدها تغيّر الأرصدة.'
            )}
          </p>
        </div>
        <LuminousButton
          type="button"
          onClick={() => onCreateSettlement()}
          className="px-4 py-2 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm transition-all whitespace-nowrap shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>{locale === 'fr' ? 'Proposer un règlement' : 'اقتراح تسوية'}</span>
        </LuminousButton>
      </div>

      {groupDetail.settlements.length > 0 && (
        <div
          role="group"
          aria-label={tr('Filtrer par état', 'تصفية حسب الحالة')}
          className="w-fit max-w-full flex items-center gap-1 p-1 bg-slate-100 dark:bg-white/[0.06] border border-slate-200/60 dark:border-white/10 rounded-xl overflow-x-auto"
        >
          {SETTLEMENT_FILTERS.map(({ value, fr, ar }) => (
            <button
              key={value}
              type="button"
              aria-pressed={filter === value}
              onClick={() => setFilter(value)}
              className={`px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                filter === value
                  ? 'bg-white dark:bg-[#162420] text-slate-900 dark:text-white font-semibold shadow-xs'
                  : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              {tr(fr, ar)} ({filterSettlements(groupDetail.settlements, value).length})
            </button>
          ))}
        </div>
      )}

      <div className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl overflow-hidden shadow-xs">
        {groupDetail.settlements.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500 dark:text-slate-400">
            {tr(
              'Aucun règlement enregistré dans ce groupe pour l’instant.',
              'لا توجد تسويات في هذه المجموعة حالياً.'
            )}
          </div>
        ) : visibleSettlements.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500 dark:text-slate-400">
            {tr('Aucun règlement dans cet état.', 'لا توجد تسويات بهذه الحالة.')}
          </div>
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-white/10">
            {visibleSettlements.map((st, idx) => {
              const isPending = st.status === 'PROPOSE';
              const canConfirm =
                isPending && user.id !== st.fromUserId && (user.id === st.toUserId || isOwner);
              const canCancel =
                isPending &&
                (user.id === st.fromUserId ||
                  user.id === st.toUserId ||
                  user.id === st.proposedByUserId ||
                  isOwner);

              return (
                <motion.div
                  key={st.id}
                  initial={prefersReducedMotion ? false : { opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: 0.2,
                    delay: Math.min(idx * 0.03, 0.25),
                  }}
                  className="p-5 sm:px-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 hover:bg-slate-50/70 dark:hover:bg-white/[0.025] transition-colors"
                >
                  <div className="space-y-1">
                    <div className="text-sm font-semibold text-slate-900 dark:text-white flex flex-wrap items-center gap-1.5">
                      <span>{st.fromUserFullName}</span>
                      <ArrowRight className="rtl:rotate-180 w-3.5 h-3.5 shrink-0" />
                      <span>{st.toUserFullName}</span>
                    </div>
                    <div className="text-xs text-slate-500 dark:text-slate-400 flex flex-wrap items-center gap-1.5">
                      <span
                        className={`inline-flex items-center gap-1 font-semibold ${
                          st.status === 'CONFIRME'
                            ? 'text-emerald-700 dark:text-emerald-400'
                            : st.status === 'PROPOSE'
                              ? 'text-amber-700 dark:text-amber-400'
                              : 'text-slate-500 dark:text-slate-400'
                        }`}
                      >
                        {st.status === 'CONFIRME' ? (
                          <CheckCircle2 className="w-3.5 h-3.5" />
                        ) : st.status === 'PROPOSE' ? (
                          <Clock className="w-3.5 h-3.5" />
                        ) : (
                          <XCircle className="w-3.5 h-3.5" />
                        )}
                        <span>
                          {st.status === 'CONFIRME'
                            ? tr('CONFIRMÉ (validé)', 'مؤكد')
                            : st.status === 'PROPOSE'
                              ? tr('PROPOSÉ (en attente)', 'مقترح (قيد الانتظار)')
                              : tr('ANNULÉ', 'ملغى')}
                        </span>
                      </span>
                      <span aria-hidden="true">·</span>
                      <span>{PAYMENT_METHOD_LABELS[st.method][locale]}</span>
                      <span aria-hidden="true">·</span>
                      <span className="font-mono-num">{st.createdAt.slice(0, 10)}</span>
                      {st.note && (
                        <>
                          <span aria-hidden="true">·</span>
                          <span>{st.note}</span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0 flex-wrap">
                    <span className="font-mono-num text-base font-bold text-slate-900 dark:text-white">
                      {formatMoney(st.amountDzdCentimes, 'DZD')}
                    </span>

                    {canConfirm && (
                      <motion.button
                        type="button"
                        whileHover={prefersReducedMotion ? undefined : { scale: 1.03 }}
                        whileTap={prefersReducedMotion ? undefined : { scale: 0.96 }}
                        disabled={pendingId === st.id}
                        onClick={() => void handleTransition(st, 'CONFIRME')}
                        className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold text-white bg-emerald-700 hover:bg-emerald-600 rounded-lg shadow-2xs transition-colors whitespace-nowrap"
                      >
                        <Check className="w-3.5 h-3.5" />
                        <span>{tr('Confirmer réception', 'تأكيد الاستلام')}</span>
                      </motion.button>
                    )}

                    {canCancel && (
                      <motion.button
                        type="button"
                        whileTap={prefersReducedMotion ? undefined : { scale: 0.96 }}
                        disabled={pendingId === st.id}
                        onClick={() => void handleTransition(st, 'ANNULE')}
                        className="px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 bg-white dark:bg-white/[0.06] border border-slate-300 dark:border-white/15 rounded-lg hover:bg-slate-50 dark:hover:bg-white/10 transition-colors whitespace-nowrap"
                      >
                        {tr('Annuler', 'إلغاء')}
                      </motion.button>
                    )}
                  </div>
                </motion.div>
              );
            })}
          </div>
        )}
      </div>
    </motion.div>
  );
}
