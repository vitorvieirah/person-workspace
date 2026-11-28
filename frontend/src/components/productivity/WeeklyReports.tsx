import { useEffect, useMemo, useState } from 'react';
import {
  finalizeWeeklyReport,
  getWeeklyReport,
  listWeeklyReports,
  type WeeklyReportDetail,
  type WeeklyReportListItem,
  type WeeklyReportMood,
  updateWeeklyReport,
} from '../../api/weeklyReports';
import { formatDateBR, formatMoney } from '../../utils/format';

type DetailTab = 'sentiment' | 'productivity' | 'financial' | 'diet' | 'summary';

const DETAIL_TABS: { key: DetailTab; label: string }[] = [
  { key: 'sentiment', label: 'Sentimento' },
  { key: 'productivity', label: 'Produtividade' },
  { key: 'financial', label: 'Financeiro' },
  { key: 'diet', label: 'Dieta' },
  { key: 'summary', label: 'Resumo geral' },
];

const MOOD_OPTIONS: { value: WeeklyReportMood; emoji: string; label: string }[] = [
  { value: 'very_bad', emoji: '😞', label: 'Muito ruim' },
  { value: 'bad', emoji: '😕', label: 'Ruim' },
  { value: 'neutral', emoji: '😐', label: 'Neutro' },
  { value: 'good', emoji: '🙂', label: 'Bom' },
  { value: 'great', emoji: '😄', label: 'Ótimo' },
];

function statusBadgeClass(status: WeeklyReportListItem['status']) {
  return status === 'Finalizado' ? 'badge badge-success' : 'badge badge-warning';
}

function formatWeekRange(startDate: string, endDate: string) {
  return `${formatDateBR(startDate)} -> ${formatDateBR(endDate)}`;
}

