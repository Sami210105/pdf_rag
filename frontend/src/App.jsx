import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Uploader from './Uploader'
import StatusBar from './StatusBar'
import Quiz from './Quiz'
import Results from './Results'
import { uploadPdf, getStatus, generateQuiz, submitQuiz } from './api'
import './styles.css'

function App() {
  const [status, setStatus] = useState('idle')
  const [docId, setDocId] = useState(null)
  const [quiz, setQuiz] = useState(null)
  const [answers, setAnswers] = useState([])
  const [grade, setGrade] = useState(null)
  const [action, setAction] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (status !== 'processing' || !docId) return
    const controller = new AbortController()
    let timer

    async function poll() {
      try {
        const data = await getStatus(docId, controller.signal)
        if (controller.signal.aborted) return
        if (data.status === 'processing') timer = setTimeout(poll, 1500)
        else {
          setStatus(data.status)
          if (data.status === 'failed') setError(data.error || 'The PDF could not be indexed.')
        }
      } catch (err) {
        if (controller.signal.aborted) return
        setStatus('paused')
        setError(err.message)
      }
    }

    timer = setTimeout(poll, 1500)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [docId, status])

  async function upload(file) {
    setError('')
    setStatus('uploading')
    setDocId(null)
    setQuiz(null)
    setGrade(null)
    setAnswers([])
    try {
      const data = await uploadPdf(file)
      setDocId(data.doc_id)
      setStatus(data.status)
    } catch (err) {
      setStatus('failed')
      setError(err.message)
    }
  }

  async function generate() {
    setError('')
    setAction('generate')
    try {
      const data = await generateQuiz(docId)
      setQuiz(data)
      setAnswers(data.questions.map(() => ''))
      setGrade(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setAction(null)
    }
  }

  async function submit() {
    setError('')
    setAction('submit')
    try {
      setGrade(await submitQuiz(quiz.quiz_id, answers))
    } catch (err) {
      setError(err.message)
    } finally {
      setAction(null)
    }
  }

  const busy = Boolean(action) || ['uploading', 'processing'].includes(status)
  return (
    <main>
      <header><h1>PDF Quiz</h1><p>Upload a document and answer five questions about it.</p></header>
      <section className="panel" aria-label="Document">
        <Uploader disabled={busy} onUpload={upload} />
        <div className="actions document-actions">
          <StatusBar status={status} />
          {status === 'paused' && <button className="secondary" onClick={() => {
            setError('')
            setStatus('processing')
          }}>Retry status</button>}
          <button className="secondary" disabled={status !== 'ready' || Boolean(action)} onClick={generate}>
            {action === 'generate' ? 'Generating…' : 'Generate quiz'}
          </button>
        </div>
      </section>
      {error && <p className="error" role="alert">{error}</p>}
      {action === 'generate' && <p role="status" className="hint">Generating and checking your quiz. This can take a few minutes.</p>}
      {quiz && <section className="panel">
        {grade ? <Results questions={quiz.questions} grade={grade} /> : (
          <Quiz questions={quiz.questions} answers={answers} busy={Boolean(action)} onSubmit={submit}
            onAnswer={(index, letter) => setAnswers((current) =>
              current.map((answer, i) => i === index ? letter : answer))} />
        )}
      </section>}
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
