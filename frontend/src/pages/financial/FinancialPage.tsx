import { useState } from 'react';
import { FinancialProvider } from '../../contexts/FinancialContext';
import MonthSelector from '../../components/financial/MonthSelector';
import Dashboard from '../../components/financial/Dashboard';
import IncomesList from '../../components/financial/IncomesList';
import VariableExpensesList from '../../components/financial/VariableExpensesList';
import FixedExpensesPanel from '../../components/financial/FixedExpensesPanel';
import { useFinancial } from '../../contexts/FinancialContext';

type TabKey = 'dashboard' | 'incomes' | 'variable' | 'fixed';

const TABS: { key: TabKey; label: string }[] = [
  { key: 'dashboard', label: 'Dashboard' },
  { key: 'incomes', label: 'Entradas' },
  { key: 'variable', label: 'Saídas Variáveis' },
  { key: 'fixed', label: 'Saídas Fixas' },
];

function FinancialContent() {
  const [tab, setTab] = useState<TabKey>('dashboard');
  const { error, periodLabel, summary } = useFinancial();

  return (
    <div className="financial-module">
      <header className="financial-header">
        <div>
          <h2 className="financial-title">Módulo Financeiro</h2>
          <div className="financial-subtitle">
            Período atual: <strong>{periodLabel}</strong>
            {summary && (
              <span className="financial-balance">
                · Saldo disponível:{' '}
                <strong
                  className={Number(summary.available_balance) >= 0 ? 'positive' : 'negative'}
                >
                  {/* formatMoney done inline to avoid import ordering issues */}
                  {Number(summary.available_balance).toLocaleString('pt-BR', {
                    style: 'currency',
                    currency: 'BRL',
                  })}
                </strong>
              </span>
            )}
          </div>
        </div>
        <MonthSelector />
      </header>

      {error && <div className="section-error">Erro: {error}</div>}

      <nav className="financial-tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.key}
            role="tab"
            aria-selected={tab === t.key}
            className={`financial-tab ${tab === t.key ? 'financial-tab--active' : ''}`}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <div className="financial-body">
        {tab === 'dashboard' && <Dashboard />}
        {tab === 'incomes' && <IncomesList />}
        {tab === 'variable' && <VariableExpensesList />}
        {tab === 'fixed' && <FixedExpensesPanel />}
      </div>
    </div>
  );
}

export default function FinancialPage() {
  return (
    <FinancialProvider>
      <FinancialContent />
    </FinancialProvider>
  );
}
