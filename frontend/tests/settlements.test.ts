import { describe, expect, it } from 'vitest';
import type { SettlementItem } from '../src/types/coloc.ts';
import { SETTLEMENT_FILTERS, filterSettlements } from '../src/utils/settlements.ts';

const settlements = [
  { id: 1, status: 'PROPOSE' },
  { id: 2, status: 'CONFIRME' },
  { id: 3, status: 'ANNULE' },
  { id: 4, status: 'PROPOSE' },
] as SettlementItem[];

const idsFor = (filter: Parameters<typeof filterSettlements>[1]) =>
  filterSettlements(settlements, filter).map((s) => s.id);

describe('filtre des règlements', () => {
  it('garde seulement les règlements de l’état choisi', () => {
    expect(idsFor('PROPOSE')).toEqual([1, 4]);
    expect(idsFor('CONFIRME')).toEqual([2]);
    expect(idsFor('ANNULE')).toEqual([3]);
  });

  it('montre tout avec le filtre « Tous », et propose chaque état', () => {
    expect(idsFor('ALL')).toEqual([1, 2, 3, 4]);
    expect(SETTLEMENT_FILTERS.map((f) => f.value)).toEqual([
      'ALL',
      'PROPOSE',
      'CONFIRME',
      'ANNULE',
    ]);
  });
});
