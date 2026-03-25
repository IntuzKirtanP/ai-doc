import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import * as api from '../api';
import './Dashboard.css';

type Connection = { id: string; repo_url: string; branch: string; last_sync_commit?: string };

export default function Dashboard() {
  const [connections, setConnections] = useState<Connection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [action, setAction] = useState<{ id: string; action: string } | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listConnections();
      setConnections(Array.isArray(list) ? list : []);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const run = async (id: string, fn: () => Promise<unknown>, label: string, successFn?: (res: unknown) => string) => {
    setAction({ id, action: label });
    setError(null);
    setSuccessMessage(null);
    try {
      const res = await fn();
      await load();
      if (successFn) setSuccessMessage(successFn(res));
      setTimeout(() => setSuccessMessage(null), 8000);
    } catch (e) {
      setError(String(e));
    } finally {
      setAction(null);
    }
  };

  return (
    <div className="dashboard">
      <nav>
        <Link to="/">Dashboard</Link>
        <Link to="/connect">Connect repo</Link>
      </nav>
      <h1>Doc Agent — Dashboard</h1>
      {error && <div className="error">{error}</div>}
      {successMessage && <div className="success">{successMessage}</div>}
      {loading && !connections.length ? (
        <p>Loading connections…</p>
      ) : (
        <div className="connections">
          {connections.length === 0 ? (
            <p>No connections. <Link to="/connect">Connect a repo</Link>.</p>
          ) : (
            connections.map((c: Connection) => (
              <div key={c.id} className="card">
                <div className="repo">{c.repo_url}</div>
                <div className="branch">Branch: {c.branch}</div>
                {c.last_sync_commit && <div className="commit">Last sync: {c.last_sync_commit.slice(0, 7)}</div>}
                <div className="actions">
                  <button
                    disabled={!!action}
                    onClick={() => run(c.id, () => api.syncConnection(c.id), 'Sync')}
                  >
                    {action?.id === c.id && action?.action === 'Sync' ? '…' : 'Sync'}
                  </button>
                  <button
                    disabled={!!action}
                    onClick={() => run(c.id, () => api.scanConnection(c.id), 'Scan', (res: { module_count?: number }) =>
                      `Scanned ${res?.module_count ?? 0} modules. Click "Generate docs" to create documentation.`)}
                  >
                    {action?.id === c.id && action?.action === 'Scan' ? '…' : 'Scan'}
                  </button>
                  <button
                    disabled={!!action}
                    onClick={() => run(c.id, () => api.generateDocs(c.id), 'Generate docs', (res: { results?: unknown[]; succeeded?: number; failed?: number; total?: number }) => {
                      const t = res?.total ?? res?.results?.length ?? 0;
                      const ok = res?.succeeded ?? res?.results?.filter((r: { success?: boolean }) => r.success)?.length ?? 0;
                      const fail = res?.failed ?? (t - ok);
                      if (fail > 0) return `Generated ${ok} docs. ${fail} failed. View docs below →`;
                      return `Generated docs for ${t} modules. View them below →`;
                    })}
                  >
                    {action?.id === c.id && action?.action === 'Generate docs' ? '…' : 'Generate docs'}
                  </button>
                  <button
                    disabled={!!action}
                    onClick={() => run(c.id, () => api.checkUpdates(c.id), 'Check updates')}
                  >
                    {action?.id === c.id && action?.action === 'Check updates' ? '…' : 'Check updates'}
                  </button>
                  <Link to={`/docs/${c.id}`} className="btn-docs">View generated docs →</Link>
                  <Link to={`/pending/${c.id}`} className="btn-pending">Pending updates</Link>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
