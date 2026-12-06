import { useEffect, useRef, useState } from 'react'
import { generatorDownloadUrl, getGeneratorJob, startGeneratorJob } from '../api/triageApi'
import { pct } from '../utils/format'

export default function Generator() {
  const [repo, setRepo] = useState('https://github.com/kubernetes/kubernetes')
  const [maxIssues, setMaxIssues] = useState(500)
  const [prefix, setPrefix] = useState('')
  const [job, setJob] = useState(null)
  const [error, setError] = useState('')
  const timer = useRef(null)

  const poll = (id) => {
    timer.current = setInterval(async () => {
      try {
        const j = await getGeneratorJob(id)
        setJob(j)
        if (j.status === 'done' || j.status === 'error') clearInterval(timer.current)
      } catch (e) { /* keep polling; backend may be busy training */ }
    }, 2500)
  }

  useEffect(() => () => clearInterval(timer.current), [])

  const start = async (e) => {
    e.preventDefault(); setError(''); setJob(null)
    try {
      const j = await startGeneratorJob({
        repo, max_issues: Number(maxIssues),
        label_prefix: prefix || null, min_label_examples: 15
      })
      setJob(j); poll(j.id)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    }
  }

  const m = job?.metrics
  return (
    <div>
      <h1>Bot Generator — turn any repo into a triage bot</h1>
      <p className="muted">Give a repo link. The app fetches that repo's issues from GitHub,
        learns <em>its</em> label scheme, trains a model on it, and packages a ready bot:
        a workflow file + bot script + the trained model. Add those files to the repo,
        enable Issues + Actions there, and new issues get triaged automatically.</p>

      <form className="card form" onSubmit={start}>
        <label>Repository link or owner/repo
          <input value={repo} onChange={e => setRepo(e.target.value)} required
            placeholder="https://github.com/kubernetes/kubernetes" /></label>
        <div className="row-form">
          <label>Max issues to learn from
            <select value={maxIssues} onChange={e => setMaxIssues(e.target.value)}>
              <option value="300">300 (quick test)</option>
              <option value="500">500</option>
              <option value="1000">1000</option>
              <option value="2000">2000</option>
              <option value="5000">5000 (best model, slower)</option>
            </select></label>
          <label>Label prefix (optional)
            <input value={prefix} onChange={e => setPrefix(e.target.value)}
              placeholder="e.g. kind/ — empty = auto-detect type labels" /></label>
        </div>
        <button className="primary" disabled={job && (job.status === 'queued' || job.status === 'running')}>
          Generate bot package</button>
        {error && <p className="error">{String(error)}</p>}
      </form>

      {job && (
        <div className="card">
          <h3>{job.repo}</h3>
          <p>Status: <strong>{job.status}</strong> — {job.stage}</p>
          {job.status === 'error' && <p className="error">{job.error}</p>}
          {m && (
            <>
              <p>Mode: <strong>{m.mode}</strong>
                {m.mode === 'classifier' && m.accuracy !== null &&
                  <> | holdout accuracy <strong>{pct(m.accuracy)}</strong></>}
                {' '}| {m.issues_used} issues used | {m.labelled_examples} labelled examples
                | trained {String(m.trained_at).slice(0, 10)}</p>
              {m.mode === 'duplicates-only' && <p className="muted">{m.reason}. The package
                still includes a working duplicate-detection bot.</p>}
              {m.classes?.length > 0 && (
                <table>
                  <thead><tr><th>Label the bot predicts</th><th>Training examples</th></tr></thead>
                  <tbody>{m.classes.map(c => (
                    <tr key={c.label}><td>{c.label}</td><td>{c.examples}</td></tr>))}
                  </tbody>
                </table>
              )}
              <p><a className="chip" style={{ textDecoration: 'none' }}
                    href={generatorDownloadUrl(job.id)}>
                Download {m.zip_name}</a></p>
              <p className="muted">Unzip, copy <code>.github/workflows/</code> and <code>bot/</code>
                into {job.repo}, commit + push, enable Issues + Actions in that repo.
                Every new issue there will get a bot comment + predicted label.</p>
            </>
          )}
        </div>
      )}
    </div>
  )
}
