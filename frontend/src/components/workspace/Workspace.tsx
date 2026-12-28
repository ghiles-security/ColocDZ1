import { Plus, RefreshCw } from 'lucide-react';
import { AnimatePresence, motion, useReducedMotion, useScroll, useTransform } from 'motion/react';
import { useCallback, useState } from 'react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { useToasts } from '../../contexts/ToastContext.tsx';
import type { DebtTransfer, ExpenseItem } from '../../types/coloc.ts';
import { ExpenseModal } from '../ExpenseModal.tsx';
import { GroupModal } from '../GroupModal.tsx';
import { LuminousButton, WorkspaceSkeleton } from '../MotionPrimitives.tsx';
import { SettlementModal } from '../SettlementModal.tsx';
import { ExpensesTab } from './ExpensesTab.tsx';
import { GroupHeader } from './GroupHeader.tsx';
import { MembersTab } from './MembersTab.tsx';
import { OverviewTab } from './OverviewTab.tsx';
import { SettlementsTab } from './SettlementsTab.tsx';
import { Sidebar } from './Sidebar.tsx';
import { TopBar } from './TopBar.tsx';
import type { WorkspaceTab } from './navigation.ts';

type OpenModal =
  | { kind: 'group' }
  | { kind: 'expense'; expense?: ExpenseItem }
  | { kind: 'settlement'; transfer: DebtTransfer | null };