export default function WeeklyReports() {
  const [reports, setReports] = useState<WeeklyReportListItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<WeeklyReportDetail | null>(null);
  const [detailTab, setDetailTab] = useState<DetailTab>('sentiment');
  const [mood, setMood] = useState<WeeklyReportMood | null>(null);
  const [generalSummary, setGeneralSummary] = useState('');
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedReport = useMemo(
    () => reports.find((item) => item.id === selectedId) ?? null,
    [reports, selectedId],
  );

  async function loadReports(preferredId?: number | null) {
    setLoadingList(true);
    setError(null);
    try {
      const data = await listWeeklyReports();
      setReports(data);
      const nextSelected =
        (preferredId && data.some((item) => item.id === preferredId) && preferredId) ||
        (selectedId && data.some((item) => item.id === selectedId) && selectedId) ||
        data.find((item) => item.status === 'Pendente de finalização')?.id ||
        data[0]?.id ||
        null;
      setSelectedId(nextSelected);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar relatórios semanais');
    } finally {
      setLoadingList(false);
    }
  }

  async function loadDetail(reportId: number) {
    setLoadingDetail(true);
    setError(null);
    try {
      const data = await getWeeklyReport(reportId);
      setDetail(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar relatório semanal');
    } finally {
      setLoadingDetail(false);
    }
  }

  useEffect(() => {
    void loadReports();
  }, []);

  useEffect(() => {
    if (selectedId) {
      void loadDetail(selectedId);
      return;
    }
    setDetail(null);
  }, [selectedId]);

  useEffect(() => {
    if (!detail) {
      setMood(null);
      setGeneralSummary('');
      return;
    }
    setMood(detail.mood);
    setGeneralSummary(detail.general_summary ?? '');
  }, [detail]);

  async function handleSaveSubjective() {
    if (!detail) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await updateWeeklyReport(detail.id, {
        mood,
        general_summary: generalSummary,
      });
      setDetail(updated);
      await loadReports(detail.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao salvar relatório');
    } finally {
      setSaving(false);
    }
  }

  async function handleFinalize() {
    if (!detail) return;
    setSaving(true);
    setError(null);
    try {
      const finalized = await finalizeWeeklyReport(detail.id, {
        mood,
        general_summary: generalSummary,
      });
      setDetail(finalized);
      await loadReports(detail.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao finalizar relatório');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="weekly-reports-layout">
      <section className="panel weekly-reports-list-panel">
        <div className="crud-toolbar">
          <div>
            <h3>Relatórios</h3>
            <div className="productivity-panel-caption">
              Fechamento semanal pessoal com sentimento, produtividade, financeiro e dieta.
            </div>
          </div>
        </div>

        {loadingList && <div className="section-empty">Carregando relatórios semanais...</div>}
        {!loadingList && reports.length === 0 && (
          <div className="section-empty">Nenhum relatório semanal disponível ainda.</div>
        )}

        {!loadingList && reports.length > 0 && (
          <div className="weekly-report-list">
            {reports.map((report) => (
              <button
                key={report.id}
                type="button"
                className={`weekly-report-card ${selectedId === report.id ? 'weekly-report-card--active' : ''}`}
                onClick={() => setSelectedId(report.id)}
              >
                <div className="weekly-report-card-head">
                  <strong>{formatWeekRange(report.week_start_date, report.week_end_date)}</strong>
                  <span className={statusBadgeClass(report.status)}>{report.status}</span>
                </div>
                <div className="weekly-report-card-meta">
                  <span>Criado em {formatDateBR(report.created_at)}</span>
                  <span>
                    {report.finalized_at
                      ? `Finalizado em ${formatDateBR(report.finalized_at)}`
                      : 'Aguardando finalização'}
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}
      </section>

      <section className="panel weekly-report-detail-panel">
        {!selectedReport && !loadingDetail && (
          <div className="section-empty">Selecione um relatório semanal para visualizar o fechamento.</div>
        )}

        {loadingDetail && <div className="section-empty">Carregando fechamento semanal...</div>}

        {error && <div className="section-error">{error}</div>}

        {detail && !loadingDetail && (
          <div className="weekly-report-detail">
            <div className="weekly-report-detail-head">
              <div>
                <h3>{formatWeekRange(detail.week_start_date, detail.week_end_date)}</h3>
                <div className="weekly-report-detail-meta">
                  <span className={statusBadgeClass(detail.status)}>{detail.status}</span>
                  <span>Criado em {formatDateBR(detail.created_at)}</span>
                  {detail.finalized_at && <span>Finalizado em {formatDateBR(detail.finalized_at)}</span>}
                </div>
                <div className="productivity-panel-caption">
                  {detail.uses_snapshot
                    ? 'Fechamento congelado no momento da finalização.'
                    : 'Dados automáticos ainda refletem os módulos atuais até a finalização.'}
                </div>
              </div>

              {!detail.is_read_only && (
                <div className="weekly-report-actions">
                  <button
                    type="button"
                    className="btn btn-ghost"
                    disabled={saving}
                    onClick={() => void handleSaveSubjective()}
                  >
                    Salvar
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={saving}
                    onClick={() => void handleFinalize()}
                  >
                    Finalizar relatório
                  </button>
                </div>
              )}
            </div>

            <nav className="financial-tabs" role="tablist">
              {DETAIL_TABS.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  role="tab"
                  aria-selected={detailTab === item.key}
                  className={`financial-tab ${detailTab === item.key ? 'financial-tab--active' : ''}`}
                  onClick={() => setDetailTab(item.key)}
                >
                  {item.label}
                </button>
              ))}
            </nav>

            {detailTab === 'sentiment' && (
              <div className="weekly-report-section stack">
                <section className="panel">
                  <h3>Sentimento da semana</h3>
                  <div className="weekly-report-mood-grid">
                    {MOOD_OPTIONS.map((option) => (
                      <button
                        key={option.value}
                        type="button"
                        className={`weekly-report-mood-option ${mood === option.value ? 'weekly-report-mood-option--active' : ''}`}
                        disabled={detail.is_read_only}
                        onClick={() => setMood(option.value)}
                      >
                        <span className="weekly-report-mood-emoji">{option.emoji}</span>
                        <span>{option.label}</span>
                      </button>
                    ))}
                  </div>
                </section>
              </div>
            )}

            {detailTab === 'productivity' && (
              <div className="weekly-report-section stack">
                <section className="stat-grid">
                  <div className="stat-card stat-card--primary">
                    <div className="stat-card-title">Meta da semana</div>
                    <div className="stat-card-value">{detail.productivity.target_points} pts</div>
                  </div>
                  <div className="stat-card stat-card--positive">
                    <div className="stat-card-title">Pontuação da semana</div>
                    <div className="stat-card-value">{detail.productivity.realized_points} pts</div>
                  </div>
                  <div className="stat-card stat-card--warning">
                    <div className="stat-card-title">Percentual atingido</div>
                    <div className="stat-card-value">{detail.productivity.target_percentage.toFixed(1)}%</div>
                  </div>
                </section>

                <section className="panel">
                  <h3>Detalhamento dia a dia</h3>
                  <div className="report-bars">
                    {detail.productivity.daily_rows.map((row) => (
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
              </div>
            )}

            {detailTab === 'financial' && (
              <div className="weekly-report-section stack">
                <section className="stat-grid">
                  <div className="stat-card stat-card--negative">
                    <div className="stat-card-title">Total gasto</div>
                    <div className="stat-card-value">{formatMoney(detail.financial.total_spent)}</div>
                  </div>
                  <div className="stat-card stat-card--neutral">
                    <div className="stat-card-title">Quantidade de gastos</div>
                    <div className="stat-card-value">{detail.financial.expense_count}</div>
                  </div>
                </section>

                <section className="weekly-report-financial-grid">
                  <div className="panel">
                    <h3>Gastos individuais</h3>
                    {detail.financial.expenses.length === 0 ? (
                      <div className="section-empty">Nenhum gasto encontrado nessa semana.</div>
                    ) : (
                      <div className="table-scroll">
                        <table className="data-table weekly-report-expenses-table">
                          <thead>
                            <tr>
                              <th>Data</th>
                              <th>Tipo</th>
                              <th>Descrição</th>
                              <th>Categoria</th>
                              <th>Valor</th>
                            </tr>
                          </thead>
                          <tbody>
                            {detail.financial.expenses.map((expense, index) => (
                              <tr key={`${expense.event_date}-${expense.description}-${index}`}>
                                <td>{formatDateBR(expense.event_date)}</td>
                                <td>{expense.source_type}</td>
                                <td>{expense.description}</td>
                                <td>{expense.category_name ?? '—'}</td>
                                <td>{formatMoney(expense.amount)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>

                  <div className="panel">
                    <h3>Distribuição por categoria</h3>
                    {detail.financial.category_breakdown.length === 0 ? (
                      <div className="section-empty">Nenhum gasto categorizado nessa semana.</div>
                    ) : (
                      <ul className="category-breakdown">
                        {detail.financial.category_breakdown.map((item) => (
                          <li key={item.category_name} className="category-breakdown-item">
                            <div className="category-breakdown-head">
                              <span className="category-name">{item.category_name}</span>
                              <span className="category-amount">{formatMoney(item.amount)}</span>
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </section>
              </div>
            )}

            {detailTab === 'diet' && (
              <div className="weekly-report-section stack">
                <section className="stat-grid">
                  <div className="stat-card stat-card--positive">
                    <div className="stat-card-title">Dias cumpridos</div>
                    <div className="stat-card-value">{detail.diet.completed_days}/7</div>
                  </div>
                  <div className="stat-card stat-card--negative">
                    <div className="stat-card-title">Dias não cumpridos</div>
                    <div className="stat-card-value">{detail.diet.missed_days}/7</div>
                  </div>
                  <div className="stat-card stat-card--warning">
                    <div className="stat-card-title">Aproveitamento</div>
                    <div className="stat-card-value">{detail.diet.completion_percentage.toFixed(1)}%</div>
                  </div>
                </section>

                <section className="panel">
                  <h3>Dieta por dia</h3>
                  <div className="weekly-report-diet-grid">
                    {detail.diet.days.map((day) => (
                      <div
                        key={day.target_date}
                        className={`weekly-report-diet-day ${day.completed ? 'weekly-report-diet-day--done' : 'weekly-report-diet-day--missed'}`}
                      >
                        <strong>{day.weekday_label}</strong>
                        <span>{formatDateBR(day.target_date)}</span>
                        <span className="weekly-report-diet-icon">{day.completed ? '🟢' : '🔴'}</span>
                      </div>
                    ))}
                  </div>
                  <div className="productivity-panel-caption">
                    Baseado na tarefa com nome exato <strong>Fazer a dieta</strong>.
                  </div>
                </section>
              </div>
            )}

            {detailTab === 'summary' && (
              <div className="weekly-report-section stack">
                <section className="panel">
                  <h3>Resumo geral da semana</h3>
                  <label className="field">
                    <span>Reflexão pessoal</span>
                    <textarea
                      rows={10}
                      value={generalSummary}
                      disabled={detail.is_read_only}
                      onChange={(e) => setGeneralSummary(e.target.value)}
                      placeholder="Escreva como foi sua semana, o que funcionou bem, dificuldades, aprendizados e o que quer melhorar."
                    />
                  </label>
                </section>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
