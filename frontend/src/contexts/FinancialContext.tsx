import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import {
  getCurrentPeriodSummary,
  getPeriodSummary,
  MonthPeriod,
  PeriodSummary,
} from '../api/financial';
import { formatMonthYear } from '../utils/format';

interface FinancialContextValue {
  summary: PeriodSummary | null;
  loading: boolean;
  error: string | null;
  periodYear: number;
  periodMonth: number;
  periodLabel: string;
  availablePeriods: MonthPeriod[];
  reload: () => Promise<void>;
  goToMonth: (year: number, month: number) => Promise<void>;
  nextMonth: () => Promise<void>;
  prevMonth: () => Promise<void>;
}

const FinancialContext = createContext<FinancialContextValue | null>(null);

export function FinancialProvider({ children }: { children: ReactNode }) {
  const today = new Date();
  const [summary, setSummary] = useState<PeriodSummary | null>(null);
  const [periodYear, setPeriodYear] = useState<number>(today.getFullYear());
  const [periodMonth, setPeriodMonth] = useState<number>(today.getMonth() + 1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [availablePeriods] = useState<MonthPeriod[]>([]);

  const periodLabel = useMemo(
    () => formatMonthYear(periodYear, periodMonth),
    [periodYear, periodMonth],
  );

  const load = useCallback(async (year: number, month: number) => {
    setLoading(true);
    setError(null);
    try {
      const data =
        year === today.getFullYear() && month === today.getMonth() + 1 && !summary
          ? await getCurrentPeriodSummary()
          : await getPeriodSummary(year, month);
      setSummary(data);
      setPeriodYear(year);
      setPeriodMonth(month);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro ao carregar período');
    } finally {
      setLoading(false);
    }
  }, [summary, today]);

  const reload = useCallback(async () => {
    await load(periodYear, periodMonth);
  }, [load, periodYear, periodMonth]);

  const goToMonth = useCallback(async (year: number, month: number) => {
    await load(year, month);
  }, [load]);

  const nextMonth = useCallback(async () => {
    const d = new Date(periodYear, periodMonth, 1);
    await load(d.getFullYear(), d.getMonth() + 1);
  }, [load, periodYear, periodMonth]);

  const prevMonth = useCallback(async () => {
    const d = new Date(periodYear, periodMonth - 2, 1);
    await load(d.getFullYear(), d.getMonth() + 1);
  }, [load, periodYear, periodMonth]);

  useEffect(() => {
    void load(today.getFullYear(), today.getMonth() + 1);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const value: FinancialContextValue = {
    summary,
    loading,
    error,
    periodYear,
    periodMonth,
    periodLabel,
    availablePeriods,
    reload,
    goToMonth,
    nextMonth,
    prevMonth,
  };

  return <FinancialContext.Provider value={value}>{children}</FinancialContext.Provider>;
}

export function useFinancial(): FinancialContextValue {
  const ctx = useContext(FinancialContext);
  if (!ctx) throw new Error('useFinancial deve ser usado dentro de <FinancialProvider>');
  return ctx;
}
