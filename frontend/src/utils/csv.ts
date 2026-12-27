import type { GroupDetailResponse } from '../types/coloc.ts';
import { formatCentimesPlain } from './format.ts';

const HEADER = [
  'Date',
  'Description',
  'Categorie',
  'Payeur',
  'Devise_Origine',
  'Montant_Origine',
  'Montant_DZD',
  'Mode_Repartition',
];

/** Protège un texte libre : guillemets doublés et formules de tableur neutralisées. */
export function csvText(value: string): string {
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return `"${safe.replace(/"/g, '""')}"`;
}

export function buildExpensesCsv(detail: GroupDetailResponse): string {
  const rows = detail.expenses.map((exp) => [
    exp.expenseDate,
    csvText(exp.description),
    exp.category,
    csvText(exp.paidByFullName),
    exp.originalCurrency,
    formatCentimesPlain(exp.originalAmountCentimes),
    formatCentimesPlain(exp.amountDzdCentimes),
    exp.splitMode,
  ]);
  return [HEADER, ...rows].map((row) => row.join(',')).join('\r\n');
}

export function downloadExpensesCsv(detail: GroupDetailResponse): void {
  // Le BOM UTF-8 permet à Excel d'afficher correctement les accents.
  const blob = new Blob(['\uFEFF', buildExpensesCsv(detail)], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `colocdz-${detail.group.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}
