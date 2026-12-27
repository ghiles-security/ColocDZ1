import { LogOut, Menu, Moon, Plus, Sun } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import { useAuth } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { LuminousButton } from '../MotionPrimitives.tsx';

interface TopBarProps {
  onOpenMenu: () => void;
  onCreateExpense: () => void;
  onCreateGroup: () => void;
}

/** Barre du haut : fil d'Ariane, thème, langue, déconnexion et action principale. */
export function TopBar({ onOpenMenu, onCreateExpense, onCreateGroup }: TopBarProps) {
  const { locale, t, tr, isDark, toggleTheme, toggleLocale } = usePreferences();
  const { logout } = useAuth();
  const { activeGroup, groupDetail } = useGroups();
  const prefersReducedMotion = useReducedMotion();

  return (
    <header className="sticky top-0 z-30 bg-white/85 dark:bg-[#08100e]/85 backdrop-blur-md border-b border-slate-200/80 dark:border-white/10 px-4 sm:px-6 py-3.5 flex items-center justify-between gap-8">
      {/* Zone 1: Breadcrumb */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={() => onOpenMenu()}
          className="lg:hidden p-1.5 text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white rounded-lg hover:bg-slate-100 dark:hover:bg-white/10 transition-colors"
          aria-label={tr('Ouvrir le menu', 'فتح القائمة')}
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="flex items-center gap-2 text-sm min-w-0">
          <span className="text-slate-400 dark:text-slate-500 hidden sm:inline whitespace-nowrap">
            ColocDZ
          </span>
          <span className="text-slate-300 dark:text-slate-600 hidden sm:inline">/</span>
          <span className="font-display font-bold text-slate-900 dark:text-white truncate">
            {activeGroup ? activeGroup.name : t.myGroups}
          </span>
        </div>
      </div>

      {/* Zone 2: Quiet utility controls */}
      <div className="hidden md:flex items-center gap-4 text-sm text-slate-600 dark:text-slate-300 shrink-0">
        <motion.button
          type="button"
          whileTap={prefersReducedMotion ? undefined : { scale: 0.94 }}
          onClick={toggleTheme}
          className="inline-flex items-center gap-1.5 hover:text-slate-900 dark:hover:text-white transition-colors whitespace-nowrap shrink-0 font-medium"
        >
          {isDark ? (
            <Sun className="w-4 h-4 text-amber-400" />
          ) : (
            <Moon className="w-4 h-4 text-slate-600" />
          )}
          <span>{isDark ? tr('Clair', 'فاتح') : tr('Sombre', 'داكن')}</span>
        </motion.button>
        <span className="text-slate-300 dark:text-white/15" aria-hidden="true">
          |
        </span>
        <motion.button
          type="button"
          whileTap={prefersReducedMotion ? undefined : { scale: 0.94 }}
          onClick={() => toggleLocale()}
          className="hover:text-slate-900 dark:hover:text-white transition-colors whitespace-nowrap shrink-0 font-medium"
        >
          {locale === 'fr' ? 'العربية (RTL)' : 'Français (LTR)'}
        </motion.button>
        <span className="text-slate-300 dark:text-white/15" aria-hidden="true">
          |
        </span>
        <motion.button
          type="button"
          whileTap={prefersReducedMotion ? undefined : { scale: 0.94 }}
          onClick={logout}
          className="inline-flex items-center gap-1.5 text-slate-500 dark:text-slate-400 hover:text-rose-700 dark:hover:text-rose-400 transition-colors whitespace-nowrap shrink-0"
        >
          <LogOut className="w-4 h-4" />
          <span>{t.logout}</span>
        </motion.button>
      </div>

      {/* Zone 3: 1 Primary Action */}
      <div className="shrink-0 flex items-center gap-2">
        {groupDetail ? (
          <LuminousButton
            type="button"
            onClick={() => onCreateExpense()}
            className="px-4 py-2 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm hover:shadow-md transition-all whitespace-nowrap shrink-0"
          >
            <Plus className="w-4 h-4" />
            <span>{t.newExpense}</span>
          </LuminousButton>
        ) : (
          <LuminousButton
            type="button"
            onClick={() => onCreateGroup()}
            className="px-4 py-2 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm hover:shadow-md transition-all whitespace-nowrap shrink-0"
          >
            <Plus className="w-4 h-4" />
            <span>{t.newGroup}</span>
          </LuminousButton>
        )}
      </div>
    </header>
  );
}
