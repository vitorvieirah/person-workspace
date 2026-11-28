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
  DailyTarget,
  getDailyTarget,
  getProductivityDaySummary,
  listProductivityTasks,
  ProductivityDaySummary,
  ProductivityTask,
} from '../api/productivity';
import { formatDateBR, toISODate } from '../utils/format';

interface ProductivityContextValue {
  selectedDate: string;
  summary: ProductivityDaySummary | null;
  tasks: ProductivityTask[];
  target: DailyTarget | null;
  loading: boolean;
  error: string | null;
  dateLabel: string;
  setSelectedDate: (value: string) => Promise<void>;
  goToday: () => Promise<void>;
  prevDay: () => Promise<void>;
  nextDay: () => Promise<void>;
  reload: () => Promise<void>;
}

const ProductivityContext = createContext<ProductivityContextValue | null>(null);


function shiftDate(isoDate: string, amount: number): string {
  const current = new Date(`${isoDate}T12:00:00`);
  current.setDate(current.getDate() + amount);
  return toISODate(current);
}


export function ProductivityProvider({ children }: { children: ReactNode }) {
  const today = useMemo(() => toISODate(new Date()), []);
  const [selectedDate, setSelectedDateState] = useState(today);
  const [summary, setSummary] = useState<ProductivityDaySummary | null>(null);
  const [tasks, setTasks] = useState<ProductivityTask[]>([]);
  const [target, setTarget] = useState<DailyTarget | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const dateLabel = useMemo(() => formatDateBR(selectedDate), [selectedDate]);

  const load = useCallback(async (isoDate: string) => {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, tasksData, targetData] = await Promise.all([
        getProductivityDaySummary(isoDate),
        listProductivityTasks(isoDate),
        getDailyTarget(isoDate),
      ]);
      setSummary(summaryData);
      setTasks(tasksData.tasks);
      setTarget(targetData);
      setSelectedDateState(isoDate);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro ao carregar produtividade');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(today);
  }, [load, today]);

  const reload = useCallback(async () => {
    await load(selectedDate);
  }, [load, selectedDate]);

  const setSelectedDate = useCallback(async (value: string) => {
    await load(value);
  }, [load]);

  const goToday = useCallback(async () => {
    await load(today);
  }, [load, today]);

  const prevDay = useCallback(async () => {
    await load(shiftDate(selectedDate, -1));
  }, [load, selectedDate]);

  const nextDay = useCallback(async () => {
    await load(shiftDate(selectedDate, 1));
  }, [load, selectedDate]);

  return (
    <ProductivityContext.Provider
      value={{
        selectedDate,
        summary,
        tasks,
        target,
        loading,
        error,
        dateLabel,
        setSelectedDate,
        goToday,
        prevDay,
        nextDay,
        reload,
      }}
    >
      {children}
    </ProductivityContext.Provider>
  );
}


export function useProductivity(): ProductivityContextValue {
  const ctx = useContext(ProductivityContext);
  if (!ctx) throw new Error('useProductivity deve ser usado dentro de <ProductivityProvider>');
  return ctx;
}
