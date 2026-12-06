import { useEffect, useState } from 'react'
import { getDuplicatePairs } from '../api/triageApi'

export default function Duplicates() {
  const [threshold, setThreshold] = useState(0.65)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getDuplicatePairs(threshold).then(setData).catch(e => setError(e.message))
  }, [threshold])

  return (
    <div>
      <h1>Duplicate Explorer</h1>
      <p className="muted">Cosine similarity between TF-IDF vectors of every pair in the loaded dataset.
        The notebook chose 0.65 as the elbow of the flag-rate curve: on the full dataset that flags 6,652 pairs.</p>
      <div className="card form">
        <label>Threshold: {threshold}
          <input type="range" min="0.5" max="0.99" step="0.01" value={threshold}
            onChange={e => setThreshold(parseFloat(e.target.value))} /></label>
        {data && <p><strong>{data.total_pairs.toLocaleString()}</strong> pairs at or above {data.threshold} in the loaded dataset (top {data.pairs.length} shown)</p>}
        {error && <p className="error">{error}</p>}
      </div>
      <div className="card">
        {data && data.pairs.map((p, i) => (
          <div key={i} className="pair">
            <span className="score">{p.score.toFixed(3)}</span>
            <div>
              <div>#{p.issue_a.number} {p.issue_a.title}</div>
              <div>#{p.issue_b.number} {p.issue_b.title}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
