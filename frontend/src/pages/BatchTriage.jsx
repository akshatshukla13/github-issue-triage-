import { useState } from 'react'
import KindBadge from '../components/common/KindBadge'
import { triageBatch } from '../api/triageApi'
import { pct } from '../utils/format'

export default function BatchTriage() {
  const [data, setData] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const onFile = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setBusy(true); setError('')
    try { setData(await triageBatch(file)) }
    catch (err) { setError(err.response?.data?.detail || err.message) }
    finally { setBusy(false) }
  }

  const download = () => {
    const rows = [['title', 'predicted_kind', 'confidence', 'duplicate_count'],
      ...data.results.map(r => [JSON.stringify(r.title), r.predicted_kind, r.confidence, r.duplicate_count])]
    const blob = new Blob([rows.map(r => r.join(',')).join('\n')], { type: 'text/csv' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob); a.download = 'triage_results.csv'; a.click()
  }

  return (
    <div>
      <h1>Batch Triage (CSV)</h1>
      <p className="muted">Upload a CSV with <code>title,body</code> columns and triage every row at once.
        Extra feature vs the notebook, useful for backlog clean-ups.</p>
      <div className="card form">
        <input type="file" accept=".csv" onChange={onFile} />
        {busy && <p className="muted">Triaging...</p>}
        {error && <p className="error">{String(error)}</p>}
      </div>
      {data && (
        <div className="card">
          <h3>{data.rows} issues triaged <button className="chip" onClick={download}>Download results CSV</button></h3>
          <table>
            <thead><tr><th>Title</th><th>Predicted</th><th>Confidence</th><th>Duplicates</th></tr></thead>
            <tbody>{data.results.map((r, i) => (
              <tr key={i}><td>{r.title}</td><td><KindBadge kind={r.predicted_kind} /></td>
                <td>{pct(r.confidence)}</td><td>{r.duplicate_count}</td></tr>))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
