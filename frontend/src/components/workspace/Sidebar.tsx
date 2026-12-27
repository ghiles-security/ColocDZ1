import { BookOpen, ExternalLink, FolderPlus, X } from 'lucide-react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { API_DOCS_URL } from '../../services/apiClient.ts';
import { GROUP_CATEGORY_LABELS, getInitials } from '../../utils/format.ts';
import { NAV_ITEMS, type WorkspaceTab } from './navigation.ts';

interface SidebarProps {
  isOpen: boolean;
  activeTab: WorkspaceTab;
  onClose: () => void;
  onSelectTab: (tab: WorkspaceTab) => void;
  onCreateGroup: () => void;
}

/** Menu latéral : groupes, sections du groupe actif et profil. Tiroir sur mobile. */
export function Sidebar({ isOpen, activeTab, onClose, onSelectTab, onCreateGroup }: SidebarProps) {
  const { locale, t, tr } = usePreferences();
  const user = useAuthenticatedUser();
  const { groups, loadingGroups, activeGroup, activeGroupId, groupDetail, selectGroup } =
    useGroups();
  const prefersReducedMotion = useReducedMotion();

  return (
    <>
      {/* Mobile Sidebar Backdrop with AnimatePresence */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="fixed inset-0 z-40 bg-slate-950/60 backdrop-blur-xs lg:hidden"
            onClick={() => onClose()}
          />
        )}
      </AnimatePresence>
      {/* Sidebar — Deep Obsidian-Emerald Anchor */}
      <aside
        className={`fixed inset-y-0 z-50 w-72 bg-[#071512] dark:bg-[#050a09] text-slate-200 border-e border-white/10 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen
            ? 'translate-x-0'
            : locale === 'ar'
              ? 'translate-x-full lg:translate-x-0'
              : '-translate-x-full lg:translate-x-0'
        }`}
        style={{
          backgroundImage:
            'radial-gradient(circle at 20% 0%, rgba(16, 185, 129, 0.14), transparent 42%)',
        }}
      >
        <div className="px-5 py-4 border-b border-white/10 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <motion.span
              whileHover={prefersReducedMotion ? undefined : { rotate: -4, scale: 1.05 }}
              transition={{ duration: 0.16 }}
              className="w-8 h-8 rounded-lg bg-emerald-500/20 border border-emerald-400/35 text-emerald-300 font-display text-sm font-extrabold flex items-center justify-center shrink-0"
            >
              DZ
            </motion.span>
            <span className="font-display text-lg font-extrabold tracking-tight text-white">
              ColocDZ
            </span>
          </div>
          <button
            type="button"
            onClick={() => onClose()}
            className="lg:hidden p-1.5 text-slate-400 hover:text-white rounded-lg"
            aria-label={tr('Fermer le menu', 'إغلاق القائمة')}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-4 flex-1 overflow-y-auto space-y-6">
          {/* Group Navigation */}
          <div className="space-y-2.5">
            <div className="px-2 flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-wider text-slate-400">
                {t.myGroups}
              </span>
              <motion.button
                type="button"
                whileHover={prefersReducedMotion ? undefined : { scale: 1.04 }}
                whileTap={prefersReducedMotion ? undefined : { scale: 0.96 }}
                onClick={() => onCreateGroup()}
                className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-300 hover:text-emerald-200 transition-colors"
              >
                <FolderPlus className="w-3.5 h-3.5" />
                <span>{locale === 'fr' ? 'Créer' : 'إنشاء'}</span>
              </motion.button>
            </div>

            {loadingGroups ? (
              <div className="space-y-2 px-2">
                <div className="h-12 bg-white/10 rounded-xl animate-pulse" />
                <div className="h-12 bg-white/10 rounded-xl animate-pulse" />
              </div>
            ) : groups.length === 0 ? (
              <p className="px-2 text-xs text-slate-400">
                {tr('Aucun groupe pour le moment.', 'لا توجد مجموعات حالياً.')}
              </p>
            ) : (
              <div className="space-y-1.5">
                {groups.map((grp) => {
                  const selected = grp.id === activeGroupId;
                  return (
                    <motion.button
                      key={grp.id}
                      type="button"
                      whileHover={prefersReducedMotion ? undefined : { x: 2 }}
                      whileTap={prefersReducedMotion ? undefined : { scale: 0.985 }}
                      onClick={() => {
                        selectGroup(grp.id);
                        onClose();
                      }}
                      className={`relative w-full text-start px-3.5 py-2.5 rounded-xl text-sm transition-colors ${
                        selected
                          ? 'text-white font-semibold'
                          : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
                      }`}
                    >
                      {selected && (
                        <motion.span
                          layoutId="sidebar-active-group"
                          transition={{
                            type: 'spring',
                            stiffness: 380,
                            damping: 32,
                          }}
                          className="absolute inset-0 bg-emerald-500/15 border border-emerald-400/35 rounded-xl shadow-xs"
                        />
                      )}
                      <div className="relative z-10 truncate">{grp.name}</div>
                      <div
                        className={`relative z-10 text-[11px] font-normal truncate mt-0.5 ${
                          selected ? 'text-emerald-200/80' : 'text-slate-400'
                        }`}
                      >
                        {GROUP_CATEGORY_LABELS[grp.category][locale]} · {grp.memberCount}{' '}
                        {locale === 'fr' ? 'membres' : 'أعضاء'}
                      </div>
                    </motion.button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Workspace Sections */}
          {activeGroup && (
            <div className="space-y-1 border-t border-white/10 pt-5">
              <div className="px-2 pb-1.5 text-[11px] font-semibold tracking-wider text-slate-400">
                {locale === 'fr' ? 'Navigation' : 'القائمة'}
              </div>
              {NAV_ITEMS.map(({ key: tabKey, icon: Icon }) => {
                const isActive = activeTab === tabKey;
                return (
                  <motion.button
                    key={tabKey}
                    type="button"
                    whileHover={prefersReducedMotion ? undefined : { x: 2 }}
                    whileTap={prefersReducedMotion ? undefined : { scale: 0.985 }}
                    onClick={() => {
                      onSelectTab(tabKey);
                      onClose();
                    }}
                    className={`relative w-full flex items-center justify-between gap-2.5 px-3.5 py-2.5 rounded-xl text-sm transition-colors ${
                      isActive
                        ? 'text-white font-medium'
                        : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
                    }`}
                  >
                    {isActive && (
                      <motion.span
                        layoutId="sidebar-active-tab"
                        transition={{
                          type: 'spring',
                          stiffness: 400,
                          damping: 32,
                        }}
                        className="absolute inset-0 bg-gradient-to-r from-emerald-600 to-teal-700 rounded-xl shadow-sm"
                      />
                    )}
                    <span className="relative z-10 flex items-center gap-2.5 min-w-0">
                      <Icon className="w-4 h-4 shrink-0" />
                      <span className="truncate">{t[tabKey]}</span>
                    </span>
                    {tabKey === 'expenses' && groupDetail && (
                      <span className="relative z-10 font-mono-num text-[11px] opacity-85">
                        {groupDetail.expenses.length}
                      </span>
                    )}
                    {tabKey === 'settlements' && groupDetail && (
                      <span className="relative z-10 font-mono-num text-[11px] opacity-85">
                        {groupDetail.settlements.length}
                      </span>
                    )}
                  </motion.button>
                );
              })}
            </div>
          )}
        </div>

        <div className="p-4 border-t border-white/10 space-y-2.5">
          <div className="px-3 py-2.5 flex items-center gap-2.5 rounded-xl bg-white/[0.04] border border-white/10">
            <span className="w-8 h-8 rounded-lg bg-emerald-500/20 border border-emerald-400/30 text-emerald-200 font-display text-xs font-bold flex items-center justify-center shrink-0">
              {getInitials(user.fullName)}
            </span>
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user.fullName}</div>
              <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
            </div>
          </div>

          <a
            href={API_DOCS_URL}
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between px-3 py-2 text-xs font-medium text-slate-300 hover:text-white hover:bg-white/[0.08] rounded-xl transition-colors"
          >
            <span className="flex items-center gap-2">
              <BookOpen className="w-4 h-4" />
              <span>{t.apiDocs}</span>
            </span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </aside>
    </>
  );
}
