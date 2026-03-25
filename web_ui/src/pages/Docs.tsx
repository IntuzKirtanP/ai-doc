import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import * as api from '../api';
import './Docs.css';

export default function Docs() {
  const { connectionId } = useParams<{ connectionId: string }>();
  const [docs, setDocs] = useState<{ module_id: string; has_developer: boolean; has_client: boolean }[]>([]);
  const [selected, setSelected] = useState<{ moduleId: string; variant: 'developer' | 'client' } | null>(null);
  const [content, setContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!connectionId) return;
    api.listDocs(connectionId).then((r: { docs: typeof docs }) => {
      setDocs(r.docs || []);
      setLoading(false);
    }).catch((e) => { setError(String(e)); setLoading(false); });
  }, [connectionId]);

  useEffect(() => {
    if (!connectionId || !selected) return;
    setContent(null);
    api.getDoc(connectionId, selected.moduleId, selected.variant).then((r: { content: string }) => {
      setContent(r.content);
    }).catch((e) => setError(String(e)));
  }, [connectionId, selected]);

  if (!connectionId) return null;
  return (
    <div className="docs-page">
      <nav>
        <Link to="/">Dashboard</Link>
        <Link to="/connect">Connect repo</Link>
      </nav>
      <h1>Docs — {connectionId.slice(0, 8)}</h1>
      {error && <div className="error">{error}</div>}
      <div className="layout">
        <aside>
          {loading ? <p>Loading…</p> : docs.length === 0 ? (
            <p className="empty">No generated docs yet. Run <strong>Scan</strong> then <strong>Generate docs</strong> on the Dashboard.</p>
          ) : (
            <ul>
              {docs.map((d) => (
                <li key={d.module_id}>
                  <button onClick={() => setSelected({ moduleId: d.module_id, variant: 'developer' })}>Dev</button>
                  <button onClick={() => setSelected({ moduleId: d.module_id, variant: 'client' })}>Client</button>
                  <span>{d.module_id}</span>
                </li>
              ))}
            </ul>
          )}
        </aside>
        <main>
          {selected && (
            <div className="variant-tabs">
              <button className={selected.variant === 'developer' ? 'active' : ''} onClick={() => setSelected({ ...selected, variant: 'developer' })}>Developer</button>
              <button className={selected.variant === 'client' ? 'active' : ''} onClick={() => setSelected({ ...selected, variant: 'client' })}>Client</button>
            </div>
          )}
          {content != null ? <pre className="doc-content">{content}</pre> : selected ? <p>Loading…</p> : <p>Select a doc</p>}
        </main>
      </div>
    </div>
  );
}
