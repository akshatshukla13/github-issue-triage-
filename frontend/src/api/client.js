import axios from 'axios'

// In dev, vite proxies /api -> http://localhost:8000 (see vite.config.js).
// Set VITE_API_URL to call a deployed backend directly instead.
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  timeout: 60000
})
