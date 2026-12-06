export const pct = (x, digits = 1) => (x * 100).toFixed(digits) + '%'
export const shortDate = (s) => (s ? String(s).slice(0, 10) : '-')
