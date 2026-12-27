import { Download, Trash2, UserPlus } from 'lucide-react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { useEffect, useState, type FormEvent } from 'react';
import { useAuthenticatedUser } from '../../contexts/AuthContext.tsx';
import { useGroups } from '../../contexts/GroupContext.tsx';
import { usePreferences } from '../../contexts/PreferencesContext.tsx';
import { useToasts } from '../../contexts/ToastContext.tsx';
import { useAction } from '../../hooks/useAction.ts';
import { apiClient } from '../../services/apiClient.ts';
import type { GroupDetailResponse, GroupMember, PublicUser } from '../../types/coloc.ts';
import { downloadExpensesCsv } from '../../utils/csv.ts';
import { getInitials } from '../../utils/format.ts';
import { LuminousButton } from '../MotionPrimitives.tsx';

const SEARCH_DELAY_MS = 250;

/** Gestion des membres, export CSV et suppression du groupe. */
export function MembersTab({ groupDetail }: { groupDetail: GroupDetailResponse }) {
  const { t, tr } = usePreferences();
  const user = useAuthenticatedUser();
  const { isOwner, refresh, reloadGroups } = useGroups();
  const { pushToast } = useToasts();
  const runAction = useAction();
  const prefersReducedMotion = useReducedMotion();
  const [email, setEmail] = useState('');
  const [suggestions, setSuggestions] = useState<PublicUser[]>([]);
  const [adding, setAdding] = useState(false);
  const groupId = groupDetail.group.id;

  const query = email.trim();
  const memberIds = new Set(groupDetail.members.map((m) => m.userId));
  const visibleSuggestions =
    query.length < 2 ? [] : suggestions.filter((u) => !memberIds.has(u.id) && u.email !== query);

  useEffect(() => {
    if (query.length < 2) return;
    let active = true;
    const timer = setTimeout(() => {
      apiClient
        .searchUsers(query)
        .then((res) => active && setSuggestions(res.users))
        .catch(() => active && setSuggestions([]));
    }, SEARCH_DELAY_MS);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query]);

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    setAdding(true);
    await runAction(
      async () => {
        await apiClient.addMember(groupId, query);
        setEmail('');
        await refresh();
      },
      tr('Nouveau membre ajouté au groupe.', 'تمت إضافة عضو جديد.')
    );
    setAdding(false);
  }

  async function handleRemove(member: GroupMember) {
    const leaving = member.userId === user.id;
    const question = leaving
      ? tr('Quitter ce groupe ?', 'هل تريد مغادرة هذه المجموعة؟')
      : tr(`Retirer ${member.fullName} du groupe ?`, `إزالة ${member.fullName} من المجموعة؟`);
    if (!window.confirm(question)) return;
    await runAction(
      async () => {
        await apiClient.removeMember(groupId, member.userId);
        // Après un départ, le groupe n'est plus accessible : on recharge la liste.
        await (leaving ? reloadGroups() : refresh());
      },
      leaving
        ? tr('Vous avez quitté le groupe.', 'لقد غادرت المجموعة.')
        : tr('Membre retiré du groupe.', 'تمت إزالة العضو.')
    );
  }

  async function handleDeleteGroup() {
    const question = tr(
      `Supprimer définitivement « ${groupDetail.group.name} », ses dépenses et ses règlements ?`,
      `حذف « ${groupDetail.group.name} » ومصاريفها وتسوياتها نهائياً؟`
    );
    if (!window.confirm(question)) return;
    await runAction(
      async () => {
        await apiClient.deleteGroup(groupId);
        await reloadGroups();
      },
      tr('Groupe supprimé.', 'تم حذف المجموعة.')
    );
  }

  function handleExport() {
    downloadExpensesCsv(groupDetail);
    pushToast('success', tr('Export CSV téléchargé.', 'تم تنزيل ملف CSV.'));
  }

  return (
    <motion.div
      key={`tab-members-${groupDetail.group.id}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      className="grid grid-cols-1 lg:grid-cols-12 gap-6"
    >
      <div className="lg:col-span-7 bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl overflow-hidden shadow-xs">
        <div className="px-5 sm:px-6 py-4 border-b border-slate-200 dark:border-white/10 flex items-center justify-between gap-4">
          <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">
            {tr('Membres du groupe', 'أعضاء المجموعة')} ({groupDetail.members.length})
          </h3>
          <motion.button
            type="button"
            whileHover={prefersReducedMotion ? undefined : { y: -1 }}
            whileTap={prefersReducedMotion ? undefined : { scale: 0.96 }}
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 bg-white dark:bg-white/[0.06] border border-slate-300 dark:border-white/15 rounded-xl hover:bg-slate-50 dark:hover:bg-white/10 transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>{t.exportCsv}</span>
          </motion.button>
        </div>
        <ul className="divide-y divide-slate-200 dark:divide-white/10">
          {groupDetail.members.map((m, idx) => {
            const canRemove = m.role !== 'OWNER' && (isOwner || m.userId === user.id);

            return (
              <motion.li
                key={m.id}
                initial={prefersReducedMotion ? false : { opacity: 0, x: -6 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.18, delay: idx * 0.03 }}
                className="px-5 sm:px-6 py-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/70 dark:hover:bg-white/[0.025] transition-colors"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span className="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-500/15 text-emerald-800 dark:text-emerald-300 border border-emerald-200/70 dark:border-emerald-500/25 font-display text-xs font-bold flex items-center justify-center shrink-0">
                    {getInitials(m.fullName)}
                  </span>
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                      {m.fullName}
                    </div>
                    <div className="text-xs text-slate-500 dark:text-slate-400 truncate">
                      {m.email} ·{' '}
                      {m.role === 'OWNER' ? tr('Créateur', 'المنشئ') : tr('Membre', 'عضو')}
                    </div>
                  </div>
                </div>
                {canRemove && (
                  <button
                    type="button"
                    onClick={() => void handleRemove(m)}
                    className="text-xs font-medium text-rose-700 dark:text-rose-400 hover:underline shrink-0"
                  >
                    {m.userId === user.id ? tr('Quitter', 'مغادرة') : tr('Retirer', 'إزالة')}
                  </button>
                )}
              </motion.li>
            );
          })}
        </ul>
      </div>

      <div className="lg:col-span-5 bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/10 rounded-2xl p-5 sm:p-6 space-y-4 h-fit shadow-xs">
        <h3 className="font-display text-base font-bold text-slate-900 dark:text-white">
          {t.addMember}
        </h3>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          {tr(
            'Ajoutez une personne déjà inscrite sur ColocDZ avec son adresse email.',
            'أضف شخصاً مسجلاً في ColocDZ باستخدام بريده الإلكتروني.'
          )}
        </p>
        <form onSubmit={handleAdd} className="space-y-3">
          <input
            type="email"
            aria-label={tr('Email du membre à ajouter', 'بريد العضو')}
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="email@colocdz.dz"
            className="w-full px-3.5 py-2.5 text-sm bg-white dark:bg-[#080f0d] text-slate-900 dark:text-white border border-slate-300 dark:border-white/15 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-600/25 focus:border-emerald-600 dark:focus:border-emerald-400 transition-all"
          />

          <AnimatePresence>
            {visibleSuggestions.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                className="border border-slate-200 dark:border-white/10 bg-white dark:bg-[#080f0d] rounded-xl divide-y divide-slate-100 dark:divide-white/10 overflow-hidden"
              >
                {visibleSuggestions.map((u) => (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => {
                      setEmail(u.email);
                      setSuggestions([]);
                    }}
                    className="w-full text-start px-3 py-2 text-xs hover:bg-slate-50 dark:hover:bg-white/[0.06] flex items-center justify-between transition-colors"
                  >
                    <span className="font-medium text-slate-800 dark:text-slate-200">
                      {u.fullName}
                    </span>
                    <span className="text-slate-500 dark:text-slate-400">{u.email}</span>
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          <LuminousButton
            type="submit"
            disabled={adding}
            className="w-full px-4 py-2.5 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm disabled:opacity-60 transition-all"
          >
            <UserPlus className="w-4 h-4" />
            <span>
              {adding
                ? tr('Ajout…', 'جارٍ الإضافة…')
                : tr('Ajouter au groupe', 'إضافة إلى المجموعة')}
            </span>
          </LuminousButton>
        </form>
        {isOwner && (
          <div className="border-t border-slate-200 dark:border-white/10 pt-4">
            <button
              type="button"
              onClick={() => void handleDeleteGroup()}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-rose-700 dark:text-rose-400 hover:underline"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>{tr('Supprimer ce groupe', 'حذف هذه المجموعة')}</span>
            </button>
          </div>
        )}
      </div>
    </motion.div>
  );
}
