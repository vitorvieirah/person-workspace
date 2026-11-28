import { useMemo, useState } from 'react';
import { upsertDailyTarget } from '../../api/productivity';
import { useProductivity } from '../../contexts/ProductivityContext';

function ProgressBar({ percentage }: { percentage: number }) {
  const width = Math.min(100, Math.max(0, percentage));
  return (
    <div className="progress-block">
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${width}%` }} />
      </div>
      <div className="progress-label">{percentage.toFixed(1)}%</div>
    </div>
  );
}

function BreakdownPanel({
  title,
  items,
  color,
}: {
  title: string;
  items: Array<{
    key: string;
    label: string;
    realized_points: number;
    total_points: number;
    percentage_of_realized_points: number;
  }>;
  color: string;
}) {
  return (
    <div className="panel">
      <h3>{title}</h3>
      <ul className="category-breakdown">
        {items.map((item) => (
          <li key={item.key} className="category-breakdown-item">
            <div className="category-breakdown-head">
              <span className="category-name">{item.label}</span>
              <span className="category-amount">
                {item.realized_points} / {item.total_points} pts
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

export default function DayOverview() {
  const { selectedDate, summary, loading, reload } = useProductivity();
  const [editingTarget, setEditingTarget] = useState(false);
  const [targetValue, setTargetValue] = useState('');
  const [targetNotes, setTargetNotes] = useState('');
  const [error, setError] = useState<string | null>(null);

  const canSave = useMemo(() => targetValue.trim() !== '', [targetValue]);

  if (loading && !summary) {
    return <div className="section-empty">Carregando resumo do dia...</div>;
  }
  if (!summary) return null;

  async function submitTarget(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await upsertDailyTarget(selectedDate, {
        target_points: Number(targetValue || 0),
        notes: targetNotes.trim() || null,
      });
      setEditingTarget(false);
      setTargetValue('');
      setTargetNotes('');
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao salvar meta');
    }
  }

  return (
    <div className="dashboard">
      <section className="stat-grid">
        <div className="stat-card stat-card--primary">
          <div className="stat-card-title">Meta do Dia</div>
          <div className="stat-card-value">{summary.target_points} pts</div>
        </div>
        <div className="stat-card stat-card--positive">
          <div className="stat-card-title">Pontos Realizados</div>
          <div className="stat-card-value">{summary.realized_points} pts</div>
        </div>
        <div className="stat-card stat-card--warning">
          <div className="stat-card-title">Percentual da Meta</div>
          <div className="stat-card-value">{summary.target_percentage.toFixed(1)}%</div>
        </div>
        <div className="stat-card stat-card--neutral">
          <div className="stat-card-title">Tarefas</div>
          <div className="stat-card-value">{summary.planned_task_count}</div>
          <div className="stat-card-subtitle">
            Concluídas {summary.completed_task_count} · Pendentes {summary.pending_task_count}
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="crud-toolbar">
          <h3>Resumo do dia</h3>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setEditingTarget(true);
              setTargetValue(String(summary.target_points));
              setTargetNotes('');
            }}
          >
            Definir meta
          </button>
        </div>
        <ProgressBar percentage={summary.target_percentage} />
      </section>

      <section className="productivity-grid-2">
        <BreakdownPanel
          title="Pontuação por esforço mental"
          items={summary.mental_effort_points}
          color="#2563eb"
        />
        <BreakdownPanel
          title="Pontuação por tempo"
          items={summary.time_points}
          color="#ea580c"
        />
        <BreakdownPanel
          title="Pontuação por impacto"
          items={summary.impact_points}
          color="#16a34a"
        />
      </section>

      {editingTarget && (
        <div className="modal-backdrop" onClick={() => setEditingTarget(false)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submitTarget}>
            <div className="modal-header">
              <h4>Meta diária</h4>
            </div>
            <div className="modal-body">
              <label className="field">
                <span>Pontos da meta</span>
                <input
                  type="number"
                  min={0}
                  value={targetValue}
                  onChange={(e) => setTargetValue(e.target.value)}
                />
              </label>
              <label className="field">
                <span>Observações (opcional)</span>
                <textarea
                  rows={2}
                  value={targetNotes}
                  onChange={(e) => setTargetNotes(e.target.value)}
                />
              </label>
              {error && <div className="section-error">{error}</div>}
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-ghost" onClick={() => setEditingTarget(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primary" disabled={!canSave}>
                Salvar meta
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
