import { useState, type FormEvent } from 'react';
import './App.css';
import { ReviewResult } from './components/ReviewResult';
import { getStoredSession, signIn, signOut, signUp, validatePassword, type AuthSession } from './lib/supabaseAuth';
import { apiFetch } from './lib/api';
import type { ReviewAnalysis, SavedReview } from './types';

function parseReviewAnalysis(value: unknown): ReviewAnalysis { const parsed = typeof value === 'string' ? JSON.parse(value) : value; if (!parsed || typeof parsed !== 'object') throw new Error('The backend returned an invalid review format.'); return parsed as ReviewAnalysis; }

function App() {
  const [session, setSession] = useState<AuthSession | null>(() => getStoredSession());
  const [view, setView] = useState<'home' | 'history' | 'detail'>('home');
  const [selectedReview, setSelectedReview] = useState<SavedReview | null>(null);
  const [authMode, setAuthMode] = useState<'login' | 'signup'>('login');
  const [authName, setAuthName] = useState(''); const [authEmail, setAuthEmail] = useState(''); const [authPassword, setAuthPassword] = useState(''); const [showAuthPassword, setShowAuthPassword] = useState(false); const [authError, setAuthError] = useState('');
  const [authOpen, setAuthOpen] = useState(false);
  const [resumeFile, setResumeFile] = useState<File | null>(null); const [jobDescription, setJobDescription] = useState(''); const [result, setResult] = useState<ReviewAnalysis | null>(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(false); const [history, setHistory] = useState<SavedReview[]>([]);
  const [profileOpen, setProfileOpen] = useState(false);

  async function handleAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setAuthError('');
    if (authMode === 'signup') { if (!authName.trim()) { setAuthError('Please provide your name.'); return; } const passwordError = validatePassword(authPassword); if (passwordError) { setAuthError(passwordError); return; } }
    try { const nextSession = authMode === 'signup' ? await signUp(authName, authEmail, authPassword) : await signIn(authEmail, authPassword); if (nextSession) { setSession(nextSession); setAuthOpen(false); } else setAuthError('Your account was created. Sign in to continue.'); } catch (requestError) { setAuthError(requestError instanceof Error ? requestError.message : 'Authentication failed.'); }
  }
  function handleUnauthorized() { setSession(null); setView('home'); }
  function handleLogout() { signOut(); setSession(null); setView('home'); setProfileOpen(false); }
  async function loadHistory() { if (!session) return; const data = await apiFetch('/api/reviews', {}, handleUnauthorized, true); setHistory(data as SavedReview[]); setView('history'); }
  async function openReview(id: string) { if (!session) return; const data = await apiFetch(`/api/reviews/${id}`, {}, handleUnauthorized, true); setSelectedReview(data as SavedReview); setView('detail'); }
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(''); setResult(null); if (!resumeFile || !resumeFile.name.toLowerCase().endsWith('.pdf')) { setError('Please provide a PDF resume.'); return; } if (!jobDescription.trim()) { setError('Please provide a job description.'); return; }
    const formData = new FormData(); formData.append('resumeFile', resumeFile); formData.append('jobDescription', jobDescription.trim()); setLoading(true);
    try { const data = await apiFetch('/api/review-resume', { method: 'POST', body: formData }, handleUnauthorized, Boolean(session)); const responseData = data as { analysis?: unknown; matchScore?: unknown }; setResult(parseReviewAnalysis(responseData.analysis ?? responseData.matchScore ?? data)); } catch (requestError) { setError(requestError instanceof Error ? requestError.message : 'Request failed.'); } finally { setLoading(false); }
  }
  return <main>
    <header className={`app-header${session ? '' : ' logged-out-header'}`}><span className="brand-label">ResuView</span><nav>{!session && <button onClick={() => setAuthOpen(true)}>Sign in</button>}{view !== 'home' && <button onClick={() => setView('home')} aria-label={session && view === 'history' ? 'Back to review' : 'Review'}>{session && view === 'history' ? '←' : 'Review'}</button>}{session && <button onClick={() => loadHistory().catch((e) => setError(e.message))}>History</button>}{session && <div className="profile-menu"><button onClick={() => setProfileOpen((open) => !open)} aria-expanded={profileOpen}>Profile</button>{profileOpen && <div className="profile-popover"><strong>{session.user.user_metadata?.name || 'Profile'}</strong><span>{session.user.email || 'No email available'}</span><button className="profile-logout" onClick={handleLogout}>Log out</button></div>}</div>}</nav></header>
    {!session && authOpen && <form className="auth-form" onSubmit={handleAuth}><p className="section-kicker">{authMode === 'login' ? 'Sign in' : 'Create account'}</p><div className="auth-row"><button type="submit" className="auth-submit">{authMode === 'login' ? 'Sign in' : 'Sign up'}</button><div className="auth-fields">{authMode === 'signup' && <input type="text" placeholder="Name" value={authName} onChange={(e) => setAuthName(e.target.value)} required />}<input type="email" placeholder="Email" value={authEmail} onChange={(e) => setAuthEmail(e.target.value)} required /><div className="password-field"><input type={showAuthPassword ? 'text' : 'password'} placeholder="Password" value={authPassword} onChange={(e) => setAuthPassword(e.target.value)} required /><button type="button" className="password-toggle" onClick={() => setShowAuthPassword((visible) => !visible)} aria-label={showAuthPassword ? 'Hide password' : 'Show password'} title={showAuthPassword ? 'Hide password' : 'Show password'}><svg viewBox="0 0 24 24" aria-hidden="true"><path d={showAuthPassword ? 'M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.1A10.7 10.7 0 0 1 12 4.8c5.2 0 8.7 5.2 9.5 7.2a15.5 15.5 0 0 1-3.1 4.4M6.2 6.2C3.6 7.8 2 10.6 1.5 12c.8 2 4.3 7.2 9.5 7.2 1.1 0 2.1-.2 3-.5' : 'M1.5 12S5 4.8 12 4.8 22.5 12 22.5 12 19 19.2 12 19.2 1.5 12 1.5 12Z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z'} /></svg></button></div>{authMode === 'signup' && <small>8+ characters, uppercase, lowercase, number, and two special characters.</small>}</div></div><button type="button" className="text-button" onClick={() => setAuthMode(authMode === 'login' ? 'signup' : 'login')}>{authMode === 'login' ? 'Sign up' : 'Already have an account?'}</button>{authError && <p className="error-message">{authError}</p>}<button type="button" className="modal-close" onClick={() => setAuthOpen(false)}>Close</button></form>}
    {view === 'home' && <><form onSubmit={handleSubmit}><label>Resume PDF<input type="file" accept=".pdf,application/pdf" onChange={(e) => setResumeFile(e.target.files?.[0] ?? null)} /></label><label>Job description<textarea value={jobDescription} onChange={(e) => setJobDescription(e.target.value)} /></label><button type="submit" disabled={loading}>{loading ? 'Reviewing...' : session ? 'Review and save' : 'Review Resume'}</button></form>{error && <p className="error-message">{error}</p>}{result && <ReviewResult result={result} />}</>}
    {view === 'history' && <section className="history"><h1>Saved reviews.</h1>{history.length === 0 ? <p>No saved reviews yet.</p> : history.map((review) => <button className="history-card" key={review.id} onClick={() => openReview(review.id).catch((e) => setError(e.message))}><strong>{review.analysis.jobRole || 'Unspecified'}</strong><strong>{review.analysis.matchScore}/100 · {review.analysis.matchLevel}</strong><span>{new Date(review.created_at).toLocaleString()}</span></button>)}</section>}
    {view === 'detail' && selectedReview && <section><button className="text-button" onClick={() => setView('history')}>← Back to history</button><h1>Saved review.</h1><ReviewResult result={selectedReview.analysis} />{selectedReview.pdfPreviewUrl && <iframe className="pdf-preview" title="Resume PDF preview" src={selectedReview.pdfPreviewUrl} />}</section>}
  </main>;
}
export default App;
