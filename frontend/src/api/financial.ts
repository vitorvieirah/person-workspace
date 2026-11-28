import { http } from './baseClient';

export interface MonthPeriod {
  id: number;
  year: number;
  month: number;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface CategoryBreakdownItem {
  id: number;
  name: string;
  color: string | null;
  amount: string;
  percentage: number;
}

export interface PeriodSummary {
  period: MonthPeriod;
  total_incomes: string;
  total_fixed_incomes: string;
  total_variable_incomes: string;
  total_fixed_expenses: string;
  total_fixed_expenses_paid: string;
  total_fixed_expenses_pending: string;
  fixed_expenses_paid_count: number;
  fixed_expenses_pending_count: number;
  balance_after_fixed_expenses: string;
  total_variable_expenses: string;
  total_expenses: string;
  available_balance: string;
  variable_expenses_by_category: CategoryBreakdownItem[];
}

export type IncomeType = 'FIXA' | 'VARIAVEL';
export type PaymentStatus = 'PAGO' | 'PENDENTE';

export interface IncomeEntry {
  id: number;
  period_id: number;
  description: string;
  amount: string;
  entry_date: string;
  income_type: IncomeType;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface VariableExpense {
  id: number;
  period_id: number;
  description: string;
  amount: string;
  expense_date: string;
  category_id: number;
  category: ExpenseCategory | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExpenseCategory {
  id: number;
  name: string;
  color: string | null;
  is_active: boolean;
  created_at: string;
}

export interface RecurringExpense {
  id: number;
  description: string;
  default_amount: string;
  is_active: boolean;
  started_at: string;
  ended_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface FixedExpenseInstance {
  id: number;
  period_id: number;
  recurring_expense_id: number;
  description: string;
  amount: string;
  due_date: string | null;
  payment_status: PaymentStatus;
  paid_at: string | null;
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// --- income requests ---

export function createIncome(data: {
  period_id: number;
  description: string;
  amount: string;
  entry_date: string;
  income_type: IncomeType;
  notes?: string | null;
}) {
  return http.financial<IncomeEntry>('/incomes', { method: 'POST', body: data });
}

export function updateIncome(
  id: number,
  data: Partial<{
    description: string;
    amount: string;
    entry_date: string;
    income_type: IncomeType;
    notes: string | null;
  }>,
) {
  return http.financial<IncomeEntry>(`/incomes/${id}`, { method: 'PUT', body: data });
}

export function deleteIncome(id: number) {
  return http.financial<void>(`/incomes/${id}`, { method: 'DELETE' });
}

export function listIncomes(periodId: number) {
  return http.financial<IncomeEntry[]>(`/periods/${periodId}/incomes`);
}

// --- variable expenses ---

export function createVariableExpense(data: {
  period_id: number;
  description: string;
  amount: string;
  expense_date: string;
  category_id: number;
  notes?: string | null;
}) {
  return http.financial<VariableExpense>('/variable-expenses', { method: 'POST', body: data });
}

export function updateVariableExpense(
  id: number,
  data: Partial<{
    description: string;
    amount: string;
    expense_date: string;
    category_id: number;
    notes: string | null;
  }>,
) {
  return http.financial<VariableExpense>(`/variable-expenses/${id}`, {
    method: 'PUT',
    body: data,
  });
}

export function deleteVariableExpense(id: number) {
  return http.financial<void>(`/variable-expenses/${id}`, { method: 'DELETE' });
}

export function listVariableExpenses(periodId: number) {
  return http.financial<VariableExpense[]>(`/periods/${periodId}/variable-expenses`);
}

// --- categories ---

export function listCategories(onlyActive = true) {
  const qs = `?only_active=${onlyActive ? 'true' : 'false'}`;
  return http.financial<ExpenseCategory[]>(`/categories${qs}`);
}

export function createCategory(data: {
  name: string;
  color?: string | null;
  is_active?: boolean;
}) {
  return http.financial<ExpenseCategory>('/categories', { method: 'POST', body: data });
}

export function updateCategory(
  id: number,
  data: Partial<{
    name: string;
    color: string | null;
    is_active: boolean;
  }>,
) {
  return http.financial<ExpenseCategory>(`/categories/${id}`, { method: 'PUT', body: data });
}

export function deactivateCategory(id: number) {
  return http.financial<ExpenseCategory>(`/categories/${id}`, { method: 'DELETE' });
}

// --- recurring expenses ---

export function listRecurringExpenses(includeInactive = true) {
  const qs = `?include_inactive=${includeInactive ? 'true' : 'false'}`;
  return http.financial<RecurringExpense[]>(`/recurring-expenses${qs}`);
}

export function createRecurringExpense(data: {
  description: string;
  default_amount: string;
  started_at?: string;
  ended_at?: string | null;
  notes?: string | null;
}) {
  return http.financial<RecurringExpense>('/recurring-expenses', {
    method: 'POST',
    body: data,
  });
}

export function updateRecurringExpense(
  id: number,
  data: Partial<{
    description: string;
    default_amount: string;
    started_at: string;
    ended_at: string | null;
    notes: string | null;
    is_active: boolean;
  }>,
) {
  return http.financial<RecurringExpense>(`/recurring-expenses/${id}`, {
    method: 'PUT',
    body: data,
  });
}

export function deactivateRecurringExpense(id: number) {
  return http.financial<RecurringExpense>(`/recurring-expenses/${id}`, {
    method: 'DELETE',
  });
}

// --- fixed expense instances ---

export function listFixedExpenses(periodId: number) {
  return http.financial<FixedExpenseInstance[]>(
    `/periods/${periodId}/fixed-expenses`,
  );
}

export function updateFixedExpense(
  id: number,
  data: Partial<{
    amount: string;
    due_date: string | null;
    notes: string | null;
  }>,
) {
  return http.financial<FixedExpenseInstance>(`/fixed-expenses/${id}`, {
    method: 'PUT',
    body: data,
  });
}

export function setFixedExpenseStatus(id: number, payment_status: PaymentStatus) {
  return http.financial<FixedExpenseInstance>(`/fixed-expenses/${id}/status`, {
    method: 'PATCH',
    body: { payment_status },
  });
}

// --- periods / summary ---

export function getCurrentPeriodSummary() {
  return http.financial<PeriodSummary>('/periods/current');
}

export function getPeriodSummary(year: number, month: number) {
  return http.financial<PeriodSummary>(`/periods/${year}/${month}`);
}

export function listPeriods() {
  return http.financial<MonthPeriod[]>('/periods/list');
}
