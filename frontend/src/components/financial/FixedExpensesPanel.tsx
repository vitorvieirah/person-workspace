import { useEffect, useState } from 'react';
import {
  createRecurringExpense,
  deactivateRecurringExpense,
  FixedExpenseInstance,
  listFixedExpenses,
  listRecurringExpenses,
  PaymentStatus,
  RecurringExpense,
  setFixedExpenseStatus,
  updateFixedExpense,
  updateRecurringExpense,
} from '../../api/financial';
import { useFinancial } from '../../contexts/FinancialContext';
import { formatDateBR, formatMoney, parseMoneyInput, toISODate } from '../../utils/format';

type RecurringForm = {
  open: boolean;
  editingId: number | null;
  description: string;
  default_amount: string;
  started_at: string;
  ended_at: string;
  notes: string;
  is_active: boolean;
};

type InstanceForm = {
  open: boolean;
  id: number | null;
  amount: string;
  due_date: string;
  notes: string;
};

const INITIAL_RE: RecurringForm = {
  open: false,
  editingId: null,
  description: '',
  default_amount: '',
  started_at: toISODate(new Date()),
  ended_at: '',
  notes: '',
  is_active: true,
};

const INITIAL_INST: InstanceForm = { open: false, id: null, amount: '', due_date: '', notes: '' };

