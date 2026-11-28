import { http } from './baseClient';

const PRODUCTIVITY_ROOT = '/v1/productivity';

export type TaskClassification = 'Redução' | 'Insuplemental' | 'Importante';
export type TaskScore = 'Baixo' | 'Médio' | 'Alto';
export type TaskWeekday =
  | 'Segunda'
  | 'Terça'
  | 'Quarta'
  | 'Quinta'
  | 'Sexta'
  | 'Sábado'
  | 'Domingo';
export type TaskStatus = 'Pendente' | 'Concluída';

export interface ProductivityTask {
  id: number;
  title: string;
  classification: TaskClassification;
  weekday: TaskWeekday;
  mental_effort: TaskScore;
  time_requirement: TaskScore;
  impact: TaskScore;
  start_date: string;
  is_active: boolean;
  occurrence_date: string | null;
  status: TaskStatus | null;
  completed_at: string | null;
  points: number;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface DailyTarget {
  id: number;
  target_date: string;
  target_points: number;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProductivityBreakdownItem {
  key: string;
  label: string;
  task_count: number;
  completed_task_count: number;
  pending_task_count: number;
  total_points: number;
  realized_points: number;
  percentage_of_realized_points: number;
}

export interface ProductivityDaySummary {
  target_date: string;
  target_points: number;
  realized_points: number;
  target_percentage: number;
  planned_task_count: number;
  completed_task_count: number;
  pending_task_count: number;
  mental_effort_points: ProductivityBreakdownItem[];
  time_points: ProductivityBreakdownItem[];
  impact_points: ProductivityBreakdownItem[];
}

export interface ProductivityHistoryRow {
  target_date: string;
  target_points: number;
  realized_points: number;
  target_percentage: number;
  planned_task_count: number;
  completed_task_count: number;
  pending_task_count: number;
}

export interface ProductivityHistoryResponse {
  rows: ProductivityHistoryRow[];
}

export interface ProductivityTaskListResponse {
  date: string;
  tasks: ProductivityTask[];
}

export interface ProductivityPeriodReport {
  label: string;
  start_date: string;
  end_date: string;
  target_points: number;
  realized_points: number;
  target_percentage: number;
  average_daily_points: number;
  average_daily_target_percentage: number;
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  best_day: ProductivityHistoryRow | null;
  worst_day: ProductivityHistoryRow | null;
  daily_rows: ProductivityHistoryRow[];
  mental_effort_stats: ProductivityBreakdownItem[];
  time_stats: ProductivityBreakdownItem[];
  impact_stats: ProductivityBreakdownItem[];
}

export interface ProductivityStatsResponse {
  start_date: string;
  end_date: string;
  items: ProductivityBreakdownItem[];
}

export interface ProductivityDashboard {
  today: ProductivityDaySummary;
  recent_days: ProductivityHistoryRow[];
  recent_mental_effort_stats: ProductivityBreakdownItem[];
  recent_time_stats: ProductivityBreakdownItem[];
  recent_impact_stats: ProductivityBreakdownItem[];
}

export interface TaskPointsPreview {
  mental_effort: TaskScore;
  time_requirement: TaskScore;
  impact: TaskScore;
  points: number;
}

export function getProductivityDaySummary(targetDate: string) {
  return http.general<ProductivityDaySummary>(`${PRODUCTIVITY_ROOT}/days/${targetDate}`);
}

export function getProductivityDashboardToday() {
  return http.general<ProductivityDashboard>(`${PRODUCTIVITY_ROOT}/dashboard/today`);
}

export function listProductivityTasks(targetDate: string) {
  return http.general<ProductivityTaskListResponse>(
    `${PRODUCTIVITY_ROOT}/tasks?target_date=${encodeURIComponent(targetDate)}`,
  );
}

export function getProductivityTask(taskId: number) {
  return http.general<ProductivityTask>(`${PRODUCTIVITY_ROOT}/tasks/${taskId}`);
}

export function createProductivityTask(data: {
  title: string;
  classification: TaskClassification;
  weekday: TaskWeekday;
  mental_effort: TaskScore;
  time_requirement: TaskScore;
  impact: TaskScore;
  start_date: string;
  notes?: string | null;
}) {
  return http.general<ProductivityTask>(`${PRODUCTIVITY_ROOT}/tasks`, {
    method: 'POST',
    body: data,
  });
}

export function updateProductivityTask(
  taskId: number,
  data: Partial<{
    title: string;
    classification: TaskClassification;
    weekday: TaskWeekday;
    mental_effort: TaskScore;
    time_requirement: TaskScore;
    impact: TaskScore;
    start_date: string;
    notes: string | null;
    is_active: boolean;
  }>,
) {
  return http.general<ProductivityTask>(`${PRODUCTIVITY_ROOT}/tasks/${taskId}`, {
    method: 'PUT',
    body: data,
  });
}

export function deleteProductivityTask(taskId: number) {
  return http.general<void>(`${PRODUCTIVITY_ROOT}/tasks/${taskId}`, { method: 'DELETE' });
}

export function completeProductivityTask(taskId: number, targetDate: string) {
  return http.general<ProductivityTask>(
    `${PRODUCTIVITY_ROOT}/tasks/${taskId}/complete?target_date=${encodeURIComponent(targetDate)}`,
    { method: 'PATCH' },
  );
}

export function reopenProductivityTask(taskId: number, targetDate: string) {
  return http.general<ProductivityTask>(
    `${PRODUCTIVITY_ROOT}/tasks/${taskId}/reopen?target_date=${encodeURIComponent(targetDate)}`,
    { method: 'PATCH' },
  );
}

export function getDailyTarget(targetDate: string) {
  return http.general<DailyTarget | null>(`${PRODUCTIVITY_ROOT}/targets/${targetDate}`);
}

export function upsertDailyTarget(
  targetDate: string,
  data: { target_points: number; notes?: string | null },
) {
  return http.general<DailyTarget>(`${PRODUCTIVITY_ROOT}/targets/${targetDate}`, {
    method: 'PUT',
    body: data,
  });
}

export function getProductivityHistory(params?: {
  start_date?: string;
  end_date?: string;
  limit?: number;
}) {
  const qs = new URLSearchParams();
  if (params?.start_date) qs.set('start_date', params.start_date);
  if (params?.end_date) qs.set('end_date', params.end_date);
  if (params?.limit) qs.set('limit', String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : '';
  return http.general<ProductivityHistoryResponse>(`${PRODUCTIVITY_ROOT}/history${suffix}`);
}

export function getWeeklyProductivityReport(referenceDate: string) {
  return http.general<ProductivityPeriodReport>(
    `${PRODUCTIVITY_ROOT}/reports/weekly?reference_date=${encodeURIComponent(referenceDate)}`,
  );
}

export function getMonthlyProductivityReport(year: number, month: number) {
  return http.general<ProductivityPeriodReport>(
    `${PRODUCTIVITY_ROOT}/reports/monthly?year=${year}&month=${month}`,
  );
}

export function getCustomProductivityReport(startDate: string, endDate: string) {
  return http.general<ProductivityPeriodReport>(
    `${PRODUCTIVITY_ROOT}/reports/period?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`,
  );
}

export function getTaskPointsPreview(data: {
  mental_effort: TaskScore;
  time_requirement: TaskScore;
  impact: TaskScore;
}) {
  const qs = new URLSearchParams({
    mental_effort: data.mental_effort,
    time_requirement: data.time_requirement,
    impact: data.impact,
  });
  return http.general<TaskPointsPreview>(`${PRODUCTIVITY_ROOT}/tasks/points-preview?${qs.toString()}`);
}
