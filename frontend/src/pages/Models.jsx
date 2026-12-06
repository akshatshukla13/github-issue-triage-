import { useState } from 'react'
import { getConfusionMatrix, getModels, selectModel } from '../api/triageApi'
import { useFetch } from '../hooks/useFetch'
import { pct } from '../utils/format'

export default function Models() {
  const models = useFetch(getModels)
  const cm = useFetch(getConfusionMatrix)
  const [pick, setPick] = useState(null)

  if (models.loading || cm.loading) return <p className="muted">Loading models...</p>
  if (models.error) return <p className="error">{models.error}</p>

  const max = Math.max(...cm.data.matrix.flat())
  return (
    <div>
      <h1>Model Comparison</h1>
      <p className="muted">{models.data.note}</p>
      <div className="card">
        <table>
          <thead><tr><th>Model</th><th>Accuracy</th><th>F1 (weighted)</th><th>Train (s)</th>
            <th>CV F1 mean</th><th>CV F1 std</th><th>CV time (s)</th></tr></thead>
          <tbody>{models.data.metrics.map(m => (
            <tr key={m.model} className={m.model === 'Random Forest' ? 'highlight' : ''}>
              <td>{m.model}</td><td>{pct(m.accuracy, 2)}</td><td>{m.f1.toFixed(4)}</td>
              <td>{m.train_s}</td><td>{m.cv_f1_mean.toFixed(4)}</td>
              <td>{m.cv_f1_std.toFixed(4)}</td><td>{m.cv_time_s}</td></tr>))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Model selection rule (notebook section 6)</h3>
        <div className="chips">
          {['accuracy', 'speed', 'balanced'].map(p => (
            <button key={p} className="chip" onClick={async () => setPick(await selectModel(p))}>
              priority = {p}</button>
          ))}
        </div>
        {pick && <p>Selected: <strong>{pick.selected_model}</strong></p>}
        <p className="muted">accuracy: highest CV F1. speed: fastest within 0.03 F1 of best.
          balanced: best F1 per second of CV time.</p>
      </div>

      <div className="card">
        <h3>Confusion matrix: Random Forest (held-out test)</h3>
        <div className="cm-wrap">
          <table className="cm">
            <thead><tr><th>actual \ pred</th>{cm.data.labels.map(l => <th key={l}>{l}</th>)}</tr></thead>
            <tbody>{cm.data.matrix.map((row, i) => (
              <tr key={i}><th>{cm.data.labels[i]}</th>{row.map((v, j) => (
                <td key={j} style={{ background: 'rgba(47,129,247,' + (0.08 + 0.85 * v / max) + ')',
                  color: v / max > 0.45 ? '#fff' : 'inherit' }}>{v}</td>))}
              </tr>))}
            </tbody>
          </table>
        </div>
        <table>
          <thead><tr><th>Class</th><th>Precision</th><th>Recall</th><th>F1</th><th>Support</th></tr></thead>
          <tbody>{cm.data.class_report.map(c => (
            <tr key={c.kind}><td>{c.kind}</td><td>{c.precision}</td><td>{c.recall}</td>
              <td>{c.f1}</td><td>{c.support}</td></tr>))}
          </tbody>
        </table>
        <p className="muted">Honest read: documentation and regression score 0. They have only
          90 and 12 labelled examples in 9,862 issues, so the model almost never predicts them.</p>
      </div>
    </div>
  )
}
