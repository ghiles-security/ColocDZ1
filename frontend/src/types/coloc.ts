export type GroupCategory = 'COLOCATION' | 'VOYAGE' | 'EVENEMENT' | 'PROJET';
export type ExpenseCategory =
  'LOYER' | 'COURSES' | 'FACTURES' | 'TRANSPORT' | 'RESTAURATION' | 'AUTRE';
export type SplitMode = 'EQUAL' | 'EXACT' | 'PERCENTAGE';
export type RateSource =
  'NATIVE' | 'FRANKFURTER_LIVE' | 'FRANKFURTER_CACHE' | 'FALLBACK_CACHE' | 'MANUAL';
export type SettlementStatus = 'PROPOSE' | 'CONFIRME' | 'ANNULE';
export type PaymentMethod = 'ESPECES' | 'BARIDIMOB' | 'CCP' | 'VIREMENT';
export type SupportedCurrency = 'DZD' | 'EUR' | 'USD' | 'GBP' | 'CAD' | 'MAD' | 'TND';

export interface PublicUser {
  id: number;
  fullName: string;
  email: string;
  createdAt: string;
}

export interface GroupInfo {
  id: number;
  name: string;
  description: string;
  category: GroupCategory;
  baseCurrency: 'DZD';
  createdBy: number;
  createdAt: string;
}

export interface GroupSummary extends GroupInfo {
  memberCount: number;
  expenseCount: number;
  totalDzdCentimes: number;
}

export interface GroupMember {
  id: number;
  groupId: number;
  userId: number;
  role: 'OWNER' | 'MEMBER';
  joinedAt: string;
  fullName: string;
  email: string;
}

export interface ExpenseShare {
  id: number;
  expenseId: number;
  userId: number;
  userFullName: string;
  shareDzdCentimes: number;
  percentageBps: number | null;
}

export interface ExpenseItem {
  id: number;
  groupId: number;
  paidByUserId: number;
  paidByFullName: string;
  createdByUserId: number;
  description: string;
  category: ExpenseCategory;
  originalCurrency: SupportedCurrency;
  originalAmountCentimes: number;
  exchangeRateMicros: number;
  rateSource: RateSource;
  rateDate: string;
  amountDzdCentimes: number;
  splitMode: SplitMode;
  expenseDate: string;
  createdAt: string;
  shares: ExpenseShare[];
}

export interface SettlementItem {
  id: number;
  groupId: number;
  fromUserId: number;
  fromUserFullName: string;
  toUserId: number;
  toUserFullName: string;
  amountDzdCentimes: number;
  status: SettlementStatus;
  method: PaymentMethod;
  note: string;
  proposedByUserId: number;
  confirmedByUserId: number | null;
  createdAt: string;
  updatedAt: string;
}

export interface MemberBalance {
  userId: number;
  fullName: string;
  email: string;
  totalPaidCentimes: number;
  totalShareCentimes: number;
  settlementsPaidCentimes: number;
  settlementsReceivedCentimes: number;
  netBalanceCentimes: number;
}

export interface DebtTransfer {
  fromUserId: number;
  fromUserFullName: string;
  toUserId: number;
  toUserFullName: string;
  amountDzdCentimes: number;
  /** Montant encore proposable, hors règlements déjà en attente. */
  proposableDzdCentimes: number;
}

export interface DebtSummary {
  balances: MemberBalance[];
  directDebtsBefore: DebtTransfer[];
  simplifiedTransfers: DebtTransfer[];
  transactionsBeforeCount: number;
  transactionsAfterCount: number;
  transactionsSaved: number;
  /** Vrai si le nombre de virements est le minimum mathématique. */
  isOptimal: boolean;
}

export interface GroupDetailResponse {
  group: GroupInfo;
  members: GroupMember[];
  expenses: ExpenseItem[];
  settlements: SettlementItem[];
  debtSummary: DebtSummary;
}

export interface RateConvertResponse {
  baseCurrency: SupportedCurrency;
  targetCurrency: 'DZD';
  rateMicros: number;
  rateDate: string;
  rateSource: RateSource;
  convertedDzdCentimes: number | null;
}
