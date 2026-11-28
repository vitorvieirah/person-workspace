import { useFinancial } from '../../contexts/FinancialContext';
import { formatMonthYear } from '../../utils/format';

export default function MonthSelector() {
  const { periodYear, periodMonth, prevMonth, nextMonth, loading, goToMonth } = useFinancial();

  function openMonthPicker() {
    const input = window.prompt(
      'Informe o mês e ano no formato MM/AAAA',
      `${String(periodMonth).padStart(2, '0')}/${periodYear}`,
    );
    if (!input) return;
    const m = /^(\d{1,2})[/\-](\d{4})$/.exec(input.trim());
    if (!m) {
      window.alert('Formato inválido. Use MM/AAAA.');
      return;
    }
    const month = Number(m[1]);
    const year = Number(m[2]);
    if (month < 1 || month > 12 || year < 2000 || year > 2100) {
      window.alert('Mês ou ano inválido.');
      return;
    }
    void goToMonth(year, month);
  }

  return (
    <div className="month-selector">
      <button
        type="button"
        className="btn btn-ghost btn-icon"
        onClick={() => void prevMonth()}
        disabled={loading}
        aria-label="Mês anterior"
      >
        ‹
      </button>
      <button
        type="button"
        className="month-selector-label"
        onClick={openMonthPicker}
        title="Clique para selecionar mês/ano"
      >
        <strong>{formatMonthYear(periodYear, periodMonth)}</strong>
        <span className="month-selector-hint">clique para mudar</span>
      </button>
      <button
        type="button"
        className="btn btn-ghost btn-icon"
        onClick={() => void nextMonth()}
        disabled={loading}
        aria-label="Próximo mês"
      >
        ›
      </button>
    </div>
  );
}
