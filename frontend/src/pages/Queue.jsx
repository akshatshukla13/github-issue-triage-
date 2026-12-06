import { useEffect, useState } from 'react'
import KindBadge from '../components/common/KindBadge'
import { decideQueueItem, getQueue } from '../api/triageApi'
import { KINDS } from '../utils/constants'
import { pct } from '../utils/format'

const FILTERS = ['', 'pending', 'confirmed', 'corrected', 'dismissed']

export default function Queue() {
  const [filter, setFilter] = useState('pending')
  const [data, setData] = useState(null)
  const [tick, setTick] = useState(0)
  const [correctFor, setCorrectFor] = useState(null)
  const [correctKind, setCorrectKind] = useState('bug')

  useEffect(() => {
    getQueue(filter || undefined).then(setData)
  }, [filter, tick])

  if (!data) return <p className="muted">Loading queue...</p>

  const act = async (id, payload) => {
    await decideQueueItem(id, payload)
    setCorrectFor(null)
    setTick(tick + 1)
  }

  return (
    <div>
      <h1>Triage Queue — human in the loop</h1>
      <p className="muted">Every GitHub issue the app triages lands here. Confirm what the model
        got right, correct what it got wrong (corrections export as training data), dismiss the rest.</p>
      <div className="chips">
        <span className="chip">pending: {data.counts.pending}</span>
        <span className="chip">confirmed: {data.counts.confirmed}</span>
        <span className="chip">corrected: {data.counts.corrected}</span>
        <span className="chip">dismissed: {data.counts.dismissed}</span>
        <a className="chip" href="/api/v1/queue/export-corrections" style={{ textDecoration: 'none' }}>
          Export corrections CSV</a>
      </div>
      <div className="chips">
        {FILTERS.map(f => (
          <button key={f || 'all'} className="chip" onClick={() => setFilter(f)}
            style={filter === f ? { borderColor: '#2f81f7', color: '#2f81f7' } : {}}>
            {f || 'all'}</button>
        ))}
      </div>

      <div className="card">
        {data.items.length === 0 && <p className="muted">Nothing here. Sync a repo or fetch an
          issue on the GitHub page and it will appear.</p>}
        {data.items.map(it => (
          <div key={it.id} className="issue-row">
            <div>
              {it.repo && <span className="muted">{it.repo} </span>}
              {it.number ? <strong>#{it.number}</strong> : null} {it.title}{' '}
              <KindBadge kind={it.predicted_kind} /> {pct(it.confidence)}
              {it.status === 'corrected' && <span className="muted"> → corrected to </span>}
              {it.status === 'corrected' && <KindBadge kind={it.corrected_kind} />}
              <span className="badge grey" style={{ marginLeft: 8 }}>{it.status}</span>
            </div>
            <div className="muted">{it.duplicates.length} likely duplicates
              {it.duplicates.length > 0 && ': ' + it.duplicates.map(d => '#' + d.number + ' (' + d.score.toFixed(2) + ')').join(', ')}</div>
            {it.status === 'pending' && (
              <div className="chips">
                <button className="chip" onClick={() => act(it.id, { action: 'confirm' })}>Confirm</button>
                <button className="chip" onClick={() => { setCorrectFor(it.id); setCorrectKind(it.predicted_kind) }}>
                  Correct...</button>
                <button className="chip danger" onClick={() => act(it.id, { action: 'dismiss' })}>Dismiss</button>
              </div>
            )}
            {correctFor === it.id && (
              <div className="chips">
                <select value={correctKind} onChange={e => setCorrectKind(e.target.value)}>
                  {KINDS.map(k => <option key={k} value={k}>{k}</option>)}
                </select>
                <button className="chip" onClick={() => act(it.id, { action: 'correct', corrected_kind: correctKind })}>
                  Save correction</button>
                <button className="chip" onClick={() => setCorrectFor(null)}>Cancel</button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
