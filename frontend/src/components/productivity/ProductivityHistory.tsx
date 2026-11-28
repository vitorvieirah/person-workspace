import { useEffect, useMemo, useState } from 'react';
import {
  getProductivityHistory,
  ProductivityHistoryRow,
} from '../../api/productivity';
import { formatDateBR } from '../../utils/format';

type PresetKey = '7' | '30' | '90' | 'custom';

export default function ProductivityHistory() {
  const [rows, setRows] = useState<ProductivityHistoryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [preset, setPreset] = useState<PresetKey>('30');
  const [limit, setLimit] = useState(30);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const hasCustomRange = useMemo(() => Boolean(startDate && endDate), [startDate, endDate]);

  async function loadHistory(params?: {
    start_date?: string;
    end_date?: string;
    limit?: number;
  }) {
    setLoading(true);
    setError(null);
    try {
      const data = await getProductivityHistory(params);
      setRows(data.rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar histórico');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadHistory({ limit });
  }, []);

  async function applyPreset(nextPreset: PresetKey) {
    setPreset(nextPreset);
    if (nextPreset === 'custom') return;
    const days = Number(nextPreset);
    setLimit(days);
    setStartDate('');
    setEndDate('');
    await loadHistory({ limit: days });
  }

  async function applyCustomFilter(e: React.FormEvent) {
    e.preventDefault();
    if (!hasCustomRange) {
      setError('Informe data inicial e final para o período personalizado.');
      return;
    }
    setPreset('custom');
    await loadHistory({
      start_date: startDate,
      end_date: endDate,
    });
  }

  return (
    <div className="crud-panel stack">
      <section className="panel">
        <div className="crud-toolbar">
          <h3>Histórico de produtividade</h3>
          <div className="crud-toolbar-actions">
            <button
              type="button"
              className={`btn ${preset === '7' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => void applyPreset('7')}
            >
              7 dias
            </button>
            <button
              type="button"
              className={`btn ${preset === '30' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => void applyPreset('30')}
            >
              30 dias
            </button>
            <button
              type="button"
              className={`btn ${preset === '90' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => void applyPreset('90')}
            >
              90 dias
            </button>
          </div>
        </div>

        <form className="productivity-filter-form" onSubmit={applyCustomFilter}>
          <label className="field">
            <span>Data inicial</span>
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </label>
          <label className="field">
            <span>Data final</span>
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </label>
          <div className="productivity-filter-actions">
            <button type="submit" className="btn btn-primary">
              Aplicar período
            </button>
          </div>
        </form>

        {error && <div className="section-error">{error}</div>}
      </section>

      <section className="panel">
        {loading && <div className="section-empty">Carregando histórico...</div>}
        {!loading && rows.length === 0 && (
          <div className="section-empty">Ainda não há dados de produtividade para o período.</div>
        )}

        {!loading && rows.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Data</th>
                <th>Meta</th>
                <th>Realizado</th>
                <th>% da meta</th>
                <th>Planejadas</th>
                <th>Concluídas</th>
                <th>Pendentes</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.target_date}>
                  <td>{formatDateBR(row.target_date)}</td>
                  <td>{row.target_points} pts</td>
                  <td>{row.realized_points} pts</td>
                  <td>{row.target_percentage.toFixed(1)}%</td>
                  <td>{row.planned_task_count}</td>
                  <td>{row.completed_task_count}</td>
                  <td>{row.pending_task_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
