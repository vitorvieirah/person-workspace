# Sistema Pessoal - Produtividade e Controle Financeiro

Aplicação pessoal executada localmente, composta por módulos de **Produtividade** (futuro) e **Financeiro** (implementado), desenvolvida de forma incremental.

> ⚠️ **Status atual**: Etapa 2 concluída — Módulo Financeiro implementado com backend, testes de regras de negócio (10/10 aprovados), endpoints REST, dashboard, navegação de mês e CRUDs completos integrados ao React. Módulo de Produtividade continua apenas com estrutura (placeholder).

---

## 1. Objetivo

Fornecer um controle financeiro mensal estruturado, com histórico persistido, cálculos centralizados no backend e visualização clara por meio de dashboard e navegação de períodos. A arquitetura está pronta para receber o módulo de Produtividade em etapa futura.

---

## 2. Tecnologias

| Camada          | Tecnologia                 |
|-----------------|----------------------------|
| Backend         | Python 3.11+ / FastAPI     |
| Banco           | MySQL                      |
| ORM             | SQLAlchemy 2.x             |
| Migrations      | Alembic 1.13.x             |
| Testes          | pytest 8.3.x (SQLite mem)  |
| Frontend        | React 18 + TypeScript      |
| Build tool      | Vite                       |
| Roteamento      | React Router v6            |
| Comunicação     | API HTTP JSON (Fetch nativo) |
| Config          | Variáveis de ambiente      |

### Por que FastAPI?
- **Simplicidade**: baixo boilerplate, código autoexplicativo.
- **Validação nativa**: Pydantic integrado, diminui erros.
- **Documentação automática**: Swagger UI e Redoc em `/docs` e `/redoc`.
- **Excelente integração com React**: API JSON bem tipada, CORS fácil.
- **MySQL via SQLAlchemy**: maduro, confiável e bem documentado.
- **Fácil de rodar localmente**: `uvicorn` hot-reload.

---

## 3. Arquitetura

```
person-workspace/
├── backend/                          # API Python (FastAPI)
│   ├── alembic/                      # Migrações Alembic
│   │   ├── versions/
│   │   │   └── 0001_create_financial_tables.py
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app/
│   │   ├── core/                     # Configurações + DB
│   │   │   ├── config.py             # Variáveis de ambiente / Settings
│   │   │   └── database.py           # Engine SQLAlchemy + session
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── health.py         # GET /api/health
│   │   │       ├── __init__.py       # Re-export dos routers
│   │   │       ├── productivity/     # Placeholder futuro
│   │   │       └── financial/
│   │   │           └── router.py     # 18 endpoints do módulo financeiro
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── financial.py          # 6 entidades SQLAlchemy
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── financial.py          # Schemas Pydantic + validators
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   └── financial_service.py  # Regras de negócio e cálculos
│   │   └── main.py                   # Criação da app FastAPI + routers
│   ├── tests/
│   │   └── test_financial_service.py
│   ├── pytest.ini
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
│
├── frontend/                         # SPA React + TypeScript (Vite)
│   ├── src/
│   │   ├── api/
│   │   │   ├── baseClient.ts         # Cliente fetch geral + financeiro
│   │   │   ├── health.ts
│   │   │   ├── financial.ts          # Tipos + wrappers de CRUD
│   │   │   └── index.ts
│   │   ├── contexts/
│   │   │   └── FinancialContext.tsx  # Provider global do módulo
│   │   ├── components/
│   │   │   ├── Layout.tsx
│   │   │   ├── Navbar.tsx
│   │   │   └── financial/
│   │   │       ├── MonthSelector.tsx
│   │   │       ├── Dashboard.tsx
│   │   │       ├── IncomesList.tsx
│   │   │       ├── VariableExpensesList.tsx
│   │   │       └── FixedExpensesPanel.tsx
│   │   ├── pages/
│   │   │   ├── Home.tsx
│   │   │   ├── productivity/
│   │   │   └── financial/
│   │   │       ├── FinancialPage.tsx
│   │   │       └── Placeholder.tsx
│   │   ├── utils/
│   │   │   └── format.ts             # formatação dinheiro/data/mês
│   │   ├── routes/
│   │   ├── styles/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── .env.example
│   └── .env
│
├── .gitignore
└── README.md
```

