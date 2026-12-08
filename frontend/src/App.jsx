import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity, AlertTriangle, ArrowUpRight, BookOpen, BrainCircuit, CheckCircle2,
  ChevronRight, CircleHelp, Database, FileText, Gauge, Layers3, LogOut,
  Plus, Search, ShieldCheck, Sparkles, Workflow,
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

async function request(path, token, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && token) {
      window.dispatchEvent(new Event('vectorstream:unauthorized'));
    }
    throw new Error(payload.detail || `Request failed (${response.status})`);
  }
  return payload;
}

function formatDate(value) {
  if (!value) return '—';
  return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
}

function MetricCard({ label, value, caption, icon: Icon }) {
  return <div className="metric-card">
    <div className="metric-top"><span>{label}</span><span className="metric-icon"><Icon size={17} /></span></div>
    <strong>{value ?? '—'}</strong>
    <small>{caption}</small>
  </div>;
}

function AuthScreen({ onAuthenticated, initialMode = 'register', initialMessage = '' }) {
  const [mode, setMode] = useState(initialMode);
  const [form, setForm] = useState({ organization_name: '', organization_slug: '', full_name: '', email: '', password: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(initialMessage);

  const change = (key) => (event) => setForm((previous) => ({ ...previous, [key]: event.target.value }));
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError('');
    try {
      const path = mode === 'register' ? '/auth/register' : '/auth/login';
      const body = mode === 'register'
        ? { organization_name: form.organization_name, full_name: form.full_name, email: form.email, password: form.password }
        : { organization_slug: form.organization_slug, email: form.email, password: form.password };
      const result = await request(path, null, { method: 'POST', body: JSON.stringify(body) });
      onAuthenticated(result);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <main className="auth-shell">
    <section className="auth-aside">
      <div className="brand large"><span className="brand-mark"><Workflow size={22} /></span> VectorStream</div>
      <div className="auth-copy">
        <p className="eyebrow">RAG OBSERVABILITY WORKSPACE</p>
        <h1>Trust your retrieval pipeline.<br /><em>Verify every answer.</em></h1>
        <p>Ingest knowledge, inspect retrieval evidence, and audit generated answers in one multi-tenant workspace.</p>
        <div className="proof-points">
          <span><Database size={16} /> Tenant-scoped knowledge bases</span>
          <span><Gauge size={16} /> Repeatable evaluation runs</span>
          <span><ShieldCheck size={16} /> Evidence-backed audit signals</span>
        </div>
      </div>
      <div className="auth-footer">VECTORSTREAM · FINAL-YEAR PROJECT BUILD 0.2</div>
    </section>
    <section className="auth-panel">
      <div className="auth-card">
        <div className="mobile-brand brand"><span className="brand-mark"><Workflow size={20} /></span> VectorStream</div>
        <div className="auth-heading"><p className="eyebrow">GET STARTED</p><h2>{mode === 'register' ? 'Create your workspace' : 'Welcome back'}</h2><p>{mode === 'register' ? 'Your organization gets an isolated workspace.' : 'Sign in to your existing VectorStream workspace.'}</p></div>
        <form onSubmit={submit} className="form-stack">
          {mode === 'register' ? <>
            <label>Organization name<input required minLength="2" value={form.organization_name} onChange={change('organization_name')} placeholder="Acme Research" /></label>
            <label>Your name<input required minLength="2" value={form.full_name} onChange={change('full_name')} placeholder="Alex Morgan" /></label>
          </> : <label>Workspace slug<input required value={form.organization_slug} onChange={change('organization_slug')} placeholder="acme-research" /></label>}
          <label>Work email<input required type="email" value={form.email} onChange={change('email')} placeholder="you@company.com" /></label>
          <label>Password<input required type="password" minLength={mode === 'register' ? 10 : 1} value={form.password} onChange={change('password')} placeholder={mode === 'register' ? 'At least 10 characters' : 'Your password'} /></label>
          {error && <div className="alert error"><AlertTriangle size={16} />{error}</div>}
          <button className="primary-button full" disabled={busy}>{busy ? 'Please wait…' : mode === 'register' ? 'Create workspace' : 'Sign in'}<ArrowUpRight size={17} /></button>
        </form>
        <p className="auth-switch">{mode === 'register' ? 'Already have a workspace?' : 'New to VectorStream?'} <button onClick={() => { setMode(mode === 'register' ? 'login' : 'register'); setError(''); }}>{mode === 'register' ? 'Sign in' : 'Create one'}</button></p>
        <p className="fine-print">Demo build. Do not use real credentials or confidential documents.</p>
      </div>
    </section>
  </main>;
}

function App() {
  const [session, setSession] = useState(() => {
    try { return JSON.parse(localStorage.getItem('vectorstream_session') || 'null'); } catch { return null; }
  });
  const [authMessage, setAuthMessage] = useState('');
  const [page, setPage] = useState(() => {
    const saved = localStorage.getItem('vectorstream_page');
    return ['overview', 'knowledge', 'query', 'evaluations'].includes(saved) ? saved : 'overview';
  });
  const [summary, setSummary] = useState(null);
  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [evaluations, setEvaluations] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [selectedKb, setSelectedKb] = useState(() => localStorage.getItem('vectorstream_selected_kb') || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [kbForm, setKbForm] = useState({ name: '', description: '' });
  const [documentForm, setDocumentForm] = useState({ filename: 'notes.md', content: '' });
  const [queryForm, setQueryForm] = useState({ question: '', top_k: 5 });
  const [queryResult, setQueryResult] = useState(null);
  const [evalForm, setEvalForm] = useState({ name: 'Baseline evaluation', question: '', expected_answer: '', candidate_answer: '' });
  const [activeEvaluation, setActiveEvaluation] = useState(null);

  const token = session?.access_token;
  const currentKb = useMemo(() => knowledgeBases.find((kb) => kb.id === selectedKb), [knowledgeBases, selectedKb]);

  const refresh = useCallback(async () => {
    if (!token) return;
    setLoading(true); setError('');
    try {
      const [nextSummary, nextKbs, nextEvaluations] = await Promise.all([
        request('/dashboard/summary', token),
        request('/knowledge-bases', token),
        request('/evaluations', token),
      ]);
      setSummary(nextSummary); setKnowledgeBases(nextKbs); setEvaluations(nextEvaluations);
      // Restore the last selected collection when it still belongs to this tenant.
      setSelectedKb((previous) => nextKbs.some((kb) => kb.id === previous) ? previous : (nextKbs[0]?.id || ''));
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [token]);

  // If the API rejects an expired/invalid stored token, clear the stale browser session
  // and return to the sign-in form instead of leaving an apparently empty workspace.
  useEffect(() => {
    function handleUnauthorized() {
      localStorage.removeItem('vectorstream_session');
      setSession(null);
      setSummary(null); setKnowledgeBases([]); setEvaluations([]); setDocuments([]); setQueryResult(null);
      setSelectedKb(''); setActiveEvaluation(null);
      setAuthMessage('Your session expired or is no longer valid. Sign in again to reopen your existing workspace. Your documents remain saved.');
    }
    window.addEventListener('vectorstream:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('vectorstream:unauthorized', handleUnauthorized);
  }, []);

  useEffect(() => {
    if (page) localStorage.setItem('vectorstream_page', page);
  }, [page]);

  useEffect(() => {
    if (selectedKb) localStorage.setItem('vectorstream_selected_kb', selectedKb);
    else localStorage.removeItem('vectorstream_selected_kb');
  }, [selectedKb]);

  useEffect(() => { if (session) refresh(); }, [session, refresh]);
  useEffect(() => {
    if (!token || !selectedKb) { setDocuments([]); return; }
    request(`/knowledge-bases/${selectedKb}/documents`, token)
      .then(setDocuments)
      .catch((err) => setError(err.message));
  }, [token, selectedKb, summary?.documents]);

  function authenticated(result) {
    localStorage.setItem('vectorstream_session', JSON.stringify(result));
    setAuthMessage('');
    setSession(result);
  }
  function signOut() {
    localStorage.removeItem('vectorstream_session');
    setAuthMessage('');
    setPage('overview'); setSelectedKb('');
    localStorage.removeItem('vectorstream_page');
    localStorage.removeItem('vectorstream_selected_kb');
    setSession(null); setSummary(null); setKnowledgeBases([]); setEvaluations([]); setDocuments([]); setQueryResult(null);
  }
  function flash(message) { setNotice(message); window.setTimeout(() => setNotice(''), 3500); }

  async function createKb(event) {
    event.preventDefault(); setError('');
    try {
      const created = await request('/knowledge-bases', token, { method: 'POST', body: JSON.stringify(kbForm) });
      setKbForm({ name: '', description: '' }); setSelectedKb(created.id); await refresh(); setPage('knowledge'); flash('Knowledge base created.');
    } catch (err) { setError(err.message); }
  }
  async function ingest(event) {
    event.preventDefault(); setError('');
    try {
      await request(`/knowledge-bases/${selectedKb}/documents`, token, { method: 'POST', body: JSON.stringify(documentForm) });
      setDocumentForm({ filename: 'notes.md', content: '' }); await refresh(); flash('Document indexed successfully.');
    } catch (err) { setError(err.message); }
  }
  async function runQuery(event) {
    event.preventDefault(); setError(''); setQueryResult(null);
    try {
      const result = await request('/query', token, { method: 'POST', body: JSON.stringify({ knowledge_base_id: selectedKb, ...queryForm, top_k: Number(queryForm.top_k) }) });
      setQueryResult(result); await refresh();
    } catch (err) { setError(err.message); }
  }
  async function runEvaluation(event) {
    event.preventDefault(); setError(''); setActiveEvaluation(null);
    try {
      const result = await request('/evaluations', token, {
        method: 'POST',
        body: JSON.stringify({
          knowledge_base_id: selectedKb,
          name: evalForm.name,
          cases: [{ question: evalForm.question, expected_answer: evalForm.expected_answer || null, candidate_answer: evalForm.candidate_answer || null }],
        }),
      });
      await refresh();
      const detail = await request(`/evaluations/${result.id}`, token);
      setActiveEvaluation(detail); flash('Evaluation completed.');
    } catch (err) { setError(err.message); }
  }
  async function openEvaluation(id) {
    setError('');
    try { setActiveEvaluation(await request(`/evaluations/${id}`, token)); }
    catch (err) { setError(err.message); }
  }

  if (!session) return <AuthScreen onAuthenticated={authenticated} initialMode={authMessage ? 'login' : 'register'} initialMessage={authMessage} />;

  const nav = [
    { id: 'overview', label: 'Overview', icon: Layers3 },
    { id: 'knowledge', label: 'Knowledge bases', icon: BookOpen },
    { id: 'query', label: 'RAG playground', icon: Sparkles },
    { id: 'evaluations', label: 'Evaluations', icon: Activity },
  ];

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark"><Workflow size={20} /></span> VectorStream</div>
      <div className="workspace-label">WORKSPACE</div>
      <div className="workspace-pill"><span className="workspace-dot" /><div><strong>{session.tenant?.name || 'Workspace'}</strong><small>{session.tenant?.slug || ''}</small></div></div>
      <nav className="main-nav">
        <p className="nav-caption">PLATFORM</p>
        {nav.map((item) => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => setPage(item.id)}><item.icon size={17} />{item.label}{page === item.id && <ChevronRight className="nav-chevron" size={15} />}</button>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="sidebar-note"><ShieldCheck size={17} /><div><strong>Tenant isolation</strong><span>Workspace-scoped data access</span></div></div>
        <button className="nav-item signout" onClick={signOut}><LogOut size={17} />Sign out</button>
      </div>
    </aside>

    <main className="main-area">
      <header className="topbar">
        <div><span className="breadcrumb">Workspace</span><ChevronRight size={14} /><strong>{nav.find((item) => item.id === page)?.label}</strong></div>
        <div className="topbar-right"><span className="status-indicator"><i /> API connected</span><div className="avatar">{(session.user?.full_name || 'U').slice(0, 1).toUpperCase()}</div></div>
      </header>
      <div className="page-content">
        {error && <div className="alert error page-alert"><AlertTriangle size={16} />{error}<button onClick={() => setError('')}>Dismiss</button></div>}
        {notice && <div className="alert success page-alert"><CheckCircle2 size={16} />{notice}</div>}
        {page === 'overview' && <>
          <div className="page-heading"><div><p className="eyebrow">SYSTEM OVERVIEW</p><h1>RAG quality at a glance</h1><p>Monitor the assets and evaluation activity in your workspace.</p></div><button className="secondary-button" onClick={refresh}><Activity size={16} />Refresh data</button></div>
          <div className="metric-grid">
            <MetricCard label="Knowledge bases" value={summary?.knowledge_bases ?? '—'} caption="Isolated collections" icon={Database} />
            <MetricCard label="Documents indexed" value={summary?.documents ?? '—'} caption="Source documents" icon={FileText} />
            <MetricCard label="Evaluation runs" value={summary?.evaluation_runs ?? '—'} caption="Recorded test runs" icon={Gauge} />
            <MetricCard label="Audit records" value={summary?.audit_records ?? '—'} caption="Answers inspected" icon={ShieldCheck} />
          </div>
          <div className="content-grid two-col">
            <section className="panel"><div className="panel-heading"><div><h3>Knowledge bases</h3><p>Your tenant's indexed collections</p></div><button className="text-button" onClick={() => setPage('knowledge')}>Manage <ArrowUpRight size={14} /></button></div>
              {knowledgeBases.length ? <div className="data-list">{knowledgeBases.slice(0, 5).map((kb) => <button key={kb.id} className="data-row" onClick={() => { setSelectedKb(kb.id); setPage('knowledge'); }}><span className="list-icon"><BookOpen size={17} /></span><span className="row-main"><strong>{kb.name}</strong><small>{kb.description || 'No description'}</small></span><span className="row-meta">{kb.document_count} docs</span><ChevronRight size={15} /></button>)}</div> : <EmptyState icon={Database} title="No knowledge bases yet" text="Create a collection, then add source documents to begin retrieval testing." action="Create knowledge base" onAction={() => setPage('knowledge')} />}
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Recent evaluations</h3><p>Latest test activity</p></div><button className="text-button" onClick={() => setPage('evaluations')}>View all <ArrowUpRight size={14} /></button></div>
              {evaluations.length ? <div className="data-list">{evaluations.slice(0, 5).map((item) => <button key={item.id} className="data-row" onClick={() => { setPage('evaluations'); openEvaluation(item.id); }}><span className="list-icon"><Activity size={17} /></span><span className="row-main"><strong>{item.name}</strong><small>{formatDate(item.created_at)}</small></span><span className="status-tag complete">{item.status}</span><ChevronRight size={15} /></button>)}</div> : <EmptyState icon={Gauge} title="No evaluation runs" text="Run a test case against a knowledge base to create your first audit report." action="Start an evaluation" onAction={() => setPage('evaluations')} />}
            </section>
          </div>
          <div className="info-strip"><CircleHelp size={18} /><div><strong>How to read the audit score</strong><p>Groundedness is a lexical overlap estimate between an answer and retrieved evidence. It is a screening signal, not proof that an answer is true.</p></div></div>
        </>}

        {page === 'knowledge' && <>
          <div className="page-heading"><div><p className="eyebrow">DATA MANAGEMENT</p><h1>Knowledge bases</h1><p>Create a tenant-scoped collection and index the text your RAG system should use.</p></div></div>
          <div className="content-grid kb-layout">
            <section className="panel"><div className="panel-heading"><div><h3>Your collections</h3><p>{knowledgeBases.length} total</p></div><span className="small-pill">Tenant scoped</span></div>
              {knowledgeBases.length ? <div className="kb-list">{knowledgeBases.map((kb) => <button key={kb.id} className={`kb-item ${selectedKb === kb.id ? 'selected' : ''}`} onClick={() => setSelectedKb(kb.id)}><span className="list-icon"><BookOpen size={17} /></span><span className="row-main"><strong>{kb.name}</strong><small>{kb.description || 'No description'}</small></span><span className="row-meta">{kb.document_count} docs</span></button>)}</div> : <p className="muted empty-inline">Your first collection will appear here.</p>}
              <div className="panel-divider" /><form className="form-stack compact" onSubmit={createKb}><h4><Plus size={16} />Create a knowledge base</h4><label>Name<input required minLength="2" value={kbForm.name} onChange={(e) => setKbForm({ ...kbForm, name: e.target.value })} placeholder="Product documentation" /></label><label>Description<textarea rows="2" value={kbForm.description} onChange={(e) => setKbForm({ ...kbForm, description: e.target.value })} placeholder="What content does this collection contain?" /></label><button className="primary-button" disabled={!kbForm.name.trim()}>Create collection</button></form>
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Index a document</h3><p>Add plain text or Markdown to a selected collection.</p></div><span className="small-pill">Text / Markdown</span></div>
              {!currentKb ? <div className="empty-inline">Create or select a knowledge base first.</div> : <><div className="selected-collection"><BookOpen size={17} /><div><small>SELECTED COLLECTION</small><strong>{currentKb.name}</strong></div></div><form className="form-stack compact" onSubmit={ingest}><label>Filename<input required value={documentForm.filename} onChange={(e) => setDocumentForm({ ...documentForm, filename: e.target.value })} /></label><label>Document content<textarea required minLength="20" rows="11" value={documentForm.content} onChange={(e) => setDocumentForm({ ...documentForm, content: e.target.value })} placeholder="Paste the source text you want to index. VectorStream splits it into overlapping chunks and creates Gemini embeddings when an API key is configured." /></label><div className="form-footnote">Content is chunked and stored in PostgreSQL + pgvector. Gemini Embedding is used when GEMINI_API_KEY is set; otherwise a deterministic local embedding fallback keeps the demo usable.</div><button className="primary-button" disabled={documentForm.content.trim().length < 20}>Index document <ArrowUpRight size={16} /></button></form><div className="panel-divider" /><div className="panel-heading"><div><h3>Indexed documents</h3><p>{documents.length} document(s) in this collection</p></div></div>{documents.length ? <div className="data-list">{documents.map((doc) => <div className="data-row" key={doc.id}><span className="list-icon"><FileText size={16} /></span><span className="row-main"><strong>{doc.filename}</strong><small>{doc.character_count.toLocaleString()} characters · {doc.chunk_count} chunks</small></span><span className={`status-tag ${doc.status === 'indexed' ? 'complete' : 'medium'}`}>{doc.status}</span></div>)}</div> : <p className="muted empty-inline">No source documents indexed yet.</p>}</>}
          </section>
          </div>
        </>}

        {page === 'query' && <>
          <div className="page-heading"><div><p className="eyebrow">RETRIEVAL LAB</p><h1>RAG playground</h1><p>Ask a question, inspect retrieved passages, and review the answer's evidence support.</p></div></div>
          <section className="panel query-panel"><div className="panel-heading"><div><h3><Sparkles size={17} /> Test a retrieval query</h3><p>Run against one knowledge base in your workspace.</p></div><span className="small-pill">{currentKb?.embedding_provider === 'gemini' ? 'Gemini + pgvector' : 'Local fallback + pgvector'}</span></div>
            <form className="form-stack" onSubmit={runQuery}><label>Knowledge base<select required value={selectedKb} onChange={(e) => setSelectedKb(e.target.value)}><option value="">Choose a collection</option>{knowledgeBases.map((kb) => <option key={kb.id} value={kb.id}>{kb.name}</option>)}</select></label><label>Question<textarea rows="3" required minLength="3" value={queryForm.question} onChange={(e) => setQueryForm({ ...queryForm, question: e.target.value })} placeholder="What does the source material say about...?" /></label><div className="inline-fields"><label>Top-k passages<input type="number" min="1" max="20" value={queryForm.top_k} onChange={(e) => setQueryForm({ ...queryForm, top_k: e.target.value })} /></label><button className="primary-button" disabled={!selectedKb || queryForm.question.trim().length < 3}><Search size={16} />Run retrieval</button></div></form>
          </section>
          {queryResult && <div className="results-grid"><section className="panel"><div className="panel-heading"><div><h3>Answer preview</h3><p>Generated by Gemini when configured; otherwise the local extractive fallback is used.</p></div><span className="small-pill">{queryResult.answer_mode}</span></div><div className="answer-box">{queryResult.answer}</div><div className="audit-summary"><div className="audit-head"><span>Groundedness estimate</span><strong>{Math.round(queryResult.audit.answer_groundedness * 100)}%</strong></div><div className="meter"><span style={{ width: `${queryResult.audit.answer_groundedness * 100}%` }} /></div><div className="audit-foot"><span className={`risk-dot ${queryResult.audit.risk_level}`} />{queryResult.audit.risk_level} risk · {Math.round(queryResult.audit.hallucination_risk * 100)}% unsupported-term estimate</div>{queryResult.audit.unsupported_terms.length > 0 && <p className="unsupported"><strong>Unsupported terms (lexical):</strong> {queryResult.audit.unsupported_terms.join(', ')}</p>}{queryResult.audit.unsupported_claims?.length > 0 && <p className="unsupported"><strong>Unsupported claims (Gemini judge):</strong> {queryResult.audit.unsupported_claims.join(' · ')}</p>}{queryResult.audit.contradictions?.length > 0 && <p className="unsupported"><strong>Potential contradictions:</strong> {queryResult.audit.contradictions.join(' · ')}</p>}{queryResult.audit.judge_reasoning && <p className="form-footnote"><strong>Audit rationale:</strong> {queryResult.audit.judge_reasoning}</p>}</div></section>
            <section className="panel"><div className="panel-heading"><div><h3>Retrieved evidence</h3><p>{queryResult.sources.length} passages returned</p></div></div>{queryResult.sources.length ? <div className="source-list">{queryResult.sources.map((source, index) => <article className="source-card" key={`${source.document_id}-${source.chunk_index}`}><div className="source-meta"><strong>Source {index + 1} · {source.filename}</strong><span>{Math.round(source.similarity * 100)}% similarity</span></div><p>{source.content}</p><small>Chunk {source.chunk_index}</small></article>)}</div> : <EmptyState icon={FileText} title="No passages retrieved" text="Add documents to this knowledge base and retry." />}</section>
          </div>}
        </>}

        {page === 'evaluations' && <>
          <div className="page-heading"><div><p className="eyebrow">QUALITY ASSURANCE</p><h1>Evaluation & hallucination audit</h1><p>Run repeatable test cases against retrieved context and inspect unsupported answer terms.</p></div></div>
          <div className="content-grid eval-layout">
            <section className="panel"><div className="panel-heading"><div><h3><Gauge size={17} /> Create evaluation run</h3><p>One test case per run in this starter UI. API supports up to 100.</p></div></div>
              <form className="form-stack compact" onSubmit={runEvaluation}><label>Knowledge base<select required value={selectedKb} onChange={(e) => setSelectedKb(e.target.value)}><option value="">Choose a collection</option>{knowledgeBases.map((kb) => <option key={kb.id} value={kb.id}>{kb.name}</option>)}</select></label><label>Run name<input required value={evalForm.name} onChange={(e) => setEvalForm({ ...evalForm, name: e.target.value })} /></label><label>Test question<textarea rows="3" required value={evalForm.question} onChange={(e) => setEvalForm({ ...evalForm, question: e.target.value })} placeholder="What should the RAG system answer?" /></label><label>Expected answer <span className="optional">(for context relevance)</span><textarea rows="3" value={evalForm.expected_answer} onChange={(e) => setEvalForm({ ...evalForm, expected_answer: e.target.value })} placeholder="Known correct answer from your reference material" /></label><label>Candidate answer to audit <span className="optional">(optional)</span><textarea rows="3" value={evalForm.candidate_answer} onChange={(e) => setEvalForm({ ...evalForm, candidate_answer: e.target.value })} placeholder="Paste an answer from the system under test. Leave blank to audit the answer generated by the configured pipeline." /></label><button className="primary-button" disabled={!selectedKb || evalForm.question.trim().length < 3}>Run evaluation <ArrowUpRight size={16} /></button></form>
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Evaluation history</h3><p>Most recent runs in this tenant</p></div><span className="small-pill">{evaluations.length} runs</span></div>
              {evaluations.length ? <div className="data-list">{evaluations.map((item) => <button key={item.id} className={`data-row ${activeEvaluation?.id === item.id ? 'chosen' : ''}`} onClick={() => openEvaluation(item.id)}><span className="list-icon"><Activity size={17} /></span><span className="row-main"><strong>{item.name}</strong><small>{formatDate(item.created_at)}</small></span><span className="row-meta">{item.case_count} cases</span><ChevronRight size={15} /></button>)}</div> : <EmptyState icon={Gauge} title="Nothing evaluated yet" text="Create a run to establish your first retrieval and answer quality baseline." />}
            </section>
          </div>
          {activeEvaluation && <section className="panel evaluation-detail"><div className="panel-heading"><div><p className="eyebrow">AUDIT REPORT</p><h3>{activeEvaluation.name}</h3><p>{formatDate(activeEvaluation.created_at)} · {activeEvaluation.case_count} test case(s)</p></div><span className="status-tag complete">{activeEvaluation.status}</span></div>
            <div className="metric-grid four-metrics">
              <MetricCard label="Retrieval hit rate" value={formatPercent(activeEvaluation.metrics.retrieval_hit_rate)} caption="Cases with retrieved sources" icon={Search} />
              <MetricCard label="Context relevance" value={formatPercent(activeEvaluation.metrics.context_relevance)} caption="Expected-answer term coverage" icon={BookOpen} />
              <MetricCard label="Answer groundedness" value={formatPercent(activeEvaluation.metrics.answer_groundedness)} caption="Candidate terms supported" icon={ShieldCheck} />
              <MetricCard label="Hallucination estimate" value={formatPercent(activeEvaluation.metrics.hallucination_rate_estimate)} caption="Unsupported-term estimate" icon={AlertTriangle} />
            </div>
            <div className="method-note"><AlertTriangle size={16} /><span>{activeEvaluation.metrics.interpretation} Scoring: {activeEvaluation.metrics.scoring_method}.</span></div>
            <div className="case-table-wrap"><table className="case-table"><thead><tr><th>Case</th><th>Retrieval</th><th>Context relevance</th><th>Groundedness</th><th>Risk</th></tr></thead><tbody>{(activeEvaluation.metrics.cases || []).map((item) => <tr key={item.case}><td>#{item.case}<small>{item.question}</small></td><td>{item.retrieval_hit ? 'Hit' : 'Miss'}</td><td>{formatPercent(item.context_relevance)}</td><td>{formatPercent(item.answer_groundedness)}</td><td><span className={`status-tag ${item.risk_level}`}>{item.risk_level}</span></td></tr>)}</tbody></table></div>
            {(activeEvaluation.records || []).map((record) => <div key={record.id} className="record-details"><h4>Audit details</h4><p><strong>Question:</strong> {record.question}</p>{record.candidate_answer && <p><strong>Candidate answer:</strong> {record.candidate_answer}</p>}<p><strong>Unsupported terms:</strong> {record.metrics.unsupported_terms?.join(', ') || 'None detected by lexical check'}</p>{record.metrics.unsupported_claims?.length > 0 && <p><strong>Unsupported claims:</strong> {record.metrics.unsupported_claims.join(' · ')}</p>}{record.metrics.contradictions?.length > 0 && <p><strong>Potential contradictions:</strong> {record.metrics.contradictions.join(' · ')}</p>}{record.metrics.judge_reasoning && <p><strong>Judge rationale:</strong> {record.metrics.judge_reasoning}</p>}</div>)}
          </section>}
        </>}
        {loading && <div className="loading-line">Syncing workspace data…</div>}
        <footer className="page-footer"><span>VectorStream v0.2.0</span><span>Gemini integration + pgvector · tenant-scoped API</span></footer>
      </div>
    </main>
  </div>;
}

function formatPercent(value) { return value === null || value === undefined ? '—' : `${Math.round(value * 100)}%`; }

function EmptyState({ icon: Icon, title, text, action, onAction }) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={21} /></span><strong>{title}</strong><p>{text}</p>{action && <button className="text-button" onClick={onAction}>{action} <ArrowUpRight size={14} /></button>}</div>;
}

export default App;
