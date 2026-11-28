import { http } from './baseClient';
import type { ProductivityHistoryRow } from './productivity';

const WEEKLY_REPORTS_ROOT = '/v1/weekly-reports';

export type WeeklyReportStatus = 'Pendente de finalização' | 'Finalizado';
export type WeeklyReportMood = 'very_bad' | 'bad' | 'neutral' | 'good' | 'great';

export interface WeeklyReportListItem {
  id: number;
  week_start_date: string;
  week_end_date: string;
  status: WeeklyReportStatus;
  mood: WeeklyReportMood | null;
  created_at: string;
  finalized_at: string | null;
}

export interface WeeklyReportFinancialExpenseItem {
  source_type: string;
  event_date: string;
  description: string;
  amount: string;
  category_name: string | null;
}

export interface WeeklyReportFinancialCategoryItem {
  category_name: string;
  amount: string;
}

export interface WeeklyReportFinancialSection {
  total_spent: string;
  expense_count: number;
  expenses: WeeklyReportFinancialExpenseItem[];
  category_breakdown: WeeklyReportFinancialCategoryItem[];
}

export interface WeeklyReportDietDay {
  target_date: string;
  weekday_label: string;
  completed: boolean;
}

export interface WeeklyReportDietSection {
  days: WeeklyReportDietDay[];
  completed_days: number;
  missed_days: number;
  completion_percentage: number;
}

export interface WeeklyReportProductivitySection {
  realized_points: number;
  target_points: number;
  target_percentage: number;
  daily_rows: ProductivityHistoryRow[];
}

export interface WeeklyReportDetail {
  id: number;
  week_start_date: string;
  week_end_date: string;
  status: WeeklyReportStatus;
  mood: WeeklyReportMood | null;
  general_summary: string | null;
  created_at: string;
  updated_at: string;
  finalized_at: string | null;
  is_read_only: boolean;
  uses_snapshot: boolean;
  productivity: WeeklyReportProductivitySection;
  financial: WeeklyReportFinancialSection;
  diet: WeeklyReportDietSection;
}

export interface WeeklyReportEnsureResponse {
  created_count: number;
  created_report_ids: number[];
}

export function ensureWeeklyReports(referenceDate?: string) {
  const suffix = referenceDate ? `?reference_date=${encodeURIComponent(referenceDate)}` : '';
  return http.general<WeeklyReportEnsureResponse>(`${WEEKLY_REPORTS_ROOT}/ensure${suffix}`, {
    method: 'POST',
  });
}

export function listWeeklyReports(referenceDate?: string) {
  const suffix = referenceDate ? `?reference_date=${encodeURIComponent(referenceDate)}` : '';
  return http.general<WeeklyReportListItem[]>(`${WEEKLY_REPORTS_ROOT}${suffix}`);
}

export function getWeeklyReport(reportId: number, referenceDate?: string) {
  const suffix = referenceDate ? `?reference_date=${encodeURIComponent(referenceDate)}` : '';
  return http.general<WeeklyReportDetail>(`${WEEKLY_REPORTS_ROOT}/${reportId}${suffix}`);
}

export function updateWeeklyReport(
  reportId: number,
  data: Partial<{
    mood: WeeklyReportMood | null;
    general_summary: string | null;
  }>,
) {
  return http.general<WeeklyReportDetail>(`${WEEKLY_REPORTS_ROOT}/${reportId}`, {
    method: 'PATCH',
    body: data,
  });
}

export function finalizeWeeklyReport(
  reportId: number,
  data: Partial<{
    mood: WeeklyReportMood | null;
    general_summary: string | null;
  }>,
) {
  return http.general<WeeklyReportDetail>(`${WEEKLY_REPORTS_ROOT}/${reportId}/finalize`, {
    method: 'POST',
    body: data,
  });
}
