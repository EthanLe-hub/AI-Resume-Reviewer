import { getValidSession, signOut } from './supabaseAuth';

const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000';

export async function apiFetch(path: string, init: RequestInit = {}, onUnauthorized?: () => void, requireAuth = false) {
  const session = await getValidSession();
  if (requireAuth && !session) { onUnauthorized?.(); throw new Error('Your session expired. Please sign in again.'); }
  const headers = new Headers(init.headers);
  if (session) headers.set('Authorization', `Bearer ${session.access_token}`);
  const response = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (response.status === 401) { signOut(); onUnauthorized?.(); throw new Error('Your session expired. Please sign in again.'); }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) { const detail = data && typeof data === 'object' && 'detail' in data ? data.detail : null; throw new Error(typeof detail === 'string' ? detail : 'Request failed.'); }
  return data;
}
