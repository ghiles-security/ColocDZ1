import { ArrowDownRight, ArrowUpRight, CheckCircle2 } from 'lucide-react';
import { motion } from 'motion/react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import type { DebtTransfer, GroupDetailResponse } from '../../types/coloc.ts';
import { CategoryBreakdown } from '../CategoryBreakdown.tsx';
import { DebtGraphView } from '../DebtGraphView.tsx';
import { AnimatedCounter, TiltSpotlightCard } from '../MotionPrimitives.tsx';
import { BalanceSheet } from './BalanceSheet.tsx';

interface OverviewTabProps {
  groupDetail: GroupDetailResponse;
  onProposeTransfer: (transfer: DebtTransfer) => void;
}

/** Vue d'ensemble : indicateurs, graphe des dettes, catégories et soldes. */
export function OverviewTab({ groupDetail, onProposeTransfer }: OverviewTabProps) {
  const { locale, t, isDark } = usePreferences();
  const user = useAuthenticatedUser();
  const { debtSummary } = groupDetail;

  const myBalance = debtSummary.balances.find((b) => b.userId === user.id)?.netBalanceCentimes ?? 0;
  const totalGroupSpent = groupDetail.expenses.reduce((sum, e) => sum + e.amountDzdCentimes, 0);
  const savedCount = debtSummary.transactionsSaved;
  const reductionPct =
    debtSummary.transactionsBeforeCount > 0
      ? Math.round((savedCount / debtSummary.transactionsBeforeCount) * 100)
      : 0;

  return (
    <motion.div
      key={`tab-overview-${groupDetail.group.id}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      className="space-y-6"
    >
      {/* 4-column 3D Tilt Spotlight KPI strip with Animated Counters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="group">
          <TiltSpotlightCard
            isDark={isDark}
            className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 shadow-xs hover:shadow-md dark:hover:border-emerald-500/30 transition-shadow"
          >
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {t.totalSpent}
              </span>
              <div className="font-mono-num text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
                <AnimatedCounter value={totalGroupSpent} kind="money" />
              </div>
              <span className="text-xs text-slate-500 dark:text-slate-400 block">
                {groupDetail.expenses.length} {locale === 'fr' ? 'dépenses' : 'مصاريف'}
              </span>
            </div>
          </TiltSpotlightCard>
        </div>

        <div className="group">
          <TiltSpotlightCard
            isDark={isDark}
            className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 shadow-xs hover:shadow-md dark:hover:border-emerald-500/30 transition-shadow"
          >
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {t.myBalance}
              </span>
              <div
                className={`font-mono-num text-2xl font-bold tracking-tight ${
                  myBalance > 0
                    ? 'text-emerald-700 dark:text-emerald-400'
                    : myBalance < 0
                      ? 'text-rose-700 dark:text-rose-400'
                      : 'text-slate-900 dark:text-white'
                }`}
              >
                <AnimatedCounter value={myBalance} kind="money" showPlus />
              </div>
              <span className="inline-flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
                {myBalance > 0 ? (
                  <>
                    <ArrowUpRight className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                    <span>{locale === 'fr' ? 'À recevoir' : 'مستحق لك'}</span>
                  </>
                ) : myBalance < 0 ? (
                  <>
                    <ArrowDownRight className="w-3.5 h-3.5 text-rose-600 dark:text-rose-400" />
                    <span>{locale === 'fr' ? 'À rembourser' : 'مستحق عليك'}</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                    <span>{locale === 'fr' ? 'Compte équilibré' : 'متوازن'}</span>
                  </>
                )}
              </span>
            </div>
          </TiltSpotlightCard>
        </div>

        <div className="group">
          <TiltSpotlightCard
            isDark={isDark}
            className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 shadow-xs hover:shadow-md dark:hover:border-emerald-500/30 transition-shadow"
          >
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {t.transfersAfter}
              </span>
              <div className="font-mono-num text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
                <AnimatedCounter value={debtSummary.transactionsAfterCount} kind="integer" />
              </div>
              <span className="text-xs text-slate-500 dark:text-slate-400 font-mono-num block">
                {locale === 'fr' ? 'Au lieu de' : 'بدلاً من'} {debtSummary.transactionsBeforeCount}
              </span>
            </div>
          </TiltSpotlightCard>
        </div>

        <div className="group">
          <TiltSpotlightCard
            isDark={isDark}
            className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 shadow-xs hover:shadow-md dark:hover:border-emerald-500/30 transition-shadow"
          >
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {t.transfersSaved}
              </span>
              <div className="font-mono-num text-2xl font-bold text-emerald-700 dark:text-emerald-400 tracking-tight">
                <AnimatedCounter
                  value={savedCount}
                  kind="integer"
                  prefix={savedCount > 0 ? '-' : ''}
                />
              </div>
              <span className="text-xs text-slate-500 dark:text-slate-400 font-mono-num block">
                {reductionPct > 0
                  ? `-${reductionPct}% ${locale === 'fr' ? 'de flux' : 'تحويلات'}`
                  : locale === 'fr'
                    ? 'Graphe optimisé'
                    : 'تبسيط الرسم البياني'}
              </span>
            </div>
          </TiltSpotlightCard>
        </div>
      </div>

      {/* Debt Simplification Engine View */}
      <DebtGraphView
        summary={debtSummary}
        currentUserId={user.id}
        locale={locale}
        isDark={isDark}
        onProposeTransfer={(transfer) => onProposeTransfer(transfer)}
      />

      {/* Category Spending Distribution */}
      <CategoryBreakdown expenses={groupDetail.expenses} locale={locale} />

      <BalanceSheet balances={debtSummary.balances} />
    </motion.div>
  );
}
