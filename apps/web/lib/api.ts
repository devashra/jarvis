export const API_URL = process.env.NEXT_PUBLIC_JARVIS_API ?? 'http://localhost:8000';

export type AgentEvent = {type: string; id?: string; message?: string; review?: string; request?: string};

export async function getHealth(): Promise<{status: string; agents: string[]; memories: number} | null> {
  try {
    const r = await fetch(`${API_URL}/health`, {cache: 'no-store'});
    return r.ok ? r.json() : null;
  } catch {
    return null;
  }
}

export async function runCommand(request: string) {
  const r = await fetch(`${API_URL}/run`, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({request}),
  });
  if (!r.ok) throw new Error(`API ${r.status}`);
  return r.json();
}
