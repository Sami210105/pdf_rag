const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001').replace(/\/$/, '')

async function request(path, options) {
  let response
  try {
    response = await fetch(API_URL + path, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Cannot reach the quiz server. Check that FastAPI is running, then try again.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(typeof data?.detail === 'string'
      ? data.detail
      : `Request failed (HTTP ${response.status}).`)
  }
  if (data === null) throw new Error("The quiz server returned an unreadable response. Try again.")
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
