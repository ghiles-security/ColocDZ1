import { ArrowLeftRight, Moon, Sun } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import { useAuth } from '../../contexts/AuthContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import type { GroupDetailResponse } from '../../types/coloc.ts';
import { GROUP_CATEGORY_LABELS } from '../../utils/format.ts';
import { NAV_ITEMS, type WorkspaceTab } from './navigation.ts';

interface GroupHeaderProps {
  groupDetail: GroupDetailResponse;
  activeTab: WorkspaceTab;
  onSelectTab: (tab: WorkspaceTab) => void;
  onCreateSettlement: () => void;
}

/** Titre du groupe, réglages rapides et onglets sur mobile. */
export function GroupHeader({
  groupDetail,
  activeTab,
  onSelectTab,
  onCreateSettlement,
}: GroupHeaderProps) {
  const { locale, t, tr, isDark, toggleTheme, toggleLocale } = usePreferences();
  const { logout } = useAuth();
  const prefersReducedMotion = useReducedMotion();

  return (
    <>
      {/* Group Subheader + Quick Controls */}
      <motion.div
        key={`header-${groupDetail.group.id}`}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
      >
        <div>
          <h1 className="font-display text-2xl sm:text-[28px] font-extrabold tracking-tight text-slate-900 dark:text-white text-balance">
            {groupDetail.group.name}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {GROUP_CATEGORY_LABELS[groupDetail.group.category][locale]} ·{' '}
            {groupDetail.members.length} {locale === 'fr' ? 'membres' : 'أعضاء'}
            {groupDetail.group.description ? ` · ${groupDetail.group.description}` : ''}
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={
              isDark ? tr('Mode clair', 'الوضع الفاتح') : tr('Mode sombre', 'الوضع الداكن')
            }
            className="md:hidden p-2 bg-white dark:bg-[#0e1715] border border-slate-300 dark:border-white/15 rounded-xl text-slate-700 dark:text-slate-200"
          >
            {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
          </button>
          <button
            type="button"
            onClick={() => toggleLocale()}
            className="md:hidden px-3 py-2 text-xs font-medium bg-white dark:bg-[#0e1715] border border-slate-300 dark:border-white/15 rounded-xl text-slate-700 dark:text-slate-200"
          >
            {locale === 'fr' ? 'العربية' : 'FR'}
          </button>
          <button
            type="button"
            onClick={logout}
            className="md:hidden px-3 py-2 text-xs font-medium bg-white dark:bg-[#0e1715] border border-slate-300 dark:border-white/15 rounded-xl text-rose-700 dark:text-rose-400"
          >
            {t.logout}
          </button>
          <motion.button
            type="button"
            whileHover={prefersReducedMotion ? undefined : { y: -1 }}
            whileTap={prefersReducedMotion ? undefined : { scale: 0.975 }}
            onClick={() => onCreateSettlement()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 bg-white dark:bg-[#0e1715] border border-slate-300 dark:border-white/15 rounded-xl hover:bg-slate-50 dark:hover:bg-white/[0.06] hover:border-slate-400 dark:hover:border-white/25 shadow-2xs transition-colors whitespace-nowrap"
          >
            <ArrowLeftRight className="w-3.5 h-3.5 text-emerald-700 dark:text-emerald-400" />
            <span>{locale === 'fr' ? 'Enregistrer un règlement' : 'تسجيل تسوية'}</span>
          </motion.button>
        </div>
      </motion.div>

      {/* Mobile segmented tab strip */}
      <div className="lg:hidden flex items-center gap-1 p-1 bg-slate-200/80 dark:bg-white/[0.06] border border-slate-200/60 dark:border-white/10 rounded-xl overflow-x-auto">
        {NAV_ITEMS.map(({ key: tabKey }) => (
          <button
            key={tabKey}
            type="button"
            onClick={() => onSelectTab(tabKey)}
            className={`relative flex-1 px-2 py-2 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
              activeTab === tabKey
                ? 'text-slate-900 dark:text-white font-semibold'
                : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            {activeTab === tabKey && (
              <motion.span
                layoutId="mobile-tab-pill"
                transition={{
                  type: 'spring',
                  stiffness: 420,
                  damping: 32,
                }}
                className="absolute inset-0 bg-white dark:bg-[#162420] rounded-lg shadow-xs"
              />
            )}
            <span className="relative z-10">{t[tabKey]}</span>
          </button>
        ))}
      </div>
    </>
  );
}
