import KindBadge from '../components/common/KindBadge'
import { clearHistory, getHistory } from '../api/triageApi'
import { useFetch } from '../hooks/useFetch'
import { pct, shortDate } from '../utils/format'
import { useState } from 'react'

export default function History() {
  const [tick, setTick] = useState(0)
  const { data, loading, error } = useFetch(getHistory, [tick])
  if (loading) return <p className="muted">Loading history...</p>
  if (error) return <p className="error">{error}</p>
  return (
    <div>
      <h1>Prediction History</h1>
      <p className="muted">Every triage run through this app, stored in the backend SQLite database.</p>
      <button className="chip danger" onClick={async () => { await clearHistory(); setTick(tick + 1) }}>
        Clear history</button>
      <div className="card">
        {data.items.length === 0 && <p className="muted">Nothing yet. Triage an issue first.</p>}
        {data.items.map(h => (
          <div key={h.id} className="issue-row">
            <div>{h.title} <KindBadge kind={h.predicted_kind} /> {pct(h.confidence)}</div>
            <div className="muted">{shortDate(h.created_at)} | {h.duplicates.length} likely duplicates</div>
          </div>
        ))}
      </div>
    </div>
  )
}