### Princípios adotados
- **Separação por camada** no backend: `api` (rotas) → `services` (regras) → `models` (DB).
- **Separação por módulo** no frontend: páginas organizadas por domínio.
- **Versionamento de API** (`/api/v1/`) para evolução sem quebrar clientes.
- **Configuração via `.env`**: nenhuma credencial hardcoded.
- **CORS liberado apenas para origens locais do frontend**.
- **Regras de negócio exclusivamente no backend**: cálculos financeiros NÃO são feitos no React.
- **Precisão monetária**: `DECIMAL(12,2)` no banco, `Decimal` no Python, valores retornados como string formatada.
- **Histórico 100% preservado**: virada de mês cria novo período, dados antigos nunca são apagados.
- **Mestre-ocorrência** para despesas fixas recorrentes: uma mesma despesa recorrente tem status/valor independentes por mês.

---

## 4. Pré-requisitos

- [Python 3.11+](https://www.python.org/downloads/)
- [Node.js 20+ LTS](https://nodejs.org/) (recomendado)
- [MySQL 8.x](https://dev.mysql.com/downloads/) rodando localmente

---

## 5. Configuração do Ambiente

### 5.1. Variáveis de ambiente — Backend

Copie `backend/.env.example` para `backend/.env` e ajuste conforme sua instalação:

```bash
# Windows PowerShell
Copy-Item backend\.env.example backend\.env
```

```env
APP_NAME=Sistema Pessoal
APP_ENV=development
APP_VERSION=0.1.0

BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=sua_senha
MYSQL_DATABASE=person_workspace
MYSQL_CHARSET=utf8mb4
```

### 5.2. Variáveis de ambiente — Frontend

Copie `frontend/.env.example` para `frontend/.env` (geralmente não precisa alterar):

```bash
# Windows PowerShell
Copy-Item frontend\.env.example frontend\.env
```

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

---

## 6. Configuração do MySQL e Migrações

### 6.1. Crie o banco de dados

```sql
CREATE DATABASE IF NOT EXISTS person_workspace
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
```

### 6.2. Execute a migração inicial (Alembic)

Cria as 6 tabelas do módulo financeiro + 8 categorias padrão de gastos variáveis.

```bash
# Windows PowerShell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

> Caso necessite reverter: `.\.venv\Scripts\alembic.exe downgrade base`

### 6.3. Categorias padrão criadas pelo seed

1. Alimentação 🍞
2. Lazer 🎮
3. Transporte 🚌
4. Combustível ⛽
5. Saúde ⚕️
6. Educação 📚
7. Compras 🛍️
8. Outros 📦

> Novas categorias podem ser inseridas diretamente via SQL, sem precisar de migração extra.

---

## 7. Instalar dependências e rodar

### 7.1. Backend (FastAPI)

```bash
# 1. Vá para a pasta backend
cd backend

# 2. (Recomendado) Crie um ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Instale as dependências (inclui alembic + pytest)
pip install -r requirements.txt

# 4. Execute a migration 0001 (cria tabelas e seed categorias)
.\.venv\Scripts\alembic.exe upgrade head

# 5. Inicie o servidor com hot-reload
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Health check**: http://127.0.0.1:8000/api/health
- **Documentação Swagger**: http://127.0.0.1:8000/docs

### 7.2. Frontend (React + Vite)

Em outro terminal:

```bash
# 1. Vá para a pasta frontend
cd frontend

# 2. Instale as dependências
npm install

# 3. Inicie o dev server
npm run dev
```

Abra: http://localhost:5173/financial

---

## 8. Testes de Regras de Negócio (pytest)

Os testes são executados **com SQLite em memória**, isolados por função, para não depender do MySQL rodando. Todos os 10 testes passam.

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest tests/test_financial_service.py -v --tb=short
```

### Cobertura dos testes
1. Criação do período atual (mês corrente)
2. Virada de mês preserva dois períodos distintos independentes
3. Recorrentes ativos geram instâncias PENDENTES automaticamente no novo mês
4. Status de pagamento é independente por mês (marcar agosto pago ≠ setembro)
5. Soft delete de recorrente desativa mas não apaga histórico
6. Todos os 8 cálculos do summary (entradas, fixas, variáveis, saldos, contagens)
7. Breakdown por categoria de gastos variáveis com percentual
8. Histórico preservado ao navegar entre agosto → setembro → agosto
9. Lançamento com data fora do período é rejeitado
10. Valor monetário negativo é rejeitado pelo validador Pydantic

---

## 9. Módulo Financeiro — Funcionalidades

### 9.1. Três pilares
| Tipo         | Característica                                                 | Armazenamento                  |
|--------------|-----------------------------------------------------------------|--------------------------------|
| **Entrada**  | FIXA (recorrente, ex: salário) / VARIÁVEL (ex: freelance)      | `income_entries` (uma por mês, vínculo period_id) |
| **Saída fixa** | Recorrente mestre + ocorrência por mês com status PAGO/PENDENTE | `recurring_expenses` (mestre) + `fixed_expense_instances` (ocorrência mensal) |
| **Saída variável** | Gastos individuais do dia a dia, com categoria                 | `variable_expenses` (um por gasto, vínculo period_id + category_id) |

### 9.2. Virada de mês (regra central)
- Ao acessar um mês que ainda não existe → sistema cria automaticamente um `MonthPeriod`.
- Ao criar o novo mês → para cada `recurring_expense` ativo, é criada uma `fixed_expense_instance` com `payment_status = 'PENDENTE'` e valor = `default_amount`.
- Nenhum dado do mês anterior é **nunca** apagado ou sobrescrito.
- O status de pagamento é totalmente independente por mês.

### 9.3. Indicadores calculados pelo backend
Todos derivados (NÃO armazenados em tabela separada):
- `total_incomes` = entradas fixas + variáveis
- `total_fixed_expenses` = soma despesas fixas do mês
- `balance_after_fixed_expenses` = total_entradas − total_fixas
- `total_variable_expenses` = soma gastos variáveis
- `total_expenses` = total_fixas + total_variáveis
- `available_balance` = total_entradas − total_fixas − total_variáveis
- `fixed_expenses_paid_count` / `fixed_expenses_pending_count`
- `variable_expenses_by_category` = breakdown por categoria com valor e percentual

### 9.4. Endpoints do módulo financeiro (prefixo `/api/v1/financial`)
| Método  | Rota                                                | Objetivo                                                    |
|---------|-----------------------------------------------------|-------------------------------------------------------------|
| GET     | `/periods/current`                                  | Retorna summary do mês atual (cria período se não existir) |
| GET     | `/periods/{year}/{month}`                           | Retorna summary de mês específico                           |
| GET     | `/periods/list`                                     | Lista todos os períodos cadastrados                         |
| GET     | `/periods/{period_id}/incomes`                      | Lista entradas do período                                   |
| POST    | `/incomes`                                          | Criar entrada                                               |
| PUT     | `/incomes/{id}`                                     | Editar entrada                                              |
| DELETE  | `/incomes/{id}`                                     | Excluir entrada                                             |
| GET     | `/periods/{period_id}/variable-expenses`            | Lista gastos variáveis do período                           |
| POST    | `/variable-expenses`                                | Criar gasto variável                                        |
| PUT     | `/variable-expenses/{id}`                           | Editar gasto variável                                       |
| DELETE  | `/variable-expenses/{id}`                           | Excluir gasto variável                                      |
| GET     | `/categories`                                       | Lista categorias (filtro `?only_active=true`)              |
| GET     | `/recurring-expenses`                               | Lista despesas recorrentes mestres                         |
| POST    | `/recurring-expenses`                               | Cadastrar nova despesa fixa recorrente                      |
| PUT     | `/recurring-expenses/{id}`                          | Editar recorrente mestre (ended_at, is_active, valor, etc) |
| DELETE  | `/recurring-expenses/{id}`                          | Soft delete recorrente (is_active=false)                    |
| GET     | `/periods/{period_id}/fixed-expenses`               | Lista instâncias das fixas no período selecionado           |
| PUT     | `/fixed-expenses/{id}`                              | Ajustar valor/vencimento/obs de UMA ocorrência mensal      |
| PATCH   | `/fixed-expenses/{id}/status`                       | Alternar PAGO/PENDENTE para UMA ocorrência mensal          |

### 9.5. Interface do Frontend
Rota: `/financial`

Quatro abas:
1. **Dashboard** — 8 cards de indicadores + barra colorida de distribuição por categoria.
2. **Entradas** — Tabela com entradas fixas e variáveis; modal CRUD.
3. **Saídas Variáveis** — Tabela com gastos variáveis filtrados por período; modal CRUD com select de categorias.
4. **Saídas Fixas** — Dois painéis: (a) cadastro de recorrentes mestres; (b) ocorrências do mês com toggle PAGO/PENDENTE.

Cabeçalho global financeiro:
- Navegador de mês (◄ Agosto / 2026 ►) — clique no label abre prompt para digitar MM/AAAA.
- Card destacado com **Saldo Disponível** (verde se positivo, vermelho se negativo).

---

## 10. Como validar o fluxo completo

### Backend
- Acesse http://127.0.0.1:8000/api/health → JSON com `"status": "ok"`.
- Acesse http://127.0.0.1:8000/docs → Swagger; teste `GET /api/v1/financial/periods/current`.
- Rode os 10 testes: `pytest tests/test_financial_service.py -v` (10 passed).

### Frontend
- Acesse http://localhost:5173/financial →
  - Cabeçalho com mês atual e setas de navegação.
  - 4 abas: Dashboard / Entradas / Saídas Variáveis / Saídas Fixas.
- Clique em "Adicionar entrada" / "Adicionar gasto" / "Marcar como Pago".

### Erros comuns
- `(500) Internal Server Error` em `/financial/periods/current`: MySQL não rodando OU migration não aplicada → confirme `alembic upgrade head`.
- `pymysql.err.OperationalError (2003, "Can't connect to MySQL")`: MySQL não iniciado ou credenciais erradas.
- Erros CORS no console do navegador: ajuste `BACKEND_CORS_ORIGINS` no `backend/.env` (adicione a URL exata do frontend).
- Frontend aponta para URL errada: verifique `VITE_API_BASE_URL` no `frontend/.env`.

---

## 11. Decisões Interpretativas

### Ausência da planilha anexada
A planilha referenciada na especificação **não estava presente** no workspace nem foi recebida como anexo válido. A lógica do módulo financeiro foi **100% derivada da especificação escrita do usuário** (18 itens detalhados da mensagem 2).

### Interpretações adotadas
1. **"Saídas fixas" = mestre recorrente + ocorrência por mês**: A especificação diz "cadastrar nova despesa recorrente" vs "marcar como paga em cada mês". Por isso criamos duas entidades (`recurring_expenses` e `fixed_expense_instances`) com `UniqueConstraint(period_id, recurring_expense_id)` em `fixed_expense_instances` para evitar duplicatas.
2. **Virada de mês sob-demanda**: não há cron job de virada. O sistema detecta a solicitação de um período inexistente via `get_or_create_period_by_ym(year, month)` e imediatamente cria o `MonthPeriod` + instâncias pendentes de todos os recorrentes ativos.
3. **Soft delete de recorrentes**: `DELETE /recurring-expenses/{id}` não executa DROP; ele seta `is_active=false` e `ended_at=hoje`. Isso garante que meses anteriores continuem com a despesa em seu histórico, enquanto meses novos não a receberão mais.
4. **Validação data-no-período**: o serviço rejeita (HTTP 422) qualquer lançamento em que `entry_date` ou `expense_date` caia fora do `year/month` do `period_id` selecionado — evita lançamentos acidentais no mês errado.
5. **Precisão monetária sem float**: banco `DECIMAL(12,2)`, Python `Decimal`, frontend formata com `Intl.NumberFormat('pt-BR', {minimumFractionDigits:2})` e os valores transitam na API como **string** (ex: `"3800.50"`).
6. **8 categorias padrão seedadas pela migration 0001**: Alimentação, Lazer, Transporte, Combustível, Saúde, Educação, Compras, Outros — cobrem os exemplos citados na especificação.
7. **Dashboard mantém visual simples**: 8 cards com cores semânticas + barra horizontal de distribuição por categoria; evitamos gráficos complexos na primeira versão (conforme pedido).
8. **Navegação por mês aberta por padrão para o mês corrente**: `FinancialContext` inicializa `periodYear = today.getFullYear(), periodMonth = today.getMonth() + 1`.
9. **`DELETE /recurring-expenses/{id}` é soft, não hard**: reúne "excluir" e "desativar" em um único comportamento (ativa uma flag ended_at + is_active=false).
10. **Entradas fixas NÃO têm recorrência automática mestre**: diferentemente das despesas fixas, entradas fixas são lançadas mensalmente pelo usuário. Isso simplifica a arquitetura, pois a receita recorrente (salário) pode sofrer variações e o usuário prefere lançar explicitamente.

---

## 12. Próximos passos

- **Módulo de Produtividade** (tarefas, metas, etc.)
  - Backend: `app/api/v1/productivity/`, `app/models/`, `app/schemas/`, `app/services/`
  - Frontend: `src/pages/productivity/`
- **Evoluções do Financeiro**:
  - Comparação multi-mês (gráficos de tendência).
  - Tags e subcategorias em gastos variáveis.
  - Transferências / Aplicações / Investimentos.
  - Orçamento por categoria (valor planejado vs realizado).
  - Import CSV/Excel de extrato bancário.
