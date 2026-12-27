import { describe, expect, it } from 'vitest';
import type { GroupDetailResponse } from '../src/types/coloc.ts';
import { buildExpensesCsv, csvText } from '../src/utils/csv.ts';
import {
  convertToDzdCentimes,
  equalPercentages,
  formatMoney,
  isValidPercentageTotal,
  parseDecimalToCentimesClient,
  parseRateMicros,
} from '../src/utils/format.ts';

describe('montants', () => {
  it('lit les montants sans erreur de flottant', () => {
    expect(parseDecimalToCentimesClient('0.29')).toBe(29);
    expect(parseDecimalToCentimesClient('1 250,5')).toBe(125050);
    for (const invalid of ['', '-1', '1.234', 'abc', '1e5']) {
      expect(parseDecimalToCentimesClient(invalid)).toBeNull();
    }
  });

  it('affiche les montants avec séparateur de milliers', () => {
    expect(formatMoney(2779688, 'DZD', true)).toBe('+27 796.88 DZD');
    expect(formatMoney(-5)).toBe('-0.05 DZD');
  });

  it('convertit comme le serveur', () => {
    expect(convertToDzdCentimes(2400, 150_390_000)).toBe(360_936);
    expect(parseRateMicros('150,39')).toBe(150_390_000);
    expect(parseRateMicros('0')).toBeNull();
  });
});

describe('pourcentages', () => {
  it('propose des pourcentages qui font toujours 100,00 %', () => {
    expect(equalPercentages(3)).toEqual(['33.34', '33.33', '33.33']);
    for (let n = 1; n <= 50; n += 1) {
      const total = equalPercentages(n).reduce(
        (sum, value) => sum + (parseDecimalToCentimesClient(value) ?? 0),
        0
      );
      expect(total).toBe(10_000);
    }
  });

  it('accepte 99,99 % dû aux arrondis, mais pas un vrai écart', () => {
    expect(isValidPercentageTotal([3333, 3333, 3333])).toBe(true);
    expect(isValidPercentageTotal([5000, 4000])).toBe(false);
    expect(isValidPercentageTotal([])).toBe(false);
  });
});

describe('export CSV', () => {
  it('neutralise les formules et échappe les guillemets', () => {
    expect(csvText('=1+1')).toBe('"\'=1+1"');
    expect(csvText('Le "F3"')).toBe('"Le ""F3"""');
  });

  it('écrit une ligne par dépense', () => {
    const expense = {
      expenseDate: '2026-12-04',
      description: 'Serveur, domaine',
      category: 'FACTURES',
      paidByFullName: 'Karim',
      originalCurrency: 'EUR',
      originalAmountCentimes: 2400,
      amountDzdCentimes: 360936,
      splitMode: 'EQUAL',
    };
    const csv = buildExpensesCsv({ expenses: [expense] } as unknown as GroupDetailResponse);
    expect(csv.split('\r\n')[1]).toBe(
      '2026-12-04,"Serveur, domaine",FACTURES,"Karim",EUR,24.00,3609.36,EQUAL'
    );
  });
});
