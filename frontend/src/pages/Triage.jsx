import { useState } from 'react'
import KindBadge from '../components/common/KindBadge'
import { triageIssue } from '../api/triageApi'
import { SAMPLE_ISSUES } from '../utils/constants'
import { pct } from '../utils/format'

export default function Triage() {
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [threshold, setThreshold] = useState(0.65)
  const [model, setModel] = useState('Random Forest')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const run = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try { setResult(await triageIssue({ title, body, threshold, model })) }
    catch (err) { setError(err.response?.data?.detail || err.message) }
    finally { setBusy(false) }
  }

  return (
    <div>
      <h1>Triage an Issue</h1>
      <p className="muted">Same as the notebook demo: raw text in, predicted type + likely duplicates out.</p>
      <div className="chips">
        {SAMPLE_ISSUES.map(s => (
          <button key={s.label} className="chip" onClick={() => { setTitle(s.title); setBody(s.body) }}>{s.label}</button>
        ))}
      </div>
      <form className="card form" onSubmit={run}>
        <label>Title<input value={title} onChange={e => setTitle(e.target.value)} required minLength={3}
          placeholder="kubelet panic on arm64: kubeadm init failed" /></label>
        <label>Body<textarea rows={7} value={body} onChange={e => setBody(e.target.value)}
          placeholder="What happened? Steps to reproduce, expected behaviour..." /></label>
        <label>Model
          <select value={model} onChange={e => setModel(e.target.value)}>
            <option>Random Forest</option>
            <option>SVM (Linear)</option>
            <option>Logistic Regression</option>
            <option>Naive Bayes</option>
          </select></label>
        <p className="muted">Random Forest is the notebook's accuracy pick on full issues.
          The notebook also warns short texts confuse it: for a title-only issue,
          SVM / Logistic Regression often read it better. All 4 run live here, compare them.</p>
        <label>Duplicate threshold: {threshold}
          <input type="range" min="0.3" max="0.95" step="0.05" value={threshold}
            onChange={e => setThreshold(parseFloat(e.target.value))} /></label>
        <button className="primary" disabled={busy}>{busy ? 'Triaging...' : 'Predict type + find duplicates'}</button>
        {error && <p className="error">{String(error)}</p>}
      </form>

      {result && (
        <div className="card">
          <h3>Prediction: <KindBadge kind={result.predicted_kind} /> confidence {pct(result.confidence)}
            <span className="muted"> by {result.model_used}</span></h3>
          <div>
            {Object.entries(result.probabilities).map(([k, p]) => (
              <div key={k} className="prob-row">
                <span className="prob-name">{k}</span>
                <div className="prob-bar"><div style={{ width: pct(p) }} /></div>
                <span>{pct(p)}</span>
              </div>
            ))}
          </div>
          {result.top_terms.length > 0 && <p className="muted">Strongest words: {result.top_terms.join(', ')}</p>}
          <h4>Likely duplicates (score &gt;= {result.threshold})</h4>
          {result.duplicates.length === 0 ? <p className="muted">None above threshold. Closest matches:</p> : null}
          <ul className="dup-list">
            {(result.duplicates.length ? result.duplicates : result.similar).map((d, i) => (
              <li key={i}><span className="score">{d.score.toFixed(3)}</span> #{d.number} {d.title}</li>
            ))}
          </ul>
          <p className="muted">Saved to History (id {result.history_id}).</p>
        </div>
      )}
    </div>
  )
}
