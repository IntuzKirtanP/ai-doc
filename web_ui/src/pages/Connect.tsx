import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import * as api from '../api';
import './Connect.css';

export default function Connect() {
  const navigate = useNavigate();
  const [provider, setProvider] = useState('github');
  const [repoUrl, setRepoUrl] = useState('');
  const [branch, setBranch] = useState('main');
  const [tokenRef, setTokenRef] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.createConnection({
        provider,
        repo_url: repoUrl,
        branch: branch || 'main',
        token_ref: tokenRef || undefined,
      });
      navigate('/');
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="connect">
      <nav>
        <Link to="/">Dashboard</Link>
        <Link to="/connect">Connect repo</Link>
      </nav>
      <h1>Connect repository</h1>
      {error && <div className="error">{error}</div>}
      <form onSubmit={submit}>
        <label>
          Provider
          <select value={provider} onChange={(e) => setProvider(e.target.value)}>
            <option value="github">GitHub</option>
            <option value="gitlab">GitLab</option>
            <option value="bitbucket">Bitbucket</option>
            <option value="azure_devops">Azure DevOps</option>
          </select>
        </label>
        <label>
          Repo URL
          <input
            type="url"
            value={repoUrl}
            onChange={(e) => setRepoUrl(e.target.value)}
            placeholder="https://github.com/org/repo.git"
            required
          />
        </label>
        <label>
          Branch
          <input value={branch} onChange={(e) => setBranch(e.target.value)} placeholder="main" />
        </label>
        <label>
          Token env var (optional)
          <input value={tokenRef} onChange={(e) => setTokenRef(e.target.value)} placeholder="GITHUB_TOKEN" />
        </label>
        <button type="submit" disabled={loading}>{loading ? '…' : 'Connect'}</button>
      </form>
    </div>
  );
}
