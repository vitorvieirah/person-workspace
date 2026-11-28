import { useEffect, useMemo, useState } from 'react';
import {
  completeProductivityTask,
  createProductivityTask,
  deleteProductivityTask,
  getTaskPointsPreview,
  ProductivityTask,
  reopenProductivityTask,
  TaskScore,
  TaskWeekday,
  updateProductivityTask,
} from '../../api/productivity';
import { useProductivity } from '../../contexts/ProductivityContext';
import { formatDateBR } from '../../utils/format';

const SCORES: TaskScore[] = ['Baixo', 'Médio', 'Alto'];
const WEEKDAYS: TaskWeekday[] = [
  'Segunda',
  'Terça',
  'Quarta',
  'Quinta',
  'Sexta',
  'Sábado',
  'Domingo',
];

type FormState = {
  open: boolean;
  editingId: number | null;
  title: string;
  weekday: TaskWeekday;
  start_date: string;
  mental_effort: TaskScore;
  time_requirement: TaskScore;
  impact: TaskScore;
  notes: string;
};

const INITIAL_FORM: FormState = {
  open: false,
  editingId: null,
  title: '',
  weekday: 'Segunda',
  start_date: '',
  mental_effort: 'Médio',
  time_requirement: 'Médio',
  impact: 'Médio',
  notes: '',
};

function MetricTag({ label, value }: { label: string; value: string }) {
  return (
    <span className="productivity-metric-tag">
      <strong>{label}:</strong> {value}
    </span>
  );
}

