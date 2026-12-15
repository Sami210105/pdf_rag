import React, { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Uploader from './Uploader'
import StatusBar from './StatusBar'
import Quiz from './Quiz'
import Results from './Results'
import WorkflowDiagram from './WorkflowDiagram'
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
  const pending = useRef(false)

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
    if (pending.current || ['uploading', 'processing'].includes(status)) return
    if (!file.name.toLowerCase().endsWith('.pdf') || (file.type && file.type !== 'application/pdf')) {
      setError('Choose a PDF file ending in .pdf.')
      return
    }
    if (file.size === 0 || file.size > 10 * 1024 * 1024) {
      setError(file.size === 0 ? 'This file is empty. Choose a PDF with selectable text.' : 'The PDF exceeds the 10 MiB limit.')
      return
    }
    pending.current = true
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
    } finally {
      pending.current = false
    }
  }

  async function generate() {
    if (pending.current || status !== 'ready') return
    pending.current = true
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
      pending.current = false
      setAction(null)
    }
  }

  async function submit() {
    if (pending.current || !quiz || grade || !answers.every(Boolean)) return
    pending.current = true
    setError('')
    setAction('submit')
    try {
      setGrade(await submitQuiz(quiz.quiz_id, answers))
    } catch (err) {
      setError(err.message)
    } finally {
      pending.current = false
      setAction(null)
    }
  }

  const busy = Boolean(action) || ['uploading', 'processing'].includes(status)
  return (
    <>
      <header className="site-header">
        <a className="wordmark" href="#top">PDF<span>Quiz</span></a>
        <a className="nav-link" href="#architecture">Architecture <span aria-hidden="true">↘</span></a>
      </header>
      <main id="top">
      <div className="hero">
        <div className="hero-copy">
          <h1>Turn your PDF<br />into a <em>quiz.</em></h1>
          <p>Upload a document and test what you know with five questions based on its contents.</p>
        </div>
      <section className="panel upload-panel" aria-label="Document" aria-busy={busy}>
        <h2>Upload a document</h2>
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
      {action === 'generate' && <p role="status" className="hint"><span className="spinner" aria-hidden="true" />Generating and checking your quiz. This can take a few minutes.</p>}
      </div>
      {quiz && <section className="panel quiz-panel">
        {grade ? <Results questions={quiz.questions} grade={grade} /> : (
          <Quiz questions={quiz.questions} answers={answers} busy={Boolean(action)} onSubmit={submit}
            onAnswer={(index, letter) => setAnswers((current) =>
              current.map((answer, i) => i === index ? letter : answer))} />
        )}
      </section>}
      <WorkflowDiagram />
      </main>
      <footer className="site-footer"><a className="wordmark" href="#top">PDF<span>Quiz</span></a><a href="#top">Back to top ↑</a></footer>
    </>
  )
}

createRoot(document.getElementById('root')).render(<App />)
