const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function request(path, options) {
  const response = await fetch(API_URL + path, options)
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(typeof data?.detail === 'string'
      ? data.detail
      : `Request failed (HTTP ${response.status}).`)
  }
  return data
}

function post(path, data) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export function uploadPdf(file) {
  const body = new FormData()
  body.append('file', file)
  return request('/upload', { method: 'POST', body })
}

export const getStatus = (id, signal) => request(`/status/${encodeURIComponent(id)}`, { signal })
export const generateQuiz = (docId) => post('/generate-quiz', { doc_id: docId })
export const submitQuiz = (quizId, answers) => post('/submit', { quiz_id: quizId, answers })
