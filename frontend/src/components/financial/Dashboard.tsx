import { useFinancial } from '../../contexts/FinancialContext';
import { formatMoney } from '../../utils/format';

interface StatCardProps {
  title: string;
  value: string | number;
  tone?: 'neutral' | 'positive' | 'negative' | 'primary' | 'warning';
  subtitle?: string;
  loading?: boolean;
}

function StatCard({ title, value, tone = 'neutral', subtitle, loading }: StatCardProps) {
  const toneClass = tone ? `stat-card--${tone}` : '';
  return (
    <div className={`stat-card ${toneClass}`}>
      <div className="stat-card-title">{title}</div>
      <div className="stat-card-value">
        {loading ? '—' : formatMoney(value as string)}
      </div>
      {subtitle && <div className="stat-card-subtitle">{subtitle}</div>}
    </div>
  );
}

export default function Dashboard() {
  const { summary, loading, error } = useFinancial();

  if (loading && !summary) {
    return <div className="section-empty">Carregando dashboard...</div>;
  }
  if (error && !summary) {
    return <div className="section-error">Erro: {error}</div>;
  }
  if (!summary) return null;

  const fixedPaidCountStr = `${summary.fixed_expenses_paid_count}/${
    summary.fixed_expenses_paid_count + summary.fixed_expenses_pending_count
  } pagas`;
  const fixedPendingCountStr = `${summary.fixed_expenses_pending_count} pendentes`;

  return (
    <div className="dashboard">
      <section className="stat-grid">
        <StatCard
          title="Total de Entradas"
          value={summary.total_incomes}
          tone="positive"
          subtitle={`Fixas ${formatMoney(summary.total_fixed_incomes)} · Variáveis ${formatMoney(summary.total_variable_incomes)}`}
        />
        <StatCard
          title="Saídas Fixas"
          value={summary.total_fixed_expenses}
          tone="neutral"
          subtitle={`Pagas ${formatMoney(summary.total_fixed_expenses_paid)} · Pendentes ${formatMoney(summary.total_fixed_expenses_pending)}`}
        />
        <StatCard
          title="Saídas Variáveis"
          value={summary.total_variable_expenses}
          tone="neutral"
        />
        <StatCard
          title="Total de Saídas"
          value={summary.total_expenses}
          tone="warning"
        />
        <StatCard
          title="Saldo após Fixas"
          value={summary.balance_after_fixed_expenses}
          tone="primary"
          subtitle="(Entradas − Saídas Fixas)"
        />
        <StatCard
          title="Saldo Disponível"
          value={summary.available_balance}
          tone={Number(summary.available_balance) >= 0 ? 'positive' : 'negative'}
          subtitle="(Entradas − Fixas − Variáveis)"
        />
        <StatCard
          title="Despesas Fixas"
          value={fixedPaidCountStr}
          tone="positive"
        />
        <StatCard
          title="Despesas Fixas"
          value={fixedPendingCountStr}
          tone="warning"
        />
      </section>

      <section className="panel">
        <h3>Distribuição de gastos variáveis por categoria</h3>
        {summary.variable_expenses_by_category.length === 0 ? (
          <div className="section-empty">Ainda não há gastos variáveis neste mês.</div>
        ) : (
          <ul className="category-breakdown">
            {summary.variable_expenses_by_category.map((item) => (
              <li key={item.id} className="category-breakdown-item">
                <div className="category-breakdown-head">
                  <span
                    className="category-dot"
                    style={{ backgroundColor: item.color || '#94a3b8' }}
                  />
                  <span className="category-name">{item.name}</span>
                  <span className="category-amount">{formatMoney(item.amount)}</span>
                </div>
                <div className="category-bar">
                  <div
                    className="category-bar-fill"
                    style={{
                      width: `${Math.min(100, item.percentage)}%`,
                      backgroundColor: item.color || '#94a3b8',
                    }}
                  />
                  <span className="category-bar-pct">{item.percentage.toFixed(1)}%</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
