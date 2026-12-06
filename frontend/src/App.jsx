import { useEffect, useRef, useState } from 'react'

const API_URL = 'http://localhost:8000'
const demoCredentials = {
  admin: { email: 'admin@vesper.local', password: 'Admin@12345', label: 'Admin demo' },
  user: { email: 'analyst@vesper.local', password: 'User@12345', label: 'User demo' },
}

function Logo({ dark = false }) {
  return <div className={`logo ${dark ? 'logo-dark' : ''}`}><span>V</span><strong>vesper</strong></div>
}

function formatDate(value) {
  if (!value) return 'Not available'
  return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

function api(path, options = {}, token) {
  const headers = { ...(options.headers || {}) }
  if (token) headers.Authorization = `Bearer ${token}`
  return fetch(`${API_URL}${path}`, { ...options, headers })
}

function Landing({ goLogin }) {
  const [menu, setMenu] = useState(false)
  return <div className="public-site">
    <header className="marketing-nav">
      <Logo />
      <button className="mobile-menu" onClick={() => setMenu(!menu)} aria-label="Toggle navigation">☰</button>
      <nav className={menu ? 'nav-open' : ''}>
        <a href="#platform">Platform</a><a href="#how-it-works">How it works</a><a href="#security">Security</a>
        <button className="text-button" onClick={goLogin}>Sign in</button>
        <button className="nav-button" onClick={goLogin}>Get started</button>
      </nav>
    </header>
    <main>
      <section className="hero-modern">
        <div className="orb orb-one" /><div className="orb orb-two" />
        <div className="hero-copy-modern">
          <p className="announcement"><i /> Built for the ERP you already have</p>
          <h1>Your ERP knows<br /><em>more than it can say.</em></h1>
          <p>Vesper turns operational data into source-backed answers, without asking your business to replace its core system.</p>
          <div className="hero-actions"><button className="primary-glow" onClick={goLogin}>Explore the platform <span>↗</span></button><a href="#how-it-works">See how it works</a></div>
          <div className="hero-proof"><span><b>▣</b> Source-backed answers</span><span><b>◌</b> ERP-agnostic design</span></div>
        </div>
        <div className="hero-product" aria-label="Animated Vesper product preview">
          <div className="product-window">
            <div className="window-bar"><span /><span /><span /><b>Vesper intelligence</b><i>● Live</i></div>
            <aside><Logo dark /><small>WORKSPACE</small><a className="selected">Overview</a><a>Ask Vesper</a><a>Forecasts</a><small>OPERATIONS</small><a>Sync health</a><a>Mapping review</a></aside>
            <article>
              <p className="mini-label">GOOD MORNING, TEAM</p><h3>Everything is<br />connected.</h3>
              <div className="mini-stats"><div><small>DATA FRESHNESS</small><b>Healthy</b><i>● Updated now</i></div><div><small>LOW STOCK</small><b>8 items</b><i className="gold">Review needed</i></div></div>
              <div className="mini-answer"><span>V</span><div><small>VESPER FOUND</small><p>Staff Box is out of stock. Three other products are below their reorder threshold.</p><a>View source records</a></div></div>
            </article>
          </div>
          <div className="float-card card-data"><i>✦</i><span>Canonical data<br /><b>ready to query</b></span></div>
          <div className="float-card card-sync"><i>✓</i><span>Sync complete<br /><b>100 records checked</b></span></div>
        </div>
      </section>
      <section className="logo-band"><span>DESIGNED FOR THE REALITY OF</span><div><b>Odoo</b><b>SAP</b><b>Oracle</b><b>Dynamics</b><b>Your legacy ERP</b></div></section>
      <section className="problem-section" id="platform"><div><p className="eyebrow-modern">NOT ANOTHER DASHBOARD</p><h2>A shared intelligence layer for your existing systems.</h2></div><p>Vesper sits between your ERP and your people. It translates inconsistent data, makes it searchable in plain language, and always shows the records behind an answer.</p></section>
      <section className="feature-showcase" id="how-it-works"><article className="feature-wide"><p className="eyebrow-modern">01 — UNDERSTAND</p><h3>Make messy data<br />make sense.</h3><p>Semantic mapping turns historic field names into a clean, reusable business model.</p><div className="mapping-visual"><span>prod_nm <b>→</b> product_name</span><span>stk_qty <b>→</b> stock_on_hand</span><span>cust_full_nm <b>→</b> customer_name</span></div></article><article className="feature-dark"><p className="eyebrow-modern">02 — ASK</p><h3>Answers that<br />show their work.</h3><p>Every answer is grounded in your canonical data with evidence you can inspect.</p><div className="pulse-ring"><span>V</span></div></article><article className="feature-gold"><p className="eyebrow-modern">03 — ACT</p><h3>Spot the next move.</h3><p>Use simple, explainable forecasting to support inventory decisions.</p><div className="chart-lines"><i /><i /><i /><i /><i /></div></article></section>
      <section className="security-section" id="security"><div className="security-lock">⌁</div><div><p className="eyebrow-modern">SECURITY BY DESIGN</p><h2>Role-aware access.<br />Visible operations.</h2><p>Vesper separates standard users from administrators. Users explore operational intelligence, while administrators manage synchronization and platform operations.</p><div className="security-points"><span>✓ JWT-protected API access</span><span>✓ Admin-only operational controls</span><span>✓ Source-record transparency</span></div></div></section>
      <section className="final-cta"><p className="eyebrow-modern">START EXPLORING</p><h2>Let your data<br /><em>answer back.</em></h2><button className="primary-glow" onClick={goLogin}>Sign in to Vesper <span>↗</span></button></section>
    </main>
    <footer className="marketing-footer"><Logo dark /><p>AI your ERP data can actually believe in.</p><div><a href="#platform">Platform</a><a href="#security">Security</a><button onClick={goLogin}>Sign in</button></div><small>Academic MVP · Built for explainable ERP intelligence</small></footer>
  </div>
}

function Login({ onLogin, goHome }) {
  const [email, setEmail] = useState('admin@vesper.local'); const [password, setPassword] = useState('Admin@12345'); const [loading, setLoading] = useState(false); const [error, setError] = useState('')
  function useDemo(type) { setEmail(demoCredentials[type].email); setPassword(demoCredentials[type].password); setError('') }
  async function submit(e) { e.preventDefault(); setLoading(true); setError(''); try { await onLogin(email, password) } catch (err) { setError(err.message || 'Unable to sign in.') } finally { setLoading(false) } }
  return <div className="login-page"><button className="back-home" onClick={goHome}>← Back to site</button><div className="login-surface"><section className="login-brand"><Logo dark /><div><p className="eyebrow-modern">WELCOME BACK</p><h1>Your operational<br /><em>advantage awaits.</em></h1><p>Sign in to your Vesper workspace and continue the conversation with your ERP data.</p></div><div className="login-art"><span>V</span><i /><i /><i /></div></section><section className="login-form-wrap"><div className="login-form"><p className="eyebrow-modern">SECURE SIGN IN</p><h2>Welcome to Vesper.</h2><p className="form-intro">Use a local demo account to explore the role-based platform.</p><div className="demo-switch"><button type="button" onClick={() => useDemo('admin')}>Admin demo</button><button type="button" onClick={() => useDemo('user')}>User demo</button></div><form onSubmit={submit}><label>Email<input type="text" value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label><label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>{error && <p className="login-error">{error}</p>}<button className="login-submit" disabled={loading}>{loading ? 'Signing in…' : 'Sign in securely'} <span>→</span></button></form><p className="demo-note">Development-only demo accounts. Credentials will be replaced before production deployment.</p></div></section></div></div>
}

function DashboardSidebar({ user, page, navigate, logout }) {
  const entries = user.role === 'admin' ? [['admin', 'Admin overview', '◫'], ['workspace', 'Ask Vesper', '✦'], ['sync', 'Sync operations', '↻']] : [['workspace', 'Workspace', '✦'], ['forecast', 'Forecasts', '⌁']]
  return <aside className="dashboard-sidebar"><Logo dark /><div className="side-space">{entries.map(([id, label, icon]) => <button key={id} className={page === id ? 'side-active' : ''} onClick={() => navigate(id)}><span>{icon}</span>{label}</button>)}</div><div className="side-user"><div className="avatar">{user.display_name[0]}</div><div><b>{user.display_name}</b><small>{user.role === 'admin' ? 'Administrator' : 'Workspace user'}</small></div><button title="Sign out" onClick={logout}>↪</button></div></aside>
}

function Topbar({ user, label }) { return <header className="dashboard-topbar"><div><span className="crumb">Vesper /</span> {label}</div><div><span className={`role-pill ${user.role}`}>{user.role}</span><span className="top-avatar">{user.display_name[0]}</span></div></header> }

function StatusCard({ status }) { const healthy = status?.status === 'healthy'; return <div className="status-card"><span className={healthy ? 'status-light healthy' : 'status-light'} /><div><small>DATA STATUS</small><b>{healthy ? 'Data is healthy' : 'Checking data'}</b><p>{healthy ? `Updated ${formatDate(status.last_synced_at)}` : 'Loading current status…'}</p></div></div> }

function SourceRecords({ records }) { const [open, setOpen] = useState(false); if (!records?.length) return null; const columns = Object.keys(records[0]); return <div className="source-records"><button onClick={() => setOpen(!open)}>{open ? 'Hide evidence' : `View ${records.length} source record${records.length === 1 ? '' : 's'}`}</button>{open && <div className="data-table"><table><thead><tr>{columns.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{records.map((row, i) => <tr key={i}>{columns.map(c => <td key={c}>{String(row[c] ?? '—')}</td>)}</tr>)}</tbody></table></div>}</div> }

function Workspace({ token, status, authFailed }) {
  const [question, setQuestion] = useState(''); const [entries, setEntries] = useState([]); const [loading, setLoading] = useState(false); const [error, setError] = useState(''); const bottom = useRef(null)
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }) }, [entries, loading])
  async function ask(e) { e.preventDefault(); const value = question.trim(); if (!value || loading) return; setLoading(true); setQuestion(''); setError(''); try { const response = await api('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: value }) }, token); if (response.status === 401) return authFailed(); if (!response.ok) throw new Error(`Server returned ${response.status}`); const answer = await response.json(); setEntries(prev => [...prev, answer]) } catch (err) { setError(`Vesper could not answer right now. ${err.message}`) } finally { setLoading(false) } }
  return <section className="workspace-page"><div className="workspace-heading"><div><p className="eyebrow-modern">INTELLIGENCE WORKSPACE</p><h1>What would you like to know?</h1><p>Ask about inventory, sales, or demand. Every response includes the records used to create it.</p></div><StatusCard status={status} /></div><div className="workspace-grid"><div className="quick-questions"><small>TRY ASKING</small>{['Which products are low on stock?', 'What are the top 5 selling products?', 'Forecast demand for SEA-027 next month'].map(q => <button key={q} onClick={() => setQuestion(q)}>{q}<span>↗</span></button>)}<div className="tip"><b>✦</b><p>Vesper only answers from the data it retrieves. Open evidence on any answer to inspect it.</p></div></div><div className="conversation-panel"><div className="conversation-head"><span><i /> Assistant ready</span><small>Evidence enabled</small></div>{!entries.length && !loading && <div className="conversation-empty"><span>V</span><h2>Start a conversation with your data.</h2><p>Ask a question or select a suggested prompt.</p></div>}{entries.map((entry, index) => <article className="answer-card" key={index}><small>YOU ASKED</small><h3>{entry.question}</h3><p className="agent-label">{entry.routed_to === 'forecasting' ? 'Forecasting agent' : 'Query agent'} · Source-grounded</p><p className="answer-copy">{entry.answer}</p><SourceRecords records={entry.source_records} /></article>)}{loading && <div className="thinking"><i /> Vesper is checking the data…</div>}{error && <p className="workspace-error">{error}</p>}<div ref={bottom} /></div></div><form className="workspace-input" onSubmit={ask}><span>✦</span><input value={question} onChange={e => setQuestion(e.target.value)} placeholder="Ask Vesper about your operational data…" disabled={loading} /><button disabled={loading || !question.trim()}>Send <span>↗</span></button></form></section>
}

function UserDashboard({ user, token, status, authFailed }) { return <DashboardFrame user={user} page="workspace" navigate={() => {}} logout={authFailed} label="Workspace"><Workspace token={token} status={status} authFailed={authFailed} /></DashboardFrame> }

function AdminDashboard({ user, token, status, authFailed }) {
  const [page, setPage] = useState('admin'); const [jobs, setJobs] = useState([]); const [message, setMessage] = useState(''); const [syncing, setSyncing] = useState(false)
  async function loadJobs() { try { const response = await api('/sync/jobs', {}, token); if (response.status === 401) return authFailed(); if (!response.ok) throw new Error(); setJobs(await response.json()) } catch { setMessage('Unable to load sync history.') } }
  useEffect(() => { loadJobs() }, [])
  async function startSync() { setSyncing(true); setMessage(''); try { const response = await api('/sync', { method: 'POST' }, token); const body = await response.json(); if (response.status === 401) return authFailed(); if (response.status === 409) setMessage('A sync job is already queued or running. Only one sync can run at a time.'); else if (!response.ok) throw new Error(); else { setMessage(`Sync job ${body.id.slice(0, 8)} was queued.`); loadJobs() } } catch { setMessage('Unable to queue a sync job.') } finally { setSyncing(false) } }
  const activeJob = jobs.find(job => ['queued', 'running'].includes(job.status))
  const content = page === 'workspace' ? <Workspace token={token} status={status} authFailed={authFailed} /> : <section className="admin-page"><div className="admin-heading"><div><p className="eyebrow-modern">ADMINISTRATION</p><h1>Operations, visible.</h1><p>Monitor the Vesper data pipeline and control synchronization access.</p></div><button className="sync-button" onClick={startSync} disabled={syncing || !!activeJob}>{syncing ? 'Queueing…' : activeJob ? 'Sync active' : 'Sync now'} <span>↻</span></button></div><div className="metric-row"><StatusCard status={status} /><div className="metric-card"><small>CANONICAL PRODUCTS</small><b>{status?.canonical_row_counts?.products ?? '—'}</b><p>Available to query</p></div><div className="metric-card"><small>TRANSACTIONS</small><b>{status?.canonical_row_counts?.transactions ?? '—'}</b><p>Available to forecast</p></div></div>{message && <div className="admin-message">{message}</div>}<div className="admin-grid"><section className="sync-history"><div className="section-title"><div><small>SYNCHRONIZATION</small><h2>Recent jobs</h2></div><span>{jobs.length} recorded</span></div>{jobs.length ? <div className="jobs-list">{jobs.map(job => <div className="job-row" key={job.id}><span className={`job-dot ${job.status}`} /><div><b>{job.status}</b><small>{job.message || 'No message'}</small></div><div><small>{job.requested_by}</small><time>{formatDate(job.created_at)}</time></div></div>)}</div> : <div className="empty-jobs">No sync jobs yet. Queue one when the sync worker is available.</div>}</section><section className="admin-next"><small>COMING NEXT</small><h2>Mapping review</h2><p>Review uncertain field mappings before they become canonical data.</p><div><span>prod_nm</span><b>→</b><span>product_name</span></div><button disabled>Open review queue</button></section></div></section>
  return <DashboardFrame user={user} page={page} navigate={setPage} logout={authFailed} label={page === 'workspace' ? 'Workspace' : 'Admin overview'}>{content}</DashboardFrame>
}

function DashboardFrame({ user, page, navigate, logout, label, children }) { return <div className="app-shell"><DashboardSidebar user={user} page={page} navigate={navigate} logout={logout} /><main className="dashboard-main"><Topbar user={user} label={label} />{children}</main></div> }

export default function App() {
  const [session, setSession] = useState(() => { try { return JSON.parse(sessionStorage.getItem('vesper-session')) } catch { return null } }); const [route, setRoute] = useState(() => window.location.hash.slice(1) || 'home'); const [status, setStatus] = useState(null)
  useEffect(() => { const update = () => setRoute(window.location.hash.slice(1) || 'home'); window.addEventListener('hashchange', update); return () => window.removeEventListener('hashchange', update) }, [])
  function navigate(next) { window.location.hash = next; setRoute(next) }
  function logout() { sessionStorage.removeItem('vesper-session'); setSession(null); setStatus(null); navigate('home') }
  async function login(email, password) { const response = await api('/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) }); const body = await response.json(); if (!response.ok) throw new Error(body.detail || 'Incorrect email or password.'); const next = { token: body.access_token, user: body.user }; sessionStorage.setItem('vesper-session', JSON.stringify(next)); setSession(next); navigate(body.user.role === 'admin' ? 'admin' : 'workspace') }
  useEffect(() => { if (!session) return; let mounted = true; const load = async () => { try { const response = await api('/status', {}, session.token); if (response.status === 401) return logout(); if (response.ok && mounted) setStatus(await response.json()) } catch { if (mounted) setStatus(null) } }; load(); const interval = setInterval(load, 60000); return () => { mounted = false; clearInterval(interval) } }, [session?.token])
  if (!session) return route === 'login' ? <Login onLogin={login} goHome={() => navigate('home')} /> : <Landing goLogin={() => navigate('login')} />
  return session.user.role === 'admin' ? <AdminDashboard user={session.user} token={session.token} status={status} authFailed={logout} /> : <UserDashboard user={session.user} token={session.token} status={status} authFailed={logout} />
}
