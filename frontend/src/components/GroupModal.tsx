import { X } from 'lucide-react';
import { motion } from 'motion/react';
import { useEffect, useState, type FormEvent } from 'react';
import { usePreferences } from '../contexts/PreferencesContext.tsx';
import { apiClient, errorMessage } from '../services/apiClient.ts';
import type { GroupCategory } from '../types/coloc.ts';
import { LuminousButton } from './MotionPrimitives.tsx';

interface GroupModalProps {
  onClose: () => void;
  onCreated: (groupId: number) => void;
}

const inputClass =
  'w-full px-3.5 py-2.5 text-sm bg-white dark:bg-[#080f0d] text-slate-900 dark:text-white border border-slate-300 dark:border-white/15 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-600/25 focus:border-emerald-600 dark:focus:border-emerald-400 transition-all';

export function GroupModal({ onClose, onCreated }: GroupModalProps) {
  const { tr } = usePreferences();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<GroupCategory>('COLOCATION');
  const [emailsInput, setEmailsInput] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const memberEmails = emailsInput
        .split(/[\s,;]+/)
        .map((s) => s.trim())
        .filter((s) => s.length > 0);

      const res = await apiClient.createGroup({
        name,
        description,
        category,
        memberEmails,
      });
      onCreated(res.group.id);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.16 }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="group-modal-title"
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 14 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 12 }}
        transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
        className="bg-white dark:bg-[#0e1715] border border-slate-200/90 dark:border-white/12 rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden"
      >
        <div className="px-6 py-4 border-b border-slate-200 dark:border-white/10 flex items-center justify-between">
          <div>
            <h2
              id="group-modal-title"
              className="font-display text-lg font-bold text-slate-900 dark:text-white"
            >
              {tr('Créer un groupe de dépenses', 'إنشاء مجموعة مصاريف')}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {tr('Colocation, voyage étudiant ou projet partagé', 'سكن مشترك أو رحلة أو مشروع')}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={tr('Fermer', 'إغلاق')}
            className="p-1.5 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div
              role="alert"
              className="p-3 text-sm text-rose-800 dark:text-rose-200 bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800/70 rounded-xl"
            >
              {error}
            </div>
          )}

          <div className="space-y-1.5">
            <label
              htmlFor="group-1"
              className="block text-sm font-medium text-slate-700 dark:text-slate-200"
            >
              {tr('Nom du groupe', 'اسم المجموعة')}
            </label>
            <input
              id="group-1"
              type="text"
              required
              minLength={2}
              value={name}
              maxLength={100}
              onChange={(e) => setName(e.target.value)}
              placeholder="Ex. Coloc Hydra ou Roadtrip Kabylie"
              className={inputClass}
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="group-2"
              className="block text-sm font-medium text-slate-700 dark:text-slate-200"
            >
              {tr('Type de groupe', 'نوع المجموعة')}
            </label>
            <select
              id="group-2"
              value={category}
              onChange={(e) => setCategory(e.target.value as GroupCategory)}
              className={inputClass}
            >
              <option value="COLOCATION">{tr('Colocation', 'سكن مشترك')}</option>
              <option value="VOYAGE">{tr('Voyage étudiant', 'رحلة طلابية')}</option>
              <option value="EVENEMENT">{tr('Événement / Sortie', 'حدث / خرجة')}</option>
              <option value="PROJET">{tr('Projet / Club', 'مشروع / نادي')}</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="group-3"
              className="block text-sm font-medium text-slate-700 dark:text-slate-200"
            >
              {tr('Description (optionnel)', 'الوصف (اختياري)')}
            </label>
            <input
              id="group-3"
              type="text"
              value={description}
              maxLength={300}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Ex. Dépenses mensuelles du semestre"
              className={inputClass}
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="group-4"
              className="block text-sm font-medium text-slate-700 dark:text-slate-200"
            >
              {tr('Inviter des membres par email (optionnel)', 'دعوة أعضاء بالبريد (اختياري)')}
            </label>
            <input
              id="group-4"
              type="text"
              value={emailsInput}
              onChange={(e) => setEmailsInput(e.target.value)}
              placeholder="sara@colocdz.dz, karim@colocdz.dz"
              className={inputClass}
            />
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {tr(
                'Séparez plusieurs adresses par une virgule. Chaque personne doit déjà avoir un compte.',
                'افصل بين العناوين بفاصلة. يجب أن يملك كل شخص حساباً.'
              )}
            </p>
          </div>

          <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-white/10">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium text-slate-700 dark:text-slate-200 bg-white dark:bg-white/[0.06] border border-slate-300 dark:border-white/15 rounded-xl hover:bg-slate-50 dark:hover:bg-white/10 transition-colors"
            >
              {tr('Annuler', 'إلغاء')}
            </button>
            <LuminousButton
              type="submit"
              disabled={submitting}
              className="px-5 py-2 text-sm font-semibold text-white bg-gradient-to-b from-emerald-700 to-teal-800 hover:from-emerald-600 hover:to-teal-700 rounded-xl shadow-sm transition-all disabled:opacity-60"
            >
              {submitting
                ? tr('Création…', 'جارٍ الإنشاء…')
                : tr('Créer le groupe', 'إنشاء المجموعة')}
            </LuminousButton>
          </div>
        </form>
      </motion.div>
    </motion.div>
  );
}
