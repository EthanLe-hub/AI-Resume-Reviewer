export type AuthUser = { id: string; email?: string; user_metadata?: { name?: string } };
export type AuthSession = { access_token: string; refresh_token: string; expires_at: number; user: AuthUser };

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;
const storageKey = 'resume-reviewer-session';

function requireConfig() { if (!supabaseUrl || !supabaseAnonKey) throw new Error('Supabase frontend environment variables are not configured.'); }
async function authRequest(path: string, body: Record<string, unknown>) {
  requireConfig();
  const response = await fetch(`${supabaseUrl!}/auth/v1/${path}`, { method: 'POST', headers: { apikey: supabaseAnonKey!, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error_description || data.msg || data.message || 'Authentication failed.');
  return data as Record<string, unknown>;
}
function sessionFromResponse(data: Record<string, unknown>): AuthSession { return { access_token: String(data.access_token), refresh_token: String(data.refresh_token), expires_at: Math.floor(Date.now() / 1000) + Number(data.expires_in ?? 3600), user: data.user as AuthUser }; }
function storeSession(session: AuthSession) { localStorage.setItem(storageKey, JSON.stringify(session)); return session; }
export function validatePassword(password: string) {
  const specialCharacters = password.match(/[^A-Za-z0-9]/g) ?? [];
  if (password.length < 8) return 'Password must be at least 8 characters.';
  if (!/[A-Z]/.test(password)) return 'Password must include an uppercase letter.';
  if (!/[a-z]/.test(password)) return 'Password must include a lowercase letter.';
  if (!/[0-9]/.test(password)) return 'Password must include a number.';
  if (specialCharacters.length < 2) return 'Password must include at least two special characters.';
  return '';
}
export function getStoredSession(): AuthSession | null {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(storageKey) ?? 'null');
    if (!parsed || typeof parsed !== 'object') return null;
    const session = parsed as Partial<AuthSession>;
    if (!session.access_token || !session.refresh_token || !session.expires_at || !session.user?.id) throw new Error('Malformed session.');
    return session as AuthSession;
  } catch { localStorage.removeItem(storageKey); return null; }
}
export async function refreshSession(session: AuthSession) { try { const data = await authRequest('token?grant_type=refresh_token', { refresh_token: session.refresh_token }); return storeSession(sessionFromResponse(data)); } catch { signOut(); return null; } }
export async function getValidSession() { const session = getStoredSession(); if (!session) return null; if (session.expires_at > Math.floor(Date.now() / 1000) + 60) return session; return refreshSession(session); }
export async function signUp(name: string, email: string, password: string) { const data = await authRequest('signup', { email: email.trim().toLowerCase(), password, data: { name: name.trim() } }); return data.access_token ? storeSession(sessionFromResponse(data)) : null; }
export async function signIn(email: string, password: string) { const data = await authRequest('token?grant_type=password', { email: email.trim().toLowerCase(), password }); return storeSession(sessionFromResponse(data)); }
export function signOut() { localStorage.removeItem(storageKey); }
