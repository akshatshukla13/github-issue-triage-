import { useEffect, useState } from 'react'
import KindBadge from '../components/common/KindBadge'
import { getIssues } from '../api/triageApi'
import { KINDS } from '../utils/constants'
import { shortDate } from '../utils/format'

export default function Issues() {
  const [search, setSearch] = useState('')
  const [kind, setKind] = useState('')
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)

  useEffect(() => {
    getIssues({ search, kind: kind || undefined, page, page_size: 15 }).then(setData)
  }, [search, kind, page])

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  return (
    <div>
      <h1>Issues Explorer</h1>
      <p className="muted">Browse and search the dataset loaded in the backend.</p>
      <div className="card form row-form">
        <input placeholder="Search title / body..." value={search}
          onChange={e => { setSearch(e.target.value); setPage(1) }} />
        <select value={kind} onChange={e => { setKind(e.target.value); setPage(1) }}>
          <option value="">All kinds</option>
          {KINDS.map(k => <option key={k} value={k}>{k}</option>)}
        </select>
      </div>
      <div className="card">
        {!data ? <p className="muted">Loading...</p> : (
          <>
            <p className="muted">{data.total} issues, page {page} of {pages}</p>
            {data.items.map((it, i) => (
              <div key={i} className="issue-row">
                <div><strong>#{it.number}</strong> {it.title} <KindBadge kind={it.kind} /></div>
                <div className="muted">{shortDate(it.created_at)} {it.state ? '| ' + it.state : ''}</div>
              </div>
            ))}
            <div className="chips">
              <button className="chip" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <button className="chip" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
