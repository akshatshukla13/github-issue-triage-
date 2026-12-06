import { useState } from 'react'
import KindBadge from '../components/common/KindBadge'
import { applyGitHubLabels, fetchGitHubIssue, getGitHubStatus, syncGitHubRepo } from '../api/triageApi'
import { useFetch } from '../hooks/useFetch'
import { pct } from '../utils/format'

export default function GitHub() {
  const status = useFetch(getGitHubStatus)
  const [url, setUrl] = useState('https://github.com/kubernetes/kubernetes/issues/113766')
  const [fetched, setFetched] = useState(null)
  const [sync, setSync] = useState({ owner: 'kubernetes', repo: 'kubernetes', max_issues: 25, state: 'all' })
  const [syncResult, setSyncResult] = useState(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [labelMsg, setLabelMsg] = useState('')

  const doFetch = async (e) => {
    e.preventDefault(); setBusy('fetch'); setError(''); setLabelMsg('')
    try { setFetched(await fetchGitHubIssue({ url })) }
    catch (err) { setError(err.response?.data?.detail || err.message) }
    finally { setBusy('') }
  }

  const doSync = async (e) => {
    e.preventDefault(); setBusy('sync'); setError('')
    try { setSyncResult(await syncGitHubRepo({ ...sync, max_issues: Number(sync.max_issues), triage: true })) }
    catch (err) { setError(err.response?.data?.detail || err.message) }
    finally { setBusy('') }
  }

  const doApply = async () => {
    if (!fetched) return
    setLabelMsg('')
    const [owner, repo] = fetched.issue.repo.split('/')
    try {
      const r = await applyGitHubLabels({ owner, repo, number: fetched.issue.number,
        labels: ['kind/' + fetched.triage.predicted_kind] })
      setLabelMsg('Applied on GitHub: ' + r.applied_labels.join(', '))
    } catch (err) {
      setLabelMsg(err.response?.data?.detail || err.message)
    }
  }

  return (
    <div>
      <h1>GitHub — work on real issues</h1>
      <p className="muted">Fetch a live issue from any public repo, triage it, review it in the
        Queue, and (with a token) push the predicted label back to GitHub.</p>

      <div className="card">
        <h3>Connection</h3>
        {status.loading ? <p className="muted">Checking...</p> : status.error
          ? <p className="error">{status.error}</p>
          : <p>Token configured: <strong>{status.data.token_configured ? 'yes' : 'no'}</strong>
              <span className="muted"> — {status.data.rate_note}</span><br />
              Synced repos: {Object.keys(status.data.synced_repos).length === 0
                ? <span className="muted">none yet</span>
                : Object.entries(status.data.synced_repos).map(([r, n]) => r + ' (' + n + ')').join(', ')}<br />
              <span className="muted">Webhook for auto-triage of new issues: POST {status.data.webhook_url}
                (secret {status.data.webhook_secret_configured ? 'set' : 'not set'})</span></p>}
      </div>

      <form className="card form" onSubmit={doFetch}>
        <h3>1. Triage a real issue by URL</h3>
        <label>Issue URL<input value={url} onChange={e => setUrl(e.target.value)} required /></label>
        <button className="primary" disabled={busy === 'fetch'}>
          {busy === 'fetch' ? 'Fetching + triaging...' : 'Fetch + triage'}</button>
      </form>

      {fetched && (
        <div className="card">
          <h3>#{fetched.issue.number} {fetched.issue.title}</h3>
          <p className="muted">{fetched.issue.repo} | {fetched.issue.state} | actual label:{' '}
            {fetched.issue.actual_kind ? <KindBadge kind={fetched.issue.actual_kind} /> : 'none'} |{' '}
            <a href={fetched.issue.html_url} target="_blank" rel="noreferrer">open on GitHub</a></p>
          <p>Predicted: <KindBadge kind={fetched.triage.predicted_kind} /> confidence {pct(fetched.triage.confidence)}
            <span className="muted"> by {fetched.triage.model_used}, saved to the review Queue (id {fetched.triage.queue_id})</span></p>
          {fetched.triage.duplicates.length > 0 && (
            <><h4>Likely duplicates</h4>
            <ul className="dup-list">{fetched.triage.duplicates.map((d, i) => (
              <li key={i}><span className="score">{d.score.toFixed(3)}</span> #{d.number} {d.title}</li>))}</ul></>
          )}
          <button className="chip" onClick={doApply}>
            Apply label kind/{fetched.triage.predicted_kind} on GitHub</button>
          {labelMsg && <p className="muted">{labelMsg}</p>}
        </div>
      )}

      <form className="card form" onSubmit={doSync}>
        <h3>2. Sync a repo's recent issues</h3>
        <p className="muted">Pulls issues into the local database, adds them to the duplicate-search
          corpus, and triages every one into the review Queue.</p>
        <div className="row-form">
          <label>Owner<input value={sync.owner} onChange={e => setSync({ ...sync, owner: e.target.value })} required /></label>
          <label>Repo<input value={sync.repo} onChange={e => setSync({ ...sync, repo: e.target.value })} required /></label>
          <label>How many<input type="number" min="1" max="500" value={sync.max_issues}
            onChange={e => setSync({ ...sync, max_issues: e.target.value })} /></label>
          <label>State<select value={sync.state} onChange={e => setSync({ ...sync, state: e.target.value })}>
            <option value="all">all</option><option value="open">open</option><option value="closed">closed</option>
          </select></label>
        </div>
        <button className="primary" disabled={busy === 'sync'}>
          {busy === 'sync' ? 'Syncing + triaging...' : 'Sync + triage all'}</button>
        {syncResult && <p>Fetched {syncResult.fetched} issues from {syncResult.repo}:{' '}
          {syncResult.added_to_corpus} new in corpus, {syncResult.queued_for_review} sent to the Queue.</p>}
      </form>
      {error && <p className="error">{String(error)}</p>}
    </div>
  )
}