/** Espace connecté : assemble la navigation, l'onglet actif et les fenêtres modales. */
export function Workspace({ isServerWaking }: { isServerWaking: boolean }) {
  const { locale, t, tr } = usePreferences();
  const user = useAuthenticatedUser();
  const { groups, loadingGroups, activeGroupId, groupDetail, loadError, reloadGroups, refresh } =
    useGroups();
  const { pushToast } = useToasts();
  const prefersReducedMotion = useReducedMotion();
  const { scrollY } = useScroll();
  const workspaceAmbientY = useTransform(scrollY, [0, 500], [0, 44]);

  const [activeTab, setActiveTab] = useState<WorkspaceTab>('overview');
  const [menuOpen, setMenuOpen] = useState(false);
  const [modal, setModal] = useState<OpenModal | null>(null);
  const closeModal = useCallback(() => setModal(null), []);

  function openSettlement(transfer?: DebtTransfer) {
    // Sans virement choisi, on propose celui qui concerne l'utilisateur, s'il existe.
    const mine = groupDetail?.debtSummary.simplifiedTransfers.find(
      (item) =>
        item.proposableDzdCentimes > 0 && (item.fromUserId === user.id || item.toUserId === user.id)
    );
    setModal({ kind: 'settlement', transfer: transfer ?? mine ?? null });
  }

  return (
    <div
      dir={locale === 'ar' ? 'rtl' : 'ltr'}
      lang={locale}
      className="min-h-screen bg-[#f6f7f5] dark:bg-[#060b0a] text-slate-900 dark:text-slate-100 flex relative"
    >
      {/* Subtle scroll-parallax radial ambient background */}
      <motion.div
        aria-hidden="true"
        style={prefersReducedMotion ? undefined : { y: workspaceAmbientY }}
        className="pointer-events-none fixed inset-x-0 top-0 h-80 opacity-45 dark:opacity-30 z-0"
      >
        <div
          className="w-full h-full"
          style={{
            background:
              'radial-gradient(ellipse 65% 55% at 60% -15%, rgba(16, 185, 129, 0.14), transparent)',
          }}
        />
      </motion.div>
      <Sidebar
        isOpen={menuOpen}
        activeTab={activeTab}
        onClose={() => setMenuOpen(false)}
        onSelectTab={setActiveTab}
        onCreateGroup={() => setModal({ kind: 'group' })}
      />

      <div className="flex-1 min-w-0 flex flex-col relative z-10">
        <TopBar
          onOpenMenu={() => setMenuOpen(true)}
          onCreateExpense={() => setModal({ kind: 'expense' })}
          onCreateGroup={() => setModal({ kind: 'group' })}
        />
        {isServerWaking && (
          <div className="bg-amber-50 dark:bg-amber-950/60 border-b border-amber-200 dark:border-amber-800/60 px-6 py-2.5 text-sm text-amber-900 dark:text-amber-200 flex items-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin shrink-0" />
            <span>{t.loadingServer}</span>
          </div>
        )}
        <AnimatePresence>
          {loadError && (
            <motion.div
              initial={{ opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              role="alert"
              className="mx-4 sm:mx-6 mt-4 p-3.5 bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800/70 rounded-xl flex items-center justify-between gap-3 text-sm text-rose-800 dark:text-rose-200"
            >
              <span>{loadError}</span>
              <button
                type="button"
                onClick={() => void refresh()}
                className="p-1 text-rose-600 dark:text-rose-300 hover:text-rose-900 dark:hover:text-white"
                aria-label={tr('Réessayer', 'إعادة المحاولة')}
              >
                <RefreshCw className="w-4 h-4" />
              </button>
            </motion.div>
          )}
        </AnimatePresence>
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-6xl w-full mx-auto space-y-6">
          {/* Empty State if no groups */}
          {!loadingGroups && !loadError && groups.length === 0 && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-10 text-center space-y-4 shadow-xs"
            >
              <h2 className="font-display text-xl font-bold text-slate-900 dark:text-white">
                {tr('Aucun groupe de dépenses actif', 'لا توجد مجموعة مصاريف')}
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300 max-w-md mx-auto">
                {tr(
                  'Créez votre premier groupe pour suivre vos dépenses de colocation ou de voyage étudiant et obtenir un plan de remboursement simplifié.',
                  'أنشئ أول مجموعة لمتابعة مصاريف السكن أو الرحلات والحصول على خطة تسديد مبسطة.'
                )}
              </p>
              <LuminousButton
                type="button"
                onClick={() => setModal({ kind: 'group' })}
                className="px-5 py-2.5 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm transition-all"
              >
                <Plus className="w-4 h-4" />
                <span>{t.newGroup}</span>
              </LuminousButton>
            </motion.div>
          )}
          {!groupDetail && !loadError && (loadingGroups || activeGroupId !== null) && (
            <WorkspaceSkeleton locale={locale} />
          )}

          {groupDetail && (
            <>
              <GroupHeader
                groupDetail={groupDetail}
                activeTab={activeTab}
                onSelectTab={setActiveTab}
                onCreateSettlement={() => openSettlement()}
              />
              <AnimatePresence mode="wait">
                {activeTab === 'overview' && (
                  <OverviewTab
                    key={`overview-${groupDetail.group.id}`}
                    groupDetail={groupDetail}
                    onProposeTransfer={openSettlement}
                  />
                )}
                {activeTab === 'expenses' && (
                  <ExpensesTab
                    key={`expenses-${groupDetail.group.id}`}
                    groupDetail={groupDetail}
                    onCreateExpense={() => setModal({ kind: 'expense' })}
                    onEditExpense={(expense) => setModal({ kind: 'expense', expense })}
                  />
                )}
                {activeTab === 'settlements' && (
                  <SettlementsTab
                    key={`settlements-${groupDetail.group.id}`}
                    groupDetail={groupDetail}
                    onCreateSettlement={() => openSettlement()}
                  />
                )}
                {activeTab === 'members' && (
                  <MembersTab key={`members-${groupDetail.group.id}`} groupDetail={groupDetail} />
                )}
              </AnimatePresence>
            </>
          )}
        </main>
      </div>

      <AnimatePresence>
        {modal?.kind === 'group' && (
          <GroupModal
            key="modal-group"
            onClose={closeModal}
            onCreated={(groupId) => {
              closeModal();
              pushToast('success', tr('Groupe créé avec succès.', 'تم إنشاء المجموعة.'));
              void reloadGroups(groupId);
            }}
          />
        )}
        {modal?.kind === 'expense' && groupDetail && (
          <ExpenseModal
            key="modal-expense"
            groupId={groupDetail.group.id}
            members={groupDetail.members}
            expense={modal.expense}
            onClose={closeModal}
            onSaved={() => {
              closeModal();
              pushToast(
                'success',
                tr('Dépense enregistrée et dettes mises à jour.', 'تم تسجيل المصروف وتحديث الديون.')
              );
              void refresh();
            }}
          />
        )}
        {modal?.kind === 'settlement' && groupDetail && (
          <SettlementModal
            key="modal-settlement"
            groupId={groupDetail.group.id}
            members={groupDetail.members}
            initialTransfer={modal.transfer}
            onClose={closeModal}
            onCreated={() => {
              closeModal();
              setActiveTab('settlements');
              pushToast(
                'success',
                tr(
                  'Règlement proposé, en attente de confirmation.',
                  'تم اقتراح التسوية، في انتظار التأكيد.'
                )
              );
              void refresh();
            }}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
