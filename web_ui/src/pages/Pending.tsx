import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import * as api from '../api';
import './Pending.css';

export default function Pending() {
  const { connectionId } = useParams<{ connectionId: string }>();
  const [updates, setUpdates] = useState<{ id: string; module_id: string; variant: string; suggested_content: string; commit_sha?: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [action, setAction] = useState<string | null>(null);

  const load = () => {
    if (!connectionId) return;
    setLoading(true);
    api.getPendingUpdates(connectionId).then((r: { pending_updates: typeof updates }) => {
      setUpdates(r.pending_updates || []);
      setLoading(false);
    }).catch((e) => { setError(String(e)); setLoading(false); });
  };

  useEffect(() => load(), [connectionId]);

  const apply = (updateId: string) => {
    if (!connectionId) return;
    setAction(updateId);
    api.applyUpdate(connectionId, updateId).then(() => load()).catch((e) => setError(String(e))).finally(() => setAction(null));
  };
  const reject = (updateId: string) => {
    if (!connectionId) return;
    setAction(updateId);
    api.rejectUpdate(connectionId, updateId).then(() => load()).catch((e) => setError(String(e))).finally(() => setAction(null));
  };

  if (!connectionId) return null;
  return (
    <div className="pending-page">
      <nav>
        <Link to="/">Dashboard</Link>
        <Link to="/connect">Connect repo</Link>
      </nav>
      <h1>Pending updates — {connectionId.slice(0, 8)}</h1>
      {error && <div className="error">{error}</div>}
      {loading ? <p>Loading…</p> : (
        <div className="updates">
          {updates.length === 0 ? <p>No pending updates.</p> : updates.map((u) => (
            <div key={u.id} className="update-card">
              <div className="meta">{u.module_id} — {u.variant} (commit: {u.commit_sha?.slice(0, 7)})</div>
              <pre className="diff-preview">{u.suggested_content.slice(0, 500)}…</pre>
              <div className="actions">
                <button disabled={!!action} onClick={() => apply(u.id)}>Apply</button>
                <button disabled={!!action} onClick={() => reject(u.id)}>Reject</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
