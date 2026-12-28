import type { SettlementItem, SettlementStatus } from '../types/coloc.ts';

export type SettlementFilter = 'ALL' | SettlementStatus;

export const SETTLEMENT_FILTERS: Array<{ value: SettlementFilter; fr: string; ar: string }> = [
  { value: 'ALL', fr: 'Tous', ar: 'الكل' },
  { value: 'PROPOSE', fr: 'En attente', ar: 'قيد الانتظار' },
  { value: 'CONFIRME', fr: 'Confirmés', ar: 'مؤكدة' },
  { value: 'ANNULE', fr: 'Annulés', ar: 'ملغاة' },
];

/** Garde les règlements de l'état choisi, dans le même ordre. */
export function filterSettlements(
  settlements: SettlementItem[],
  filter: SettlementFilter
): SettlementItem[] {
  return filter === 'ALL' ? settlements : settlements.filter((s) => s.status === filter);
}
