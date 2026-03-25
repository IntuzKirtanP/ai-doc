const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export async function listConnections() {
  const r = await fetch(`${API_BASE}/connections`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function createConnection(body: { provider: string; repo_url: string; branch?: string; token_ref?: string }) {
  const r = await fetch(`${API_BASE}/connections`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function syncConnection(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/sync`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function scanConnection(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/scan`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function generateDocs(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/generate-docs`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function getModules(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/modules`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function listDocs(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/docs`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function getDoc(connectionId: string, moduleId: string, variant: 'developer' | 'client' = 'developer') {
  const r = await fetch(`${API_BASE}/connections/${connectionId}/docs/${moduleId}?variant=${variant}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function getPendingUpdates(id: string) {
  const r = await fetch(`${API_BASE}/connections/${id}/pending-updates`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function applyUpdate(connectionId: string, updateId: string) {
  const r = await fetch(`${API_BASE}/connections/${connectionId}/pending-updates/${updateId}/apply`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function rejectUpdate(connectionId: string, updateId: string) {
  const r = await fetch(`${API_BASE}/connections/${connectionId}/pending-updates/${updateId}/reject`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function checkUpdates(id: string, oldCommit?: string, newCommit?: string) {
  const params = new URLSearchParams();
  if (oldCommit) params.set('old_commit', oldCommit);
  if (newCommit) params.set('new_commit', newCommit);
  const r = await fetch(`${API_BASE}/connections/${id}/check-updates?${params}`, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
