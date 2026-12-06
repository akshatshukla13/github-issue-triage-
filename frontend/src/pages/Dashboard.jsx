import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import StatCard from '../components/common/StatCard'
import { getGitHubStatus, getModels, getQueue, getStats } from '../api/triageApi'
import { useFetch } from '../hooks/useFetch'
import { pct } from '../utils/format'

export default function Dashboard() {
  const stats = useFetch(getStats)
  const models = useFetch(getModels)
  const queue = useFetch(() => getQueue('pending'))
  const gh = useFetch(getGitHubStatus)
  if (stats.loading || models.loading) return <p className="muted">Loading dashboard...</p>
  if (stats.error) return <p className="error">Backend not reachable: {stats.error}. Is FastAPI running on port 8000?</p>
  const full = stats.data.full_dataset_notebook
  const labelData = Object.entries(full.label_distribution).map(([kind, count]) => ({ kind, count }))
  const modelData = models.data.metrics.map(m => ({ model: m.model, accuracy: +(m.accuracy * 100).toFixed(2) }))
  return (
    <div>
      <h1>Dashboard</h1>
      <p className="muted">ML triage for kubernetes/kubernetes issues: predict the issue type
        (kind/*) and flag likely duplicates. Pipeline from the original notebook:
        clean text, TF-IDF (3,000 features, bigrams), Random Forest, cosine-similarity duplicates.</p>
      <div className="grid stats-grid">
        <StatCard label="Issues in full dataset" value={full.total_issues.toLocaleString()} sub={full.cleaned_issues.toLocaleString() + ' after cleaning'} />
        <StatCard label="Labelled (kind/*)" value={pct(full.labelled_share_pct / 100)} sub={full.labelled_issues.toLocaleString() + ' issues'} />
        <StatCard label="Best model accuracy" value={pct(0.8928)} sub="Random Forest, held-out test" />
        <StatCard label="Duplicate pairs >= 0.65" value={full.duplicate_pairs_at_0_65.toLocaleString()} sub="cosine similarity, full dataset" />
        <StatCard label="Loaded in this server" value={stats.data.loaded_issues} sub={stats.data.loaded_dataset + ', trained on ' + stats.data.trained_on_labelled + ' labelled'} />
        <StatCard label="Waiting in triage queue" value={queue.data ? queue.data.counts.pending : '-'}
          sub={queue.data ? queue.data.counts.confirmed + ' confirmed, ' + queue.data.counts.corrected + ' corrected' : '...'} />
        <StatCard label="Repos synced from GitHub" value={gh.data ? Object.keys(gh.data.synced_repos).length : '-'}
          sub={gh.data ? Object.entries(gh.data.synced_repos).map(([r, n]) => r + ': ' + n).join(', ') || 'none yet' : '...'} />
      </div>
      <div className="grid two-col">
        <div className="card">
          <h3>Label distribution (full dataset)</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={labelData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="kind" angle={-25} textAnchor="end" height={60} />
              <YAxis /><Tooltip />
              <Bar dataKey="count" fill="#2f81f7" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3>Model accuracy (full dataset)</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={modelData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="model" angle={-25} textAnchor="end" height={60} />
              <YAxis domain={[75, 95]} /><Tooltip />
              <Bar dataKey="accuracy" fill="#3fb950" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
