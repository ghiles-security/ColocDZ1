import type {
  ExpenseCategory,
  ExpenseItem,
  GroupCategory,
  GroupDetailResponse,
  GroupInfo,
  GroupMember,
  GroupSummary,
  PaymentMethod,
  PublicUser,
  RateConvertResponse,
  SettlementItem,
  SettlementStatus,
  SplitMode,
  SupportedCurrency,
} from '../types/coloc.ts';

/** Contenu du formulaire de dépense, identique pour un ajout et une modification. */
export interface ExpensePayload {
  description: string;
  category: ExpenseCategory;
  paidByUserId: number;
  originalCurrency: SupportedCurrency;
  originalAmount: string;
  expenseDate: string;
  splitMode: SplitMode;
  participantUserIds?: number[];
  exactShares?: Array<{ userId: number; amountDzd: string }>;
  percentageShares?: Array<{ userId: number; percentage: string }>;
  manualRate?: string;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/** Vide en développement (proxy Vite) ; URL de Render en production. */
const API_BASE_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '');
export const API_DOCS_URL = `${API_BASE_URL}/docs`;

export function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : 'Une erreur inattendue est survenue.';
}

export class ApiClient {
  private token: string | null = null;
  /** Appelé quand le serveur refuse le token d'un utilisateur connecté. */
  onUnauthorized: ((message: string) => void) | null = null;

  setToken(token: string | null): void {
    this.token = token;
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers = new Headers(options.headers);
    if (!headers.has('Content-Type') && options.body) {
      headers.set('Content-Type', 'application/json');
    }
    if (this.token) {
      headers.set('Authorization', `Bearer ${this.token}`);
    }

    let res: Response;
    try {
      res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
    } catch {
      throw new ApiError('Impossible de joindre le serveur. Vérifiez votre connexion.', 0);
    }

    const contentType = res.headers.get('content-type') || '';
    const isJson = contentType.includes('application/json');
    const payload = isJson ? await res.json().catch(() => null) : null;

    if (!res.ok) {
      const message =
        payload && typeof payload.error === 'string' ? payload.error : `Erreur HTTP ${res.status}`;
      if (res.status === 401 && headers.has('Authorization')) this.onUnauthorized?.(message);
      throw new ApiError(message, res.status);
    }

    return payload as T;
  }

  async checkHealth(): Promise<{ status: string }> {
    return this.request('/health');
  }

  async login(email: string, password: string): Promise<{ user: PublicUser; token: string }> {
    return this.request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  async register(
    fullName: string,
    email: string,
    password: string
  ): Promise<{ user: PublicUser; token: string }> {
    return this.request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ fullName, email, password }),
    });
  }

  async getProfile(): Promise<{ user: PublicUser }> {
    return this.request('/api/auth/me');
  }

  async listGroups(): Promise<{ groups: GroupSummary[] }> {
    return this.request('/api/groups');
  }

  async createGroup(params: {
    name: string;
    description: string;
    category: GroupCategory;
    memberEmails: string[];
  }): Promise<{ group: GroupInfo }> {
    return this.request('/api/groups', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async getGroupDetail(groupId: number): Promise<GroupDetailResponse> {
    return this.request(`/api/groups/${groupId}`);
  }

  async deleteGroup(groupId: number): Promise<{ deleted: boolean }> {
    return this.request(`/api/groups/${groupId}`, { method: 'DELETE' });
  }

  async addMember(groupId: number, email: string): Promise<{ members: GroupMember[] }> {
    return this.request(`/api/groups/${groupId}/members`, {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  }

  async removeMember(groupId: number, userId: number): Promise<{ members: GroupMember[] }> {
    return this.request(`/api/groups/${groupId}/members/${userId}`, {
      method: 'DELETE',
    });
  }

  async searchUsers(query: string): Promise<{ users: PublicUser[] }> {
    return this.request(`/api/users/search?q=${encodeURIComponent(query)}`);
  }

  async getRate(from: SupportedCurrency): Promise<RateConvertResponse> {
    return this.request(`/api/rates/convert?from=${from}`);
  }

  async createExpense(groupId: number, payload: ExpensePayload): Promise<{ expense: ExpenseItem }> {
    return this.request(`/api/groups/${groupId}/expenses`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async updateExpense(
    groupId: number,
    expenseId: number,
    payload: ExpensePayload
  ): Promise<{ expense: ExpenseItem }> {
    return this.request(`/api/groups/${groupId}/expenses/${expenseId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  }

  async deleteExpense(groupId: number, expenseId: number): Promise<{ deleted: boolean }> {
    return this.request(`/api/groups/${groupId}/expenses/${expenseId}`, {
      method: 'DELETE',
    });
  }

  async createSettlement(
    groupId: number,
    payload: {
      fromUserId: number;
      toUserId: number;
      amountDzd: string;
      method: PaymentMethod;
      note: string;
    }
  ): Promise<{ settlement: SettlementItem }> {
    return this.request(`/api/groups/${groupId}/settlements`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async transitionSettlement(
    groupId: number,
    settlementId: number,
    status: Extract<SettlementStatus, 'CONFIRME' | 'ANNULE'>
  ): Promise<{ settlement: SettlementItem }> {
    return this.request(`/api/groups/${groupId}/settlements/${settlementId}/transition`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  }
}

export const apiClient = new ApiClient();
