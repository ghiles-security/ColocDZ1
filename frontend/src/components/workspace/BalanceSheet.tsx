import { motion, useReducedMotion } from 'motion/react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import type { MemberBalance } from '../../types/coloc.ts';
import { formatMoney, getInitials } from '../../utils/format.ts';
import { ScrollReveal } from '../MotionPrimitives.tsx';

/** Tableau d'équilibre : payé, part due, règlements et solde net de chaque membre. */
export function BalanceSheet({ balances }: { balances: MemberBalance[] }) {
  const { locale, t } = usePreferences();
  const user = useAuthenticatedUser();
  const prefersReducedMotion = useReducedMotion();
  const maxAbsBalance = Math.max(1, ...balances.map((b) => Math.abs(b.netBalanceCentimes)));

  return (
    <ScrollReveal delay={0.05}>
      <div className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl overflow-hidden shadow-xs">
        <div className="px-5 sm:px-6 py-4 border-b border-slate-200 dark:border-white/10 flex items-center justify-between gap-4">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">
            {t.memberBalances}
          </h3>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            {locale === 'fr' ? 'Calcul exact en centimes DZD' : 'حساب دقيق بالسنتيم'}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50/80 dark:bg-white/[0.03] border-b border-slate-200 dark:border-white/10 text-xs text-slate-500 dark:text-slate-400">
              <tr>
                <th className="text-start font-medium px-5 sm:px-6 py-3">
                  {locale === 'fr' ? 'Membre' : 'العضو'}
                </th>
                <th className="text-end font-medium px-4 py-3">{t.paid}</th>
                <th className="text-end font-medium px-4 py-3">{t.share}</th>
                <th className="text-end font-medium px-4 py-3">{t.settledNet}</th>
                <th className="text-center font-medium px-4 py-3 hidden md:table-cell">
                  {locale === 'fr' ? 'Position' : 'التوازن'}
                </th>
                <th className="text-end font-medium px-5 sm:px-6 py-3">{t.balance}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-white/10">
              {balances.map((b, idx) => {
                const netSettlement = b.settlementsPaidCentimes - b.settlementsReceivedCentimes;
                const barPct = Math.min(
                  100,
                  Math.round((Math.abs(b.netBalanceCentimes) / maxAbsBalance) * 100)
                );

                return (
                  <tr
                    key={b.userId}
                    className="hover:bg-slate-50/80 dark:hover:bg-white/[0.03] transition-colors"
                  >
                    <td className="px-5 sm:px-6 py-3.5">
                      <div className="flex items-center gap-3">
                        <span className="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200/70 dark:border-emerald-500/25 text-emerald-800 dark:text-emerald-300 font-display text-xs font-bold flex items-center justify-center shrink-0">
                          {getInitials(b.fullName)}
                        </span>
                        <div>
                          <div className="font-medium text-slate-900 dark:text-white">
                            {b.fullName}
                            {b.userId === user.id && (
                              <span className="text-xs font-normal text-slate-500 dark:text-slate-400 ms-1.5">
                                ({locale === 'fr' ? 'Vous' : 'أنت'})
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-slate-500 dark:text-slate-400">
                            {b.email}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-end font-mono-num text-slate-700 dark:text-slate-200">
                      {formatMoney(b.totalPaidCentimes, 'DZD')}
                    </td>
                    <td className="px-4 py-3.5 text-end font-mono-num text-slate-700 dark:text-slate-200">
                      {formatMoney(b.totalShareCentimes, 'DZD')}
                    </td>
                    <td className="px-4 py-3.5 text-end font-mono-num text-slate-600 dark:text-slate-300">
                      {formatMoney(netSettlement, 'DZD', true)}
                    </td>
                    <td className="px-4 py-3.5 hidden md:table-cell">
                      <div className="w-32 mx-auto grid grid-cols-2 items-center h-2 bg-slate-100 dark:bg-white/[0.08] rounded-full overflow-hidden">
                        <div className="flex justify-end h-full border-e border-slate-300 dark:border-white/20">
                          {b.netBalanceCentimes < 0 && (
                            <motion.div
                              initial={prefersReducedMotion ? false : { scaleX: 0 }}
                              whileInView={{ scaleX: 1 }}
                              viewport={{
                                once: true,
                                amount: 0.2,
                              }}
                              transition={{
                                duration: 0.45,
                                delay: idx * 0.04,
                                ease: [0.16, 1, 0.3, 1],
                              }}
                              className="h-full bg-rose-500 rounded-s-full origin-right"
                              style={{ width: `${barPct}%` }}
                            />
                          )}
                        </div>
                        <div className="flex justify-start h-full">
                          {b.netBalanceCentimes > 0 && (
                            <motion.div
                              initial={prefersReducedMotion ? false : { scaleX: 0 }}
                              whileInView={{ scaleX: 1 }}
                              viewport={{
                                once: true,
                                amount: 0.2,
                              }}
                              transition={{
                                duration: 0.45,
                                delay: idx * 0.04,
                                ease: [0.16, 1, 0.3, 1],
                              }}
                              className="h-full bg-emerald-500 rounded-e-full origin-left"
                              style={{ width: `${barPct}%` }}
                            />
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-5 sm:px-6 py-3.5 text-end">
                      <span
                        className={`font-mono-num font-semibold ${
                          b.netBalanceCentimes > 0
                            ? 'text-emerald-700 dark:text-emerald-400'
                            : b.netBalanceCentimes < 0
                              ? 'text-rose-700 dark:text-rose-400'
                              : 'text-slate-600 dark:text-slate-300'
                        }`}
                      >
                        {formatMoney(b.netBalanceCentimes, 'DZD', true)}
                      </span>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400">
                        {b.netBalanceCentimes > 0
                          ? locale === 'fr'
                            ? 'Créditeur'
                            : 'دائن'
                          : b.netBalanceCentimes < 0
                            ? locale === 'fr'
                              ? 'Débiteur'
                              : 'مدين'
                            : locale === 'fr'
                              ? 'Équilibré'
                              : 'متوازن'}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </ScrollReveal>
  );
}
