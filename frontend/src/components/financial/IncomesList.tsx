import { useEffect, useState } from 'react';
import {
  createIncome,
  deleteIncome,
  IncomeEntry,
  IncomeType,
  listIncomes,
  updateIncome,
} from '../../api/financial';
import { useFinancial } from '../../contexts/FinancialContext';
import { formatDateBR, formatMoney, parseMoneyInput, toISODate } from '../../utils/format';

type FormState = {
  open: boolean;
  editingId: number | null;
  description: string;
  amount: string;
  entry_date: string;
  income_type: IncomeType;
  notes: string;
};

const INITIAL_FORM: FormState = {
  open: false,
  editingId: null,
  description: '',
  amount: '',
  entry_date: toISODate(new Date()),
  income_type: 'VARIAVEL',
  notes: '',
};

export default function IncomesList() {
  const { summary, reload } = useFinancial();
  const [items, setItems] = useState<IncomeEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<FormState>(INITIAL_FORM);
  const [formError, setFormError] = useState<string | null>(null);

  const periodId = summary?.period.id;

  async function loadData() {
    if (!periodId) return;
    setLoading(true);
    setError(null);
    try {
      setItems(await listIncomes(periodId));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [periodId]);

  function openNew() {
    setForm({ ...INITIAL_FORM, open: true, entry_date: toISODate(new Date()) });
    setFormError(null);
  }

  function openEdit(row: IncomeEntry) {
    setForm({
      open: true,
      editingId: row.id,
      description: row.description,
      amount: String(row.amount),
      entry_date: row.entry_date.slice(0, 10),
      income_type: row.income_type,
      notes: row.notes || '',
    });
    setFormError(null);
  }

  function closeForm() {
    setForm(INITIAL_FORM);
    setFormError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!periodId) return;
    setFormError(null);
    try {
      const payload = {
        description: form.description.trim(),
        amount: parseMoneyInput(form.amount),
        entry_date: form.entry_date,
        income_type: form.income_type,
        notes: form.notes.trim() || null,
      };
      if (!payload.description) throw new Error('Descrição obrigatória.');
      if (!payload.entry_date) throw new Error('Data obrigatória.');

      if (form.editingId) {
        await updateIncome(form.editingId, payload);
      } else {
        await createIncome({ period_id: periodId, ...payload });
      }
      closeForm();
      await loadData();
      await reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Erro');
    }
  }

  async function handleDelete(id: number) {
    if (!window.confirm('Excluir esta entrada?')) return;
    try {
      await deleteIncome(id);
      await loadData();
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao excluir');
    }
  }

  return (
    <div className="crud-panel">
      <div className="crud-toolbar">
        <h3>Entradas</h3>
        <button type="button" className="btn btn-primary" onClick={openNew}>
          + Nova Entrada
        </button>
      </div>

      {loading && <div className="section-empty">Carregando...</div>}
      {error && <div className="section-error">{error}</div>}
      {!loading && !error && items.length === 0 && (
        <div className="section-empty">Nenhuma entrada cadastrada neste mês.</div>
      )}

      {!loading && items.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Data</th>
              <th>Descrição</th>
              <th>Tipo</th>
              <th className="align-right">Valor</th>
              <th className="align-right">Ações</th>
            </tr>
          </thead>
          <tbody>
            {items.map((r) => (
              <tr key={r.id}>
                <td>{formatDateBR(r.entry_date)}</td>
                <td>{r.description}</td>
                <td>
                  <span className={`tag tag--${r.income_type === 'FIXA' ? 'primary' : 'muted'}`}>
                    {r.income_type === 'FIXA' ? 'Fixa' : 'Variável'}
                  </span>
                </td>
                <td className="align-right positive">{formatMoney(r.amount)}</td>
                <td className="align-right actions">
                  <button className="btn btn-small" onClick={() => openEdit(r)}>
                    Editar
                  </button>
                  <button className="btn btn-small btn-danger" onClick={() => handleDelete(r.id)}>
                    Excluir
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {form.open && (
        <div className="modal-backdrop" onClick={closeForm}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={handleSubmit}>
            <div className="modal-header">
              <h4>{form.editingId ? 'Editar Entrada' : 'Nova Entrada'}</h4>
            </div>
            <div className="modal-body">
              <label className="field">
                <span>Descrição</span>
                <input
                  type="text"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Ex.: Salário, Freelance..."
                  required
                />
              </label>
              <div className="field-row">
                <label className="field">
                  <span>Valor (R$)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={form.amount}
                    onChange={(e) => setForm({ ...form, amount: e.target.value })}
                    placeholder="0,00"
                  />
                </label>
                <label className="field">
                  <span>Data</span>
                  <input
                    type="date"
                    value={form.entry_date}
                    onChange={(e) => setForm({ ...form, entry_date: e.target.value })}
                    required
                  />
                </label>
              </div>
              <label className="field">
                <span>Tipo</span>
                <select
                  value={form.income_type}
                  onChange={(e) =>
                    setForm({ ...form, income_type: e.target.value as IncomeType })
                  }
                >
                  <option value="FIXA">Fixa</option>
                  <option value="VARIAVEL">Variável</option>
                </select>
              </label>
              <label className="field">
                <span>Observações (opcional)</span>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                />
              </label>
              {formError && <div className="section-error">{formError}</div>}
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-ghost" onClick={closeForm}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primary">
                Salvar
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
