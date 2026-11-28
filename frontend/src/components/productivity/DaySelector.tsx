import { useEffect, useState } from 'react';
import { useProductivity } from '../../contexts/ProductivityContext';

export default function DaySelector() {
  const { selectedDate, dateLabel, prevDay, nextDay, goToday, setSelectedDate } = useProductivity();
  const [inputDate, setInputDate] = useState(selectedDate);

  useEffect(() => {
    setInputDate(selectedDate);
  }, [selectedDate]);

  async function applySelectedDate(e?: React.FormEvent) {
    e?.preventDefault();
    if (!inputDate) return;
    await setSelectedDate(inputDate);
  }

  return (
    <form className="productivity-day-selector" onSubmit={(e) => void applySelectedDate(e)}>
      <button type="button" className="btn btn-ghost" onClick={() => void prevDay()}>
        Ontem
      </button>
      <div className="productivity-day-selector-main">
        <strong>{dateLabel}</strong>
        <input
          type="date"
          value={inputDate}
          onChange={(e) => setInputDate(e.target.value)}
        />
      </div>
      <button type="submit" className="btn btn-ghost">
        Ir para data
      </button>
      <button type="button" className="btn btn-ghost" onClick={() => void nextDay()}>
        Amanhã
      </button>
      <button type="button" className="btn btn-primary" onClick={() => void goToday()}>
        Hoje
      </button>
    </form>
  );
}
