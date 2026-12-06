import { KIND_COLORS } from '../../utils/constants'

export default function KindBadge({ kind }) {
  if (!kind) return <span className="badge grey">unlabelled</span>
  const c = KIND_COLORS[kind] || '#888'
  return <span className="badge" style={{ background: c + '22', color: c, borderColor: c }}>{kind}</span>
}
