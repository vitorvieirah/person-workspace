import { useEffect, useState } from 'react';
import { api, HealthResponse, http } from '../api';

const backendUrlHint = http.baseUrl.replace(/\/api$/, '');

function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getHealth()
      .then((data) => setHealth(data))
      .catch((err) => setError(err instanceof Error ? err.message : 'Erro desconhecido'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="home">
      <section className="home-hero">
        <h1>Bem-vindo ao Sistema Pessoal</h1>
        <p className="home-subtitle">
          Sistema pessoal de produtividade e controle financeiro — fundação inicial pronta.
        </p>
      </section>

      <section className="home-status">
        <h2>Status do Backend</h2>
        <div className="status-card">
          {loading && <p className="status-loading">Verificando conexão com o backend...</p>}
          {error && (
            <div className="status-error">
              <p><strong>⚠️ Backend indisponível</strong></p>
              <p className="status-detail">{error}</p>
              <p className="status-hint">Certifique-se de que o backend está rodando em {backendUrlHint}</p>
            </div>
          )}
          {health && (
            <div className="status-ok">
              <p><strong>✅ Backend conectado com sucesso</strong></p>
              <ul className="status-list">
                <li><span>Aplicação:</span> {health.app_name}</li>
                <li><span>Versão:</span> {health.version}</li>
                <li><span>Ambiente:</span> {health.environment}</li>
                <li><span>Status:</span> {health.status}</li>
                <li><span>Timestamp:</span> {health.timestamp}</li>
              </ul>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

export default Home;
