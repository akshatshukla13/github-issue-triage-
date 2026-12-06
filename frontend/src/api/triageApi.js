import { api } from './client'

export const getHealth = () => api.get('/health').then(r => r.data)
export const getStats = () => api.get('/stats').then(r => r.data)
export const triageIssue = (payload) => api.post('/triage', payload).then(r => r.data)
export const getDuplicatePairs = (threshold, limit = 50) =>
  api.get('/duplicates/pairs', { params: { threshold, limit } }).then(r => r.data)
export const getModels = () => api.get('/models').then(r => r.data)
export const selectModel = (priority) =>
  api.get('/models/select', { params: { priority } }).then(r => r.data)
export const getConfusionMatrix = () => api.get('/models/confusion-matrix').then(r => r.data)
export const getIssues = (params) => api.get('/issues', { params }).then(r => r.data)
export const getHistory = () => api.get('/history').then(r => r.data)
export const clearHistory = () => api.delete('/history').then(r => r.data)

export const triageBatch = (file) => {
  const form = new FormData()
  form.append('file', file)
  return api.post('/triage/batch', form,
    { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)
}

// ---- real GitHub workflows ----
export const getGitHubStatus = () => api.get('/github/status').then(r => r.data)
export const fetchGitHubIssue = (payload) => api.post('/github/fetch-issue', payload).then(r => r.data)
export const syncGitHubRepo = (payload) => api.post('/github/sync', payload).then(r => r.data)
export const applyGitHubLabels = (payload) => api.post('/github/apply-labels', payload).then(r => r.data)

// ---- human-in-the-loop review queue ----
export const getQueue = (status) =>
  api.get('/queue', { params: status ? { status } : {} }).then(r => r.data)
export const decideQueueItem = (id, payload) =>
  api.post('/queue/' + id + '/decision', payload).then(r => r.data)

// ---- bot generator: repo link in, ready-to-add bot zip out ----
export const startGeneratorJob = (payload) => api.post('/generator/jobs', payload).then(r => r.data)
export const getGeneratorJob = (id) => api.get('/generator/jobs/' + id).then(r => r.data)
export const generatorDownloadUrl = (id) => '/api/v1/generator/jobs/' + id + '/download'
