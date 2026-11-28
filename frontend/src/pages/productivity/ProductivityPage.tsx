import { useState } from 'react';
import DayOverview from '../../components/productivity/DayOverview';
import DaySelector from '../../components/productivity/DaySelector';
import ProductivityDashboard from '../../components/productivity/ProductivityDashboard';
import ProductivityHistory from '../../components/productivity/ProductivityHistory';
import ProductivityReports from '../../components/productivity/ProductivityReports';
import TaskBoard from '../../components/productivity/TaskBoard';
import WeeklyReports from '../../components/productivity/WeeklyReports';
import {
  ProductivityProvider,
  useProductivity,
} from '../../contexts/ProductivityContext';

type TabKey = 'day' | 'dashboard' | 'history' | 'reports' | 'weekly_reports';

const TABS: { key: TabKey; label: string }[] = [
  { key: 'day', label: 'Dia' },
  { key: 'dashboard', label: 'Dashboard' },
  { key: 'history', label: 'Histórico' },
  { key: 'weekly_reports', label: 'Relatórios' },
  { key: 'reports', label: 'Reports Prod.' },
];

function ProductivityContent() {
  const [tab, setTab] = useState<TabKey>('day');
  const { dateLabel, selectedDate, summary, error } = useProductivity();

  return (
    <div className="productivity-module">
      <header className="productivity-header">
        <div>
          <h2 className="financial-title">Módulo de Produtividade</h2>
          <div className="financial-subtitle">
            Dia selecionado: <strong>{dateLabel}</strong>
            {summary && (
              <span className="financial-balance">
                · Realizado: <strong>{summary.realized_points} pts</strong> de{' '}
                <strong>{summary.target_points} pts</strong> ({summary.target_percentage.toFixed(1)}%)
              </span>
            )}
          </div>
          <div className="productivity-header-caption">
            Gerencie tarefas semanais recorrentes, acompanhe metas diárias e visualize sua evolução ao longo do tempo.
          </div>
        </div>

        <div className="productivity-header-actions">
          <DaySelector />
          <div className="productivity-date-chip">{selectedDate}</div>
        </div>
      </header>

      {error && <div className="section-error">Erro: {error}</div>}

      <nav className="financial-tabs" role="tablist">
        {TABS.map((tabItem) => (
          <button
            key={tabItem.key}
            role="tab"
            aria-selected={tab === tabItem.key}
            className={`financial-tab ${tab === tabItem.key ? 'financial-tab--active' : ''}`}
            onClick={() => setTab(tabItem.key)}
          >
            {tabItem.label}
          </button>
        ))}
      </nav>

      <div className="financial-body">
        {tab === 'day' && (
          <div className="dashboard">
            <DayOverview />
            <TaskBoard />
          </div>
        )}
        {tab === 'dashboard' && <ProductivityDashboard />}
        {tab === 'history' && <ProductivityHistory />}
        {tab === 'weekly_reports' && <WeeklyReports />}
        {tab === 'reports' && <ProductivityReports />}
      </div>
    </div>
  );
}

export default function ProductivityPage() {
  return (
    <ProductivityProvider>
      <ProductivityContent />
    </ProductivityProvider>
  );
}
