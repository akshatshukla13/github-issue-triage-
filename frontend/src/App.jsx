import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/layout/Navbar'
import Dashboard from './pages/Dashboard'
import Triage from './pages/Triage'
import GitHub from './pages/GitHub'
import Generator from './pages/Generator'
import Queue from './pages/Queue'
import BatchTriage from './pages/BatchTriage'
import Duplicates from './pages/Duplicates'
import Models from './pages/Models'
import Issues from './pages/Issues'
import History from './pages/History'

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/triage" element={<Triage />} />
          <Route path="/github" element={<GitHub />} />
          <Route path="/generator" element={<Generator />} />
          <Route path="/queue" element={<Queue />} />
          <Route path="/batch" element={<BatchTriage />} />
          <Route path="/duplicates" element={<Duplicates />} />
          <Route path="/models" element={<Models />} />
          <Route path="/issues" element={<Issues />} />
          <Route path="/history" element={<History />} />
        </Routes>
        <footer className="muted">GitHub Issue Triage: TF-IDF + Random Forest on
          kubernetes/kubernetes issues. Backend FastAPI, frontend React.</footer>
      </main>
    </BrowserRouter>
  )
}
