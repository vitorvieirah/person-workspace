import { useEffect, useMemo, useState } from 'react';
import {
  getCustomProductivityReport,
  getMonthlyProductivityReport,
  getProductivityDaySummary,
  getWeeklyProductivityReport,
  ProductivityBreakdownItem,
  ProductivityDaySummary,
  ProductivityPeriodReport,
} from '../../api/productivity';
import { formatDateBR, toISODate } from '../../utils/format';

type ReportMode = 'day' | 'week' | 'month' | 'custom';

function BreakdownList({
  title,
  items,
  tone,
}: {
  title: string;
  items: ProductivityBreakdownItem[];
  tone: 'primary' | 'positive';
}) {
  const color = tone === 'primary' ? '#7c3aed' : '#16a34a';

  return (
    <div className="panel">
      <h3>{title}</h3>
      <ul className="category-breakdown">
        {items.map((item) => (
          <li key={item.key} className="category-breakdown-item">
            <div className="category-breakdown-head">
              <span className="category-name">{item.label}</span>
              <span className="category-amount">
                {item.task_count} tarefa(s) · {item.realized_points} pts
              </span>
            </div>
            <div className="category-bar">
              <div
                className="category-bar-fill"
                style={{
                  width: `${Math.min(100, item.percentage_of_realized_points)}%`,
                  backgroundColor: color,
                }}
              />
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function ProductivityReports() {
  const today = useMemo(() => new Date(), []);
  const [mode, setMode] = useState<ReportMode>('week');
  const [referenceDate, setReferenceDate] = useState(toISODate(today));
  const [monthValue, setMonthValue] = useState(
    `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`,
  );
  const [customStart, setCustomStart] = useState(toISODate(today));
  const [customEnd, setCustomEnd] = useState(toISODate(today));
  const [daySummary, setDaySummary] = useState<ProductivityDaySummary | null>(null);
  const [report, setReport] = useState<ProductivityPeriodReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function loadCurrentReport(currentMode: ReportMode) {
    setLoading(true);
    setError(null);
    setDaySummary(null);
    setReport(null);
    try {
      if (currentMode === 'day') {
        const summary = await getProductivityDaySummary(referenceDate);
        setDaySummary(summary);
        return;
      }
      if (currentMode === 'week') {
        const weekly = await getWeeklyProductivityReport(referenceDate);
        setReport(weekly);
        return;
      }
      if (currentMode === 'month') {
        const [year, month] = monthValue.split('-').map(Number);
        const monthly = await getMonthlyProductivityReport(year, month);
        setReport(monthly);
        return;
      }
      if (!customStart || !customEnd) {
        throw new Error('Informe a data inicial e final do período personalizado.');
      }
      const custom = await getCustomProductivityReport(customStart, customEnd);
      setReport(custom);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar report');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadCurrentReport(mode);
  }, []);

  function submitFilters(e: React.FormEvent) {
    e.preventDefault();
    void loadCurrentReport(mode);
  }

  const breakdowns = daySummary
    ? {
        mental_effort: daySummary.mental_effort_points,
        time: daySummary.time_points,
        impact: daySummary.impact_points,
      }
    : report
      ? {
          mental_effort: report.mental_effort_stats,
          time: report.time_stats,
          impact: report.impact_stats,
        }
      : null;

  return (
    <div className="crud-panel stack">
      <section className="panel">
        <div className="crud-toolbar">
          <h3>Reports de produtividade</h3>
        </div>

        <form className="productivity-report-form" onSubmit={submitFilters}>
          <label className="field">
            <span>Visão</span>
            <select value={mode} onChange={(e) => setMode(e.target.value as ReportMode)}>
              <option value="day">Dia</option>
              <option value="week">Semana</option>
              <option value="month">Mês</option>
              <option value="custom">Período personalizado</option>
            </select>
          </label>

          {(mode === 'day' || mode === 'week') && (
            <label className="field">
              <span>Data de referência</span>
              <input
                type="date"
                value={referenceDate}
                onChange={(e) => setReferenceDate(e.target.value)}
              />
            </label>
          )}

          {mode === 'month' && (
            <label className="field">
              <span>Mês</span>
              <input
                type="month"
                value={monthValue}
                onChange={(e) => setMonthValue(e.target.value)}
              />
            </label>
          )}

          {mode === 'custom' && (
            <>
              <label className="field">
                <span>Data inicial</span>
                <input
                  type="date"
                  value={customStart}
                  onChange={(e) => setCustomStart(e.target.value)}
                />
              </label>
              <label className="field">
                <span>Data final</span>
                <input
                  type="date"
                  value={customEnd}
                  onChange={(e) => setCustomEnd(e.target.value)}
                />
              </label>
            </>
          )}

          <div className="productivity-filter-actions">
            <button type="submit" className="btn btn-primary">
              Atualizar report
            </button>
          </div>
        </form>

        {error && <div className="section-error">{error}</div>}
      </section>

      {loading && <div className="section-empty">Carregando report...</div>}

      {!loading && daySummary && (
        <>
          <section className="stat-grid">
            <div className="stat-card stat-card--primary">
              <div className="stat-card-title">Meta do dia</div>
              <div className="stat-card-value">{daySummary.target_points} pts</div>
            </div>
            <div className="stat-card stat-card--positive">
              <div className="stat-card-title">Realizado</div>
              <div className="stat-card-value">{daySummary.realized_points} pts</div>
            </div>
            <div className="stat-card stat-card--warning">
              <div className="stat-card-title">% da meta</div>
              <div className="stat-card-value">{daySummary.target_percentage.toFixed(1)}%</div>
            </div>
            <div className="stat-card stat-card--neutral">
              <div className="stat-card-title">Tarefas</div>
              <div className="stat-card-value">
                {daySummary.completed_task_count}/{daySummary.planned_task_count}
              </div>
              <div className="stat-card-subtitle">{formatDateBR(daySummary.target_date)}</div>
            </div>
          </section>

          {breakdowns && (
            <section className="productivity-grid-2">
              <BreakdownList
                title="Análise por esforço mental"
                items={breakdowns.mental_effort}
                tone="positive"
              />
              <BreakdownList
                title="Análise por tempo"
                items={breakdowns.time}
                tone="primary"
              />
              <BreakdownList
                title="Análise por impacto"
                items={breakdowns.impact}
                tone="positive"
              />
            </section>
          )}
        </>
      )}

      {!loading && report && (
        <>
          <section className="stat-grid">
            <div className="stat-card stat-card--primary">
              <div className="stat-card-title">Meta total</div>
              <div className="stat-card-value">{report.target_points} pts</div>
            </div>
            <div className="stat-card stat-card--positive">
              <div className="stat-card-title">Realizado</div>
              <div className="stat-card-value">{report.realized_points} pts</div>
            </div>
            <div className="stat-card stat-card--warning">
              <div className="stat-card-title">% geral da meta</div>
              <div className="stat-card-value">{report.target_percentage.toFixed(1)}%</div>
            </div>
            <div className="stat-card stat-card--neutral">
              <div className="stat-card-title">Média diária</div>
              <div className="stat-card-value">{report.average_daily_points.toFixed(1)} pts</div>
              <div className="stat-card-subtitle">
                {report.average_daily_target_percentage.toFixed(1)}% da meta
              </div>
            </div>
            <div className="stat-card stat-card--neutral">
              <div className="stat-card-title">Tarefas</div>
              <div className="stat-card-value">{report.total_tasks}</div>
              <div className="stat-card-subtitle">
                {report.completed_tasks} concluídas · {report.pending_tasks} pendentes
              </div>
            </div>
            <div className="stat-card stat-card--neutral">
              <div className="stat-card-title">Melhor dia</div>
              <div className="stat-card-value">
                {report.best_day ? `${report.best_day.realized_points} pts` : '—'}
              </div>
              <div className="stat-card-subtitle">
                {report.best_day ? formatDateBR(report.best_day.target_date) : 'Sem dados'}
              </div>
            </div>
            <div className="stat-card stat-card--neutral">
              <div className="stat-card-title">Pior dia</div>
              <div className="stat-card-value">
                {report.worst_day ? `${report.worst_day.realized_points} pts` : '—'}
              </div>
              <div className="stat-card-subtitle">
                {report.worst_day ? formatDateBR(report.worst_day.target_date) : 'Sem dados'}
              </div>
            </div>
          </section>

          <section className="panel">
            <h3>{report.label}</h3>
            <div className="report-bars">
              {report.daily_rows.map((row) => (
                <div key={row.target_date} className="report-bar-item">
                  <div className="report-bar-head">
                    <span>{formatDateBR(row.target_date)}</span>
                    <strong>
                      {row.realized_points} / {row.target_points} pts
                    </strong>
                  </div>
                  <div className="category-bar">
                    <div
                      className="category-bar-fill"
                      style={{
                        width: `${Math.min(100, row.target_percentage)}%`,
                        backgroundColor: '#2563eb',
                      }}
                    />
                  </div>
                  <div className="report-bar-meta">
                    {row.completed_task_count} concluídas · {row.pending_task_count} pendentes
                  </div>
                </div>
              ))}
            </div>
          </section>

          {breakdowns && (
            <section className="productivity-grid-2">
              <BreakdownList
                title="Análise por esforço mental"
                items={breakdowns.mental_effort}
                tone="positive"
              />
              <BreakdownList
                title="Análise por tempo"
                items={breakdowns.time}
                tone="primary"
              />
              <BreakdownList
                title="Análise por impacto"
                items={breakdowns.impact}
                tone="positive"
              />
            </section>
          )}
        </>
      )}
    </div>
  );
}
