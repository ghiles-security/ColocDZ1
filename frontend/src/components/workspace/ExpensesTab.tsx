import { ChevronDown, Pencil, Plus, Search, Trash2 } from 'lucide-react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { useMemo, useState } from 'react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { useAction } from '../../hooks/useAction.ts';
import { apiClient } from '../../services/apiClient.ts';
import type { ExpenseCategory, ExpenseItem, GroupDetailResponse } from '../../types/coloc.ts';
import { EXPENSE_CATEGORY_LABELS, RATE_SOURCE_LABELS, formatMoney } from '../../utils/format.ts';
import { LuminousButton } from '../MotionPrimitives.tsx';

interface ExpensesTabProps {
  groupDetail: GroupDetailResponse;
  onCreateExpense: () => void;
  onEditExpense: (expense: ExpenseItem) => void;
}

/** Liste des dépenses, avec recherche, filtre par catégorie et détail des parts. */
export function ExpensesTab({ groupDetail, onCreateExpense, onEditExpense }: ExpensesTabProps) {
  const { locale, t, tr } = usePreferences();
  const user = useAuthenticatedUser();
  const { isOwner, refresh } = useGroups();
  const runAction = useAction();
  const prefersReducedMotion = useReducedMotion();
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<'ALL' | ExpenseCategory>('ALL');
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const filteredExpenses = useMemo(() => {
    const query = search.trim().toLowerCase();
    return groupDetail.expenses.filter(
      (exp) =>
        (categoryFilter === 'ALL' || exp.category === categoryFilter) &&
        (exp.description.toLowerCase().includes(query) ||
          exp.paidByFullName.toLowerCase().includes(query))
    );
  }, [groupDetail.expenses, search, categoryFilter]);
  const filteredTotal = filteredExpenses.reduce((sum, exp) => sum + exp.amountDzdCentimes, 0);

  async function handleDelete(expense: ExpenseItem) {
    const question = tr(
      `Supprimer « ${expense.description} » ? Les soldes seront recalculés.`,
      `حذف « ${expense.description} »؟ سيُعاد حساب الأرصدة.`
    );
    if (!window.confirm(question)) return;
    setDeletingId(expense.id);
    await runAction(
      async () => {
        await apiClient.deleteExpense(expense.groupId, expense.id);
        await refresh();
      },
      tr('Dépense supprimée et soldes mis à jour.', 'تم حذف المصروف وتحديث الأرصدة.')
    );
    setDeletingId(null);
  }

  return (
    <motion.div
      key={`tab-expenses-${groupDetail.group.id}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl overflow-hidden shadow-xs"
    >
      <div className="p-5 sm:p-6 border-b border-slate-200 dark:border-white/10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="w-4 h-4 text-slate-400 absolute start-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={
              locale === 'fr' ? 'Rechercher une dépense ou un payeur…' : 'البحث عن مصروف أو دافع…'
            }
            className="w-full ps-10 pe-3.5 py-2 text-sm bg-white dark:bg-[#080f0d] text-slate-900 dark:text-white border border-slate-300 dark:border-white/15 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-600/25 focus:border-emerald-600 dark:focus:border-emerald-400 transition-all"
          />
        </div>

        <div className="flex items-center gap-1 p-1 bg-slate-100 dark:bg-white/[0.06] border border-slate-200/60 dark:border-white/10 rounded-xl overflow-x-auto">
          <button
            type="button"
            onClick={() => setCategoryFilter('ALL')}
            className={`relative px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
              categoryFilter === 'ALL'
                ? 'text-slate-900 dark:text-white font-semibold'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            {categoryFilter === 'ALL' && (
              <motion.span
                layoutId="expense-cat-pill"
                transition={{
                  type: 'spring',
                  stiffness: 420,
                  damping: 32,
                }}
                className="absolute inset-0 bg-white dark:bg-[#162420] rounded-lg shadow-xs"
              />
            )}
            <span className="relative z-10">{locale === 'fr' ? 'Toutes' : 'الكل'}</span>
          </button>
          {(Object.keys(EXPENSE_CATEGORY_LABELS) as ExpenseCategory[]).map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategoryFilter(cat)}
              className={`relative px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                categoryFilter === cat
                  ? 'text-slate-900 dark:text-white font-semibold'
                  : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              {categoryFilter === cat && (
                <motion.span
                  layoutId="expense-cat-pill"
                  transition={{
                    type: 'spring',
                    stiffness: 420,
                    damping: 32,
                  }}
                  className="absolute inset-0 bg-white dark:bg-[#162420] rounded-lg shadow-xs"
                />
              )}
              <span className="relative z-10">{EXPENSE_CATEGORY_LABELS[cat][locale]}</span>
            </button>
          ))}
        </div>
      </div>

      {filteredExpenses.length === 0 ? (
        <div className="p-12 text-center space-y-3">
          <p className="text-sm text-slate-600 dark:text-slate-300">
            {locale === 'fr'
              ? 'Aucune dépense ne correspond à vos critères.'
              : 'لا توجد مصاريف مطابقة.'}
          </p>
          <LuminousButton
            type="button"
            onClick={() => onCreateExpense()}
            className="px-4 py-2 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm transition-all"
          >
            <Plus className="w-4 h-4" />
            <span>{t.newExpense}</span>
          </LuminousButton>
        </div>
      ) : (
        <div className="divide-y divide-slate-200 dark:divide-white/10">
          <div className="px-5 sm:px-6 py-2.5 flex items-center justify-between gap-3 text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-white/[0.03]">
            <span>
              {tr('Dépenses affichées :', 'المصاريف المعروضة:')} {filteredExpenses.length}
            </span>
            <span>
              {tr('Total :', 'المجموع:')}{' '}
              <strong className="font-mono-num text-slate-900 dark:text-white">
                {formatMoney(filteredTotal, 'DZD')}
              </strong>
            </span>
          </div>
          {filteredExpenses.map((exp, idx) => {
            const isExpanded = expandedId === exp.id;
            const canManage =
              isOwner || exp.paidByUserId === user.id || exp.createdByUserId === user.id;

            return (
              <motion.div
                key={exp.id}
                initial={prefersReducedMotion ? false : { opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.2,
                  delay: Math.min(idx * 0.03, 0.25),
                }}
                className="p-5 sm:px-6 space-y-3 hover:bg-slate-50/70 dark:hover:bg-white/[0.025] transition-colors"
              >
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <button
                      type="button"
                      onClick={() => setExpandedId(isExpanded ? null : exp.id)}
                      className="text-start font-semibold text-slate-900 dark:text-white hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors"
                    >
                      {exp.description}
                    </button>
                    <div className="text-xs text-slate-500 dark:text-slate-400 flex flex-wrap items-center gap-1.5">
                      <span>{EXPENSE_CATEGORY_LABELS[exp.category][locale]}</span>
                      <span aria-hidden="true">·</span>
                      <span className="font-mono-num">{exp.expenseDate}</span>
                      <span aria-hidden="true">·</span>
                      <span>
                        {tr('Payé par', 'دفعها')}{' '}
                        <strong className="font-medium text-slate-700 dark:text-slate-200">
                          {exp.paidByFullName}
                        </strong>
                      </span>
                      <span aria-hidden="true">·</span>
                      <span>
                        {exp.splitMode === 'EQUAL'
                          ? tr('Parts égales', 'حصص متساوية')
                          : exp.splitMode === 'EXACT'
                            ? tr('Montants exacts', 'مبالغ محددة')
                            : tr('Pourcentages', 'نسب مئوية')}
                      </span>
                      {exp.originalCurrency !== 'DZD' && (
                        <>
                          <span aria-hidden="true">·</span>
                          <span className="font-mono-num text-emerald-700 dark:text-emerald-400">
                            {formatMoney(exp.originalAmountCentimes, exp.originalCurrency)} @{' '}
                            {(exp.exchangeRateMicros / 1_000_000).toFixed(2)} (
                            {RATE_SOURCE_LABELS[exp.rateSource][locale]})
                          </span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-4 shrink-0">
                    <div className="text-end">
                      <div className="font-mono-num text-base font-bold text-slate-900 dark:text-white">
                        {formatMoney(exp.amountDzdCentimes, 'DZD')}
                      </div>
                      <button
                        type="button"
                        onClick={() => setExpandedId(isExpanded ? null : exp.id)}
                        className="inline-flex items-center gap-1 text-xs text-emerald-700 dark:text-emerald-400 hover:underline"
                      >
                        <span>
                          {isExpanded
                            ? tr('Masquer les parts', 'إخفاء الحصص')
                            : tr(`Voir ${exp.shares.length} parts`, `عرض ${exp.shares.length} حصص`)}
                        </span>
                        <ChevronDown
                          className={`w-3.5 h-3.5 transition-transform ${
                            isExpanded ? 'rotate-180' : ''
                          }`}
                        />
                      </button>
                    </div>

                    {canManage && (
                      <div className="flex items-center gap-1">
                        <motion.button
                          type="button"
                          whileHover={prefersReducedMotion ? undefined : { scale: 1.08 }}
                          whileTap={prefersReducedMotion ? undefined : { scale: 0.92 }}
                          disabled={deletingId === exp.id}
                          onClick={() => onEditExpense(exp)}
                          aria-label={tr(`Modifier ${exp.description}`, `تعديل ${exp.description}`)}
                          className="p-2 text-slate-400 hover:text-emerald-700 dark:hover:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-500/10 rounded-lg transition-colors"
                        >
                          <Pencil className="w-4 h-4" />
                        </motion.button>
                        <motion.button
                          type="button"
                          whileHover={prefersReducedMotion ? undefined : { scale: 1.08 }}
                          whileTap={prefersReducedMotion ? undefined : { scale: 0.92 }}
                          disabled={deletingId === exp.id}
                          onClick={() => void handleDelete(exp)}
                          aria-label={tr(`Supprimer ${exp.description}`, `حذف ${exp.description}`)}
                          className="p-2 text-slate-400 hover:text-rose-700 dark:hover:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-500/10 rounded-lg transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </motion.button>
                      </div>
                    )}
                  </div>
                </div>

                <AnimatePresence>
                  {isExpanded && (
                    <motion.div
                      initial={{ opacity: 0, y: -4 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -4 }}
                      transition={{ duration: 0.16 }}
                      className="bg-slate-50 dark:bg-[#09110f] border border-slate-200 dark:border-white/10 rounded-xl p-3.5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-xs"
                    >
                      {exp.shares.map((s) => (
                        <div
                          key={s.id}
                          className="flex items-center justify-between px-3 py-2 bg-white dark:bg-[#0e1715] border border-slate-200 dark:border-white/10 rounded-lg"
                        >
                          <span className="text-slate-700 dark:text-slate-200 truncate">
                            {s.userFullName}
                          </span>
                          <span className="font-mono-num font-semibold text-slate-900 dark:text-white">
                            {formatMoney(s.shareDzdCentimes, 'DZD')}
                            {s.percentageBps !== null
                              ? ` (${(s.percentageBps / 100).toFixed(2)}%)`
                              : ''}
                          </span>
                        </div>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            );
          })}
        </div>
      )}
    </motion.div>
  );
}
