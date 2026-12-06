import { NavLink } from 'react-router-dom'

const LINKS = [
  ['/', 'Dashboard'], ['/triage', 'Triage an Issue'], ['/github', 'GitHub'],
  ['/generator', 'Bot Generator'], ['/queue', 'Triage Queue'], ['/batch', 'Batch CSV'],
  ['/duplicates', 'Duplicates'], ['/models', 'Models'],
  ['/issues', 'Issues Explorer'], ['/history', 'History']
]

export default function Navbar() {
  return (
    <header className="navbar">
      <div className="brand">GitHub Issue Triage</div>
      <nav>
        {LINKS.map(([to, label]) => (
          <NavLink key={to} to={to} end={to === '/'}
            className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            {label}
          </NavLink>
        ))}
      </nav>
    </header>
  )
}
