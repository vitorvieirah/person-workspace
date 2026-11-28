import { useEffect, useState } from 'react';
import {
  createCategory,
  createVariableExpense,
  deactivateCategory,
  deleteVariableExpense,
  ExpenseCategory,
  listCategories,
  listVariableExpenses,
  updateCategory,
  updateVariableExpense,
  VariableExpense,
} from '../../api/financial';
import { useFinancial } from '../../contexts/FinancialContext';
import { formatDateBR, formatMoney, parseMoneyInput, toISODate } from '../../utils/format';

type FormState = {
  open: boolean;
  editingId: number | null;
  description: string;
  amount: string;
  expense_date: string;
  category_id: number | '';
  notes: string;
};

const INITIAL_FORM: FormState = {
  open: false,
  editingId: null,
  description: '',
  amount: '',
  expense_date: toISODate(new Date()),
  category_id: '',
  notes: '',
};

type CategoryFormState = {
  open: boolean;
  editingId: number | null;
  name: string;
  color: string;
};

const INITIAL_CAT_FORM: CategoryFormState = {
  open: false,
  editingId: null,
  name: '',
  color: '#6b7280',
};

export default function VariableExpensesList() {
  const { summary, reload } = useFinancial();
  const [items, setItems] = useState<VariableExpense[]>([]);
  const [categories, setCategories] = useState<ExpenseCategory[]>([]);
  const [allCategories, setAllCategories] = useState<ExpenseCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<FormState>(INITIAL_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [catForm, setCatForm] = useState<CategoryFormState>(INITIAL_CAT_FORM);
  const [catFormError, setCatFormError] = useState<string | null>(null);

  const periodId = summary?.period.id;

  async function load() {
    if (!periodId) return;
    setLoading(true);
    setError(null);
    try {
      const [itemsData, catsActive, catsAll] = await Promise.all([
        listVariableExpenses(periodId),
        listCategories(true),
        listCategories(false),
      ]);
      setItems(itemsData);
      setCategories(catsActive);
      setAllCategories(catsAll);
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

  function openNew() {
    setForm({
      ...INITIAL_FORM,
      open: true,
      category_id: categories[0]?.id ?? '',
      expense_date: toISODate(new Date()),
    });
    setFormError(null);
  }

  function openEdit(r: VariableExpense) {
    setForm({
      open: true,
      editingId: r.id,
      description: r.description,
      amount: String(r.amount),
      expense_date: r.expense_date.slice(0, 10),
      category_id: r.category_id,
      notes: r.notes || '',
    });
    setFormError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!periodId) return;
    setFormError(null);
    try {
      if (!form.description.trim()) throw new Error('Descrição obrigatória.');
      if (!form.expense_date) throw new Error('Data obrigatória.');
      if (!form.category_id) throw new Error('Categoria obrigatória.');

      const payload = {
        description: form.description.trim(),
        amount: parseMoneyInput(form.amount),
        expense_date: form.expense_date,
        category_id: Number(form.category_id),
        notes: form.notes.trim() || null,
      };

      if (form.editingId) {
        await updateVariableExpense(form.editingId, payload);
      } else {
        await createVariableExpense({ period_id: periodId, ...payload });
      }
      setForm(INITIAL_FORM);
      await load();
      await reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Erro');
    }
  }

  async function handleDelete(id: number) {
    if (!window.confirm('Excluir este gasto?')) return;
    try {
      await deleteVariableExpense(id);
      await load();
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao excluir');
    }
  }

  function catName(cid: number): { name: string; color: string | null } {
    const c = allCategories.find((x) => x.id === cid);
    return { name: c?.name ?? '—', color: c?.color ?? null };
  }

  function openCatNew() {
    setCatForm({ ...INITIAL_CAT_FORM, open: true });
    setCatFormError(null);
  }

  function openCatEdit(c: ExpenseCategory) {
    setCatForm({
      open: true,
      editingId: c.id,
      name: c.name,
      color: c.color || '#6b7280',
    });
    setCatFormError(null);
  }

  async function handleCatSubmit(e: React.FormEvent) {
    e.preventDefault();
    setCatFormError(null);
    try {
      if (!catForm.name.trim()) throw new Error('Nome da categoria obrigatório.');
      if (catForm.color && !/^#[0-9a-fA-F]{3,7}$/.test(catForm.color))
        throw new Error('Cor inválida. Use formato hex (#RRGGBB).');

      const payload = {
        name: catForm.name.trim(),
        color: catForm.color || null,
      };
      if (catForm.editingId) {
        await updateCategory(catForm.editingId, payload);
      } else {
        await createCategory(payload);
      }
      setCatForm(INITIAL_CAT_FORM);
      await load();
    } catch (err) {
      setCatFormError(err instanceof Error ? err.message : 'Erro');
    }
  }

  async function handleCatDelete(c: ExpenseCategory) {
    const msg = c.is_active
      ? `Desativar categoria "${c.name}"?\nEla continuara visivel em gastos ja lancados mas nao aparecera mais em novos lancamentos.`
      : `Categoria "${c.name}" ja esta inativa. Remover/desativar definitivamente?`;
    if (!window.confirm(msg)) return;
    try {
      await deactivateCategory(c.id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao desativar categoria');
    }
  }

  return (
    <div className="crud-panel">
      <div className="crud-toolbar">
        <h3>Saídas Variáveis</h3>
        <div className="crud-toolbar-actions">
          <button type="button" className="btn btn-ghost" onClick={openCatNew}>
            Gerenciar categorias
          </button>
          <button type="button" className="btn btn-primary" onClick={openNew}>
            + Novo Gasto
          </button>
        </div>
      </div>

      {loading && <div className="section-empty">Carregando...</div>}
      {error && <div className="section-error">{error}</div>}
      {!loading && !error && items.length === 0 && (
        <div className="section-empty">Nenhum gasto variável neste mês.</div>
      )}

      {!loading && items.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Data</th>
              <th>Descrição</th>
              <th>Categoria</th>
              <th className="align-right">Valor</th>
              <th className="align-right">Ações</th>
            </tr>
          </thead>
          <tbody>
            {items.map((r) => {
              const cat = catName(r.category_id);
              return (
                <tr key={r.id}>
                  <td>{formatDateBR(r.expense_date)}</td>
                  <td>{r.description}</td>
                  <td>
                    <span
                      className="category-chip"
                      style={{ backgroundColor: cat.color || '#94a3b8' }}
                    >
                      {cat.name}
                    </span>
                  </td>
                  <td className="align-right negative">{formatMoney(r.amount)}</td>
                  <td className="align-right actions">
                    <button className="btn btn-small" onClick={() => openEdit(r)}>
                      Editar
                    </button>
                    <button
                      className="btn btn-small btn-danger"
                      onClick={() => handleDelete(r.id)}
                    >
                      Excluir
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      {form.open && (
        <div className="modal-backdrop" onClick={() => setForm(INITIAL_FORM)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={handleSubmit}>
            <div className="modal-header">
              <h4>{form.editingId ? 'Editar Gasto' : 'Novo Gasto Variável'}</h4>
            </div>
            <div className="modal-body">
              <label className="field">
                <span>Descrição</span>
                <input
                  type="text"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Ex.: Supermercado, Cinema..."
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
                    value={form.expense_date}
                    onChange={(e) => setForm({ ...form, expense_date: e.target.value })}
                    required
                  />
                </label>
              </div>
              <label className="field">
                <span>Categoria</span>
                <div className="field-inline">
                  <select
                    value={String(form.category_id)}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        category_id: e.target.value === '' ? '' : Number(e.target.value),
                      })
                    }
                    required
                    style={{ flex: 1 }}
                  >
                    <option value="">Selecione...</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  <button type="button" className="btn btn-small" onClick={openCatNew}>
                    + Categoria
                  </button>
                </div>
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
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setForm(INITIAL_FORM)}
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

      {catForm.open && (
        <div className="modal-backdrop" onClick={() => setCatForm(INITIAL_CAT_FORM)}>
          <div className="modal wide" onClick={(e) => e.stopPropagation()}>
            <form onSubmit={handleCatSubmit}>
              <div className="modal-header">
                <h4>Gerenciar Categorias</h4>
              </div>
              <div className="modal-body">
                <div className="field-row">
                  <label className="field">
                    <span>Nome da categoria</span>
                    <input
                      type="text"
                      value={catForm.name}
                      onChange={(e) => setCatForm({ ...catForm, name: e.target.value })}
                      placeholder="Ex.: Pets, Viagem, Assinaturas..."
                      autoFocus
                    />
                  </label>
                  <label className="field">
                    <span>Cor</span>
                    <div className="field-inline">
                      <input
                        type="color"
                        value={catForm.color || '#6b7280'}
                        onChange={(e) => setCatForm({ ...catForm, color: e.target.value })}
                        style={{ width: 48, height: 38, border: 'none', padding: 0, cursor: 'pointer' }}
                      />
                      <input
                        type="text"
                        value={catForm.color}
                        onChange={(e) => setCatForm({ ...catForm, color: e.target.value })}
                        placeholder="#RRGGBB"
                        maxLength={7}
                      />
                    </div>
                  </label>
                </div>
                <div style={{ display: 'flex', gap: 8, marginTop: 4, marginBottom: 16 }}>
                  <button type="submit" className="btn btn-primary btn-small">
                    {catForm.editingId ? 'Salvar edição' : 'Cadastrar categoria'}
                  </button>
                  {catForm.editingId && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-small"
                      onClick={() => setCatForm({ ...INITIAL_CAT_FORM, open: true })}
                    >
                      Cancelar edição
                    </button>
                  )}
                </div>
                {catFormError && <div className="section-error">{catFormError}</div>}

                <h5 style={{ marginBottom: 8 }}>
                  Todas ({allCategories.length})
                </h5>
                {allCategories.length === 0 ? (
                  <div className="section-empty">Nenhuma categoria cadastrada.</div>
                ) : (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th style={{ width: 36 }}></th>
                        <th>Nome</th>
                        <th style={{ width: 90 }}>Status</th>
                        <th className="align-right" style={{ width: 160 }}>Ações</th>
                      </tr>
                    </thead>
                    <tbody>
                      {allCategories.map((c) => (
                        <tr key={c.id} style={{ opacity: c.is_active ? 1 : 0.5 }}>
                          <td>
                            <span
                              className="category-chip"
                              style={{ backgroundColor: c.color || '#94a3b8', display: 'inline-block' }}
                            >
                              &nbsp;&nbsp;
                            </span>
                          </td>
                          <td>
                            <strong>{c.name}</strong>
                          </td>
                          <td>
                            <span className={`badge ${c.is_active ? 'badge-success' : 'badge-muted'}`}>
                              {c.is_active ? 'Ativa' : 'Inativa'}
                            </span>
                          </td>
                          <td className="align-right actions">
                            <button className="btn btn-small" onClick={() => openCatEdit(c)}>
                              Editar
                            </button>
                            <button
                              className="btn btn-small btn-danger"
                              onClick={() => handleCatDelete(c)}
                            >
                              {c.is_active ? 'Desativar' : 'Remover'}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => setCatForm(INITIAL_CAT_FORM)}
                >
                  Fechar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