export default function FixedExpensesPanel() {
  const { summary, reload } = useFinancial();
  const [instances, setInstances] = useState<FixedExpenseInstance[]>([]);
  const [recurring, setRecurring] = useState<RecurringExpense[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [reForm, setReForm] = useState<RecurringForm>(INITIAL_RE);
  const [reFormError, setReFormError] = useState<string | null>(null);
  const [instForm, setInstForm] = useState<InstanceForm>(INITIAL_INST);
  const [instFormError, setInstFormError] = useState<string | null>(null);

  const periodId = summary?.period.id;

  async function load() {
    if (!periodId) return;
    setLoading(true);
    setError(null);
    try {
      const [instData, reData] = await Promise.all([
        listFixedExpenses(periodId),
        listRecurringExpenses(true),
      ]);
      setInstances(instData);
      setRecurring(reData);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [periodId]);

  function openNewRE() {
    setReForm({ ...INITIAL_RE, open: true });
    setReFormError(null);
  }

  function openEditRE(r: RecurringExpense) {
    setReForm({
      open: true,
      editingId: r.id,
      description: r.description,
      default_amount: String(r.default_amount),
      started_at: r.started_at.slice(0, 10),
      ended_at: r.ended_at ? r.ended_at.slice(0, 10) : '',
      notes: r.notes || '',
      is_active: r.is_active,
    });
    setReFormError(null);
  }

  async function submitRE(e: React.FormEvent) {
    e.preventDefault();
    setReFormError(null);
    try {
      const payload = {
        description: reForm.description.trim(),
        default_amount: parseMoneyInput(reForm.default_amount),
        started_at: reForm.started_at || toISODate(new Date()),
        ended_at: reForm.ended_at || null,
        notes: reForm.notes.trim() || null,
      };
      if (!payload.description) throw new Error('Descrição obrigatória.');
      if (reForm.editingId) {
        await updateRecurringExpense(reForm.editingId, {
          ...payload,
          is_active: reForm.is_active,
        });
      } else {
        await createRecurringExpense(payload);
      }
      setReForm(INITIAL_RE);
      await load();
      await reload();
    } catch (err) {
      setReFormError(err instanceof Error ? err.message : 'Erro');
    }
  }

  async function handleDeactivateRE(id: number) {
    if (!window.confirm('Desativar esta despesa recorrente? Ela continuará no histórico.')) return;
    try {
      await deactivateRecurringExpense(id);
      await load();
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro');
    }
  }

  function openEditInst(inst: FixedExpenseInstance) {
    setInstForm({
      open: true,
      id: inst.id,
      amount: String(inst.amount),
      due_date: inst.due_date ? inst.due_date.slice(0, 10) : '',
      notes: inst.notes || '',
    });
    setInstFormError(null);
  }

  async function submitInst(e: React.FormEvent) {
    e.preventDefault();
    if (!instForm.id) return;
    setInstFormError(null);
    try {
      const payload = {
        amount: parseMoneyInput(instForm.amount),
        due_date: instForm.due_date || null,
        notes: instForm.notes.trim() || null,
      };
      await updateFixedExpense(instForm.id, payload);
      setInstForm(INITIAL_INST);
      await load();
      await reload();
    } catch (err) {
      setInstFormError(err instanceof Error ? err.message : 'Erro');
    }
  }

  async function togglePaid(inst: FixedExpenseInstance) {
    const next: PaymentStatus = inst.payment_status === 'PAGO' ? 'PENDENTE' : 'PAGO';
    try {
      await setFixedExpenseStatus(inst.id, next);
      await load();
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao atualizar status');
    }
  }

  return (
    <div className="crud-panel stack">
      {/* Recurring expenses master */}
      <section className="panel">
        <div className="crud-toolbar">
          <h3>Despesas Fixas Recorrentes (cadastro mestre)</h3>
          <button type="button" className="btn btn-primary" onClick={openNewRE}>
            + Nova Despesa Recorrente
          </button>
        </div>

        {recurring.length === 0 ? (
          <div className="section-empty">
            Nenhuma despesa recorrente cadastrada. Clique em "Nova Despesa Recorrente" para
            começar.
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Descrição</th>
                <th className="align-right">Valor padrão</th>
                <th>Início</th>
                <th>Fim</th>
                <th>Status</th>
                <th className="align-right">Ações</th>
              </tr>
            </thead>
            <tbody>
              {recurring.map((r) => (
                <tr key={r.id}>
                  <td>{r.description}</td>
                  <td className="align-right">{formatMoney(r.default_amount)}</td>
                  <td>{formatDateBR(r.started_at)}</td>
                  <td>{r.ended_at ? formatDateBR(r.ended_at) : '—'}</td>
                  <td>
                    <span className={`tag tag--${r.is_active ? 'primary' : 'muted'}`}>
                      {r.is_active ? 'Ativa' : 'Inativa'}
                    </span>
                  </td>
                  <td className="align-right actions">
                    <button className="btn btn-small" onClick={() => openEditRE(r)}>
                      Editar
                    </button>
                    {r.is_active && (
                      <button
                        className="btn btn-small btn-danger"
                        onClick={() => handleDeactivateRE(r.id)}
                      >
                        Desativar
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {/* Monthly instances */}
      <section className="panel">
        <div className="crud-toolbar">
          <h3>Despesas Fixas do Mês</h3>
        </div>

        {loading && <div className="section-empty">Carregando...</div>}
        {error && <div className="section-error">{error}</div>}
        {!loading && instances.length === 0 && (
          <div className="section-empty">
            Nenhuma ocorrência para este mês. Cadastre uma despesa recorrente acima.
          </div>
        )}

        {!loading && instances.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Descrição</th>
                <th className="align-right">Valor</th>
                <th>Vencimento</th>
                <th>Status</th>
                <th>Pago em</th>
                <th className="align-right">Ações</th>
              </tr>
            </thead>
            <tbody>
              {instances.map((inst) => (
                <tr key={inst.id}>
                  <td>
                    {inst.description}
                    {!inst.is_active && (
                      <span className="tag tag--muted tag-inline">desativada</span>
                    )}
                  </td>
                  <td className="align-right negative">{formatMoney(inst.amount)}</td>
                  <td>{inst.due_date ? formatDateBR(inst.due_date) : '—'}</td>
                  <td>
                    <button
                      className={`tag-toggle tag-toggle--${inst.payment_status === 'PAGO' ? 'paid' : 'pending'}`}
                      onClick={() => togglePaid(inst)}
                      title="Clique para alternar status"
                    >
                      {inst.payment_status === 'PAGO' ? '✓ Paga' : '⏳ Pendente'}
                    </button>
                  </td>
                  <td>{inst.paid_at ? formatDateBR(inst.paid_at) : '—'}</td>
                  <td className="align-right actions">
                    <button className="btn btn-small" onClick={() => openEditInst(inst)}>
                      Ajustar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {reForm.open && (
        <div className="modal-backdrop" onClick={() => setReForm(INITIAL_RE)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submitRE}>
            <div className="modal-header">
              <h4>
                {reForm.editingId ? 'Editar Despesa Recorrente' : 'Nova Despesa Recorrente'}
              </h4>
            </div>
            <div className="modal-body">
              <label className="field">
                <span>Descrição</span>
                <input
                  type="text"
                  value={reForm.description}
                  onChange={(e) => setReForm({ ...reForm, description: e.target.value })}
                  placeholder="Ex.: Aluguel, Internet..."
                  required
                />
              </label>
              <div className="field-row">
                <label className="field">
                  <span>Valor padrão (R$)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={reForm.default_amount}
                    onChange={(e) => setReForm({ ...reForm, default_amount: e.target.value })}
                    placeholder="0,00"
                  />
                </label>
              </div>
              <div className="field-row">
                <label className="field">
                  <span>Data de início</span>
                  <input
                    type="date"
                    value={reForm.started_at}
                    onChange={(e) => setReForm({ ...reForm, started_at: e.target.value })}
                    required
                  />
                </label>
                <label className="field">
                  <span>Data de fim (opcional)</span>
                  <input
                    type="date"
                    value={reForm.ended_at}
                    onChange={(e) => setReForm({ ...reForm, ended_at: e.target.value })}
                  />
                </label>
              </div>
              {reForm.editingId && (
                <label className="field field-inline">
                  <input
                    type="checkbox"
                    checked={reForm.is_active}
                    onChange={(e) => setReForm({ ...reForm, is_active: e.target.checked })}
                  />
                  <span>Ativa</span>
                </label>
              )}
              <label className="field">
                <span>Observações (opcional)</span>
                <textarea
                  rows={2}
                  value={reForm.notes}
                  onChange={(e) => setReForm({ ...reForm, notes: e.target.value })}
                />
              </label>
              {reFormError && <div className="section-error">{reFormError}</div>}
            </div>
            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setReForm(INITIAL_RE)}
              >
                Cancelar
              </button>
              <button type="submit" className="btn btn-primary">
                Salvar
              </button>
            </div>
          </form>
        </div>
      )}

      {instForm.open && (
        <div className="modal-backdrop" onClick={() => setInstForm(INITIAL_INST)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submitInst}>
            <div className="modal-header">
              <h4>Ajustar despesa fixa do mês</h4>
            </div>
            <div className="modal-body">
              <div className="field-row">
                <label className="field">
                  <span>Valor (R$)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={instForm.amount}
                    onChange={(e) => setInstForm({ ...instForm, amount: e.target.value })}
                    placeholder="0,00"
                  />
                </label>
                <label className="field">
                  <span>Vencimento</span>
                  <input
                    type="date"
                    value={instForm.due_date}
                    onChange={(e) => setInstForm({ ...instForm, due_date: e.target.value })}
                  />
                </label>
              </div>
              <label className="field">
                <span>Observações (opcional)</span>
                <textarea
                  rows={2}
                  value={instForm.notes}
                  onChange={(e) => setInstForm({ ...instForm, notes: e.target.value })}
                />
              </label>
              {instFormError && <div className="section-error">{instFormError}</div>}
            </div>
            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setInstForm(INITIAL_INST)}
              >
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