export default function TaskBoard() {
  const { selectedDate, tasks, loading, reload, dateLabel } = useProductivity();
  const [form, setForm] = useState<FormState>({ ...INITIAL_FORM, start_date: selectedDate });
  const [formError, setFormError] = useState<string | null>(null);
  const [pointsPreview, setPointsPreview] = useState(6);

  const canSave = useMemo(() => form.title.trim() !== '', [form.title]);

  useEffect(() => {
    if (!form.open) return;
    void getTaskPointsPreview({
      mental_effort: form.mental_effort,
      time_requirement: form.time_requirement,
      impact: form.impact,
    })
      .then((data) => setPointsPreview(data.points))
      .catch(() => setPointsPreview(6));
  }, [form.impact, form.mental_effort, form.open, form.time_requirement]);

  function openNew() {
    setForm({
      ...INITIAL_FORM,
      open: true,
      start_date: selectedDate,
    });
    setPointsPreview(6);
    setFormError(null);
  }

  function openEdit(task: ProductivityTask) {
    setForm({
      open: true,
      editingId: task.id,
      title: task.title,
      weekday: task.weekday,
      start_date: task.start_date,
      mental_effort: task.mental_effort,
      time_requirement: task.time_requirement,
      impact: task.impact,
      notes: task.notes || '',
    });
    setPointsPreview(task.points);
    setFormError(null);
  }

  function closeForm() {
    setForm({ ...INITIAL_FORM, start_date: selectedDate });
    setFormError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    try {
      const payload = {
        title: form.title.trim(),
        weekday: form.weekday,
        start_date: form.start_date || selectedDate,
        mental_effort: form.mental_effort,
        time_requirement: form.time_requirement,
        impact: form.impact,
        notes: form.notes.trim() || null,
      };
      if (!payload.title) throw new Error('Título obrigatório.');
      if (form.editingId) {
        await updateProductivityTask(form.editingId, payload);
      } else {
        await createProductivityTask({
          ...payload,
          classification: 'Importante',
        });
      }
      closeForm();
      await reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Erro ao salvar tarefa');
    }
  }

  async function handleToggle(task: ProductivityTask) {
    try {
      if (task.status === 'Concluída') {
        await reopenProductivityTask(task.id, selectedDate);
      } else {
        await completeProductivityTask(task.id, selectedDate);
      }
      await reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Erro ao alterar status');
    }
  }

  async function handleDelete(task: ProductivityTask) {
    if (!window.confirm(`Remover a recorrência semanal da tarefa "${task.title}"?`)) return;
    try {
      await deleteProductivityTask(task.id);
      await reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Erro ao excluir tarefa');
    }
  }

  return (
    <div className="crud-panel">
      <div className="crud-toolbar">
        <div>
          <h3>Tarefas recorrentes do dia</h3>
          <div className="productivity-panel-caption">
            Exibindo as tarefas programadas para <strong>{dateLabel}</strong>.
          </div>
        </div>
        <button type="button" className="btn btn-primary" onClick={openNew}>
          + Nova tarefa semanal
        </button>
      </div>

      {formError && <div className="section-error">{formError}</div>}
      {loading && <div className="section-empty">Carregando tarefas...</div>}
      {!loading && tasks.length === 0 && (
        <div className="section-empty">Nenhuma tarefa recorrente programada para este dia.</div>
      )}

      {!loading && tasks.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Tarefa</th>
              <th>Fatores</th>
              <th>Pontos</th>
              <th>Status</th>
              <th>Conclusão</th>
              <th className="align-right">Ações</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={`${task.id}-${task.occurrence_date}`}>
                <td>
                  <div>{task.title}</div>
                  <div className="productivity-task-subline">
                    Toda <strong>{task.weekday}</strong>
                  </div>
                </td>
                <td>
                  <div className="productivity-metric-list">
                    <MetricTag label="Mental" value={task.mental_effort} />
                    <MetricTag label="Tempo" value={task.time_requirement} />
                    <MetricTag label="Impacto" value={task.impact} />
                  </div>
                </td>
                <td>{task.points}</td>
                <td>
                  <button
                    type="button"
                    className={`tag-toggle tag-toggle--${
                      task.status === 'Concluída' ? 'paid' : 'pending'
                    }`}
                    onClick={() => void handleToggle(task)}
                  >
                    {task.status || 'Pendente'}
                  </button>
                </td>
                <td>{task.completed_at ? formatDateBR(task.completed_at) : '—'}</td>
                <td className="align-right actions">
                  <button type="button" className="btn btn-small" onClick={() => openEdit(task)}>
                    Editar
                  </button>
                  <button
                    type="button"
                    className="btn btn-small btn-danger"
                    onClick={() => void handleDelete(task)}
                  >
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
              <h4>{form.editingId ? 'Editar tarefa semanal' : 'Nova tarefa semanal'}</h4>
            </div>
            <div className="modal-body">
              <label className="field">
                <span>Título</span>
                <input
                  type="text"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="Ex.: revisar planejamento, estudar, organizar..."
                />
              </label>

              <div className="field-row">
                <label className="field">
                  <span>Dia da semana</span>
                  <select
                    value={form.weekday}
                    onChange={(e) => setForm({ ...form, weekday: e.target.value as TaskWeekday })}
                  >
                    {WEEKDAYS.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="field-row">
                <label className="field">
                  <span>Esforço mental</span>
                  <select
                    value={form.mental_effort}
                    onChange={(e) => setForm({ ...form, mental_effort: e.target.value as TaskScore })}
                  >
                    {SCORES.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Tempo</span>
                  <select
                    value={form.time_requirement}
                    onChange={(e) =>
                      setForm({ ...form, time_requirement: e.target.value as TaskScore })
                    }
                  >
                    {SCORES.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="field-row">
                <label className="field">
                  <span>Impacto</span>
                  <select
                    value={form.impact}
                    onChange={(e) => setForm({ ...form, impact: e.target.value as TaskScore })}
                  >
                    {SCORES.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Pontuação total</span>
                  <input type="text" value={`${pointsPreview} ponto(s)`} disabled />
                </label>
              </div>

              <label className="field">
                <span>Repetição</span>
                <input type="text" value={`Toda ${form.weekday}, a partir de ${formatDateBR(form.start_date)}`} disabled />
              </label>

              <label className="field">
                <span>Observações (opcional)</span>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                />
              </label>
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-ghost" onClick={closeForm}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primary" disabled={!canSave}>
                Salvar
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
