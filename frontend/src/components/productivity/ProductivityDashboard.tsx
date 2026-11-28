import { useEffect, useState } from 'react';
import { getProductivityDashboardToday, ProductivityDashboard as DashboardData } from '../../api/productivity';

function Stat({ title, value, subtitle, tone = 'neutral' }: { title: string; value: string; subtitle?: string; tone?: 'neutral' | 'primary' | 'positive' | 'warning' }) {
  return (
    <div className={`stat-card stat-card--${tone}`}>
      <div className="stat-card-title">{title}</div>
      <div className="stat-card-value">{value}</div>
      {subtitle && <div className="stat-card-subtitle">{subtitle}</div>}
    </div>
  );
}

export default function ProductivityDashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getProductivityDashboardToday()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : 'Erro'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="section-empty">Carregando dashboard...</div>;
  if (error) return <div className="section-error">{error}</div>;
  if (!data) return null;

  return (
    <div className="dashboard">
      <section className="stat-grid">
        <Stat title="Meta de hoje" value={`${data.today.target_points} pts`} tone="primary" />
        <Stat title="Realizado hoje" value={`${data.today.realized_points} pts`} tone="positive" />
        <Stat title="Progresso" value={`${data.today.target_percentage.toFixed(1)}%`} tone="warning" />
        <Stat
          title="Tarefas hoje"
          value={`${data.today.completed_task_count}/${data.today.planned_task_count}`}
          subtitle={`${data.today.pending_task_count} pendentes`}
          tone="neutral"
        />
      </section>

      <section className="panel">
        <h3>Produtividade dos últimos dias</h3>
        <div className="report-bars">
          {data.recent_days.map((row) => (
            <div key={row.target_date} className="report-bar-item">
              <div className="report-bar-head">
                <span>{row.target_date.slice(8, 10)}/{row.target_date.slice(5, 7)}</span>
                <strong>{row.realized_points} / {row.target_points}</strong>
              </div>
              <div className="category-bar">
                <div
                  className="category-bar-fill"
                  style={{ width: `${Math.min(100, row.target_percentage)}%`, backgroundColor: '#2563eb' }}
                />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="productivity-grid-2">
        <div className="panel">
          <h3>Esforço mental</h3>
          <ul className="category-breakdown">
            {data.recent_mental_effort_stats.map((item) => (
              <li key={item.key} className="category-breakdown-item">
                <div className="category-breakdown-head">
                  <span className="category-name">{item.label}</span>
                  <span className="category-amount">{item.realized_points} pts</span>
                </div>
                <div className="category-bar">
                  <div
                    className="category-bar-fill"
                    style={{ width: `${Math.min(100, item.percentage_of_realized_points)}%`, backgroundColor: '#16a34a' }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="panel">
          <h3>Tempo das tarefas</h3>
          <ul className="category-breakdown">
            {data.recent_time_stats.map((item) => (
              <li key={item.key} className="category-breakdown-item">
                <div className="category-breakdown-head">
                  <span className="category-name">{item.label}</span>
                  <span className="category-amount">{item.realized_points} pts</span>
                </div>
                <div className="category-bar">
                  <div
                    className="category-bar-fill"
                    style={{ width: `${Math.min(100, item.percentage_of_realized_points)}%`, backgroundColor: '#ea580c' }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="panel">
          <h3>Impacto das tarefas</h3>
          <ul className="category-breakdown">
            {data.recent_impact_stats.map((item) => (
              <li key={item.key} className="category-breakdown-item">
                <div className="category-breakdown-head">
                  <span className="category-name">{item.label}</span>
                  <span className="category-amount">{item.realized_points} pts</span>
                </div>
                <div className="category-bar">
                  <div
                    className="category-bar-fill"
                    style={{ width: `${Math.min(100, item.percentage_of_realized_points)}%`, backgroundColor: '#16a34a' }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
