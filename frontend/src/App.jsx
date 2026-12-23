import { useEffect, useRef, useState } from 'react'

const suggestions = [
  'What is the attendance requirement?',
  'How many leave days do I have?',
  'What documents are needed for medical leave?',
]

async function readResponse(response) {
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail || `Request failed (${response.status})`)
  return body
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [health, setHealth] = useState(null)
  const [uploadMessage, setUploadMessage] = useState('')
  const [evaluation, setEvaluation] = useState(null)
  const fileInput = useRef(null)
  const threadEnd = useRef(null)

  useEffect(() => {
    fetch('/api/health')
      .then(readResponse)
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [])

  useEffect(() => {
    threadEnd.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, busy])

  async function askQuestion(value = question) {
    const clean = value.trim()
    if (!clean || busy) return
    setMessages((current) => [...current, { role: 'user', text: clean }])
    setQuestion('')
    setBusy(true)
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: clean, student_id: 'STU-001' }),
      })
      const data = await readResponse(response)
      setMessages((current) => [...current, { role: 'assistant', ...data }])
    } catch (error) {
      setMessages((current) => [...current, {
        role: 'assistant',
        answer: error.message || 'Could not reach the assistant. Check that the API is running.',
        route: 'error',
        citations: [],
        fallback: true,
      }])
    } finally {
      setBusy(false)
    }
  }

  async function uploadPolicy(event) {
    const file = event.target.files?.[0]
    if (!file) return
    const body = new FormData()
    body.append('file', file)
    setUploadMessage('Indexing policy…')
    try {
      const response = await fetch('/api/ingest', { method: 'POST', body })
      const data = await readResponse(response)
      setUploadMessage(`${data.filename} indexed (${data.chunks_indexed} chunk${data.chunks_indexed === 1 ? '' : 's'}).`)
    } catch (error) {
      setUploadMessage(error.message || 'Upload failed. Check the API and file type.')
    } finally {
      event.target.value = ''
    }
  }

  async function runEvaluation() {
    setEvaluation({ loading: true })
    try {
      const response = await fetch('/api/evaluation/run', { method: 'POST' })
      setEvaluation(await readResponse(response))
    } catch (error) {
      setEvaluation({ error: error.message || 'Evaluation failed.' })
    }
  }

  const ollamaReady = health?.ollama_available === true

  return (
    <div className="page-shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Campus Guide home">
          <span className="brand-symbol">C</span>
          <span className="brand-name">campus<span>guide</span></span>
        </a>
        <div className="connection" title={health ? `API: ${health.status}` : 'API status unknown'}>
          <span className={`connection-dot ${ollamaReady ? 'ready' : ''}`} />
          <span>{ollamaReady ? 'Local AI ready' : 'Cited fallback ready'}</span>
        </div>
      </header>

      <main id="top">
        <section className="intro">
          <p className="eyebrow"><span className="eyebrow-line" /> STUDENT SERVICES, MADE CLEAR</p>
          <h1>Your campus,<br /><em>figured out.</em></h1>
          <p className="intro-copy">Get clear answers to campus policy questions, with the source shown alongside each response.</p>
          <p className="demo-label">HACKATHON DEMO <span>·</span> SYNTHETIC POLICIES AND STUDENT PROFILE</p>
        </section>

        <section className="assistant-card" aria-label="Student services assistant">
          <div className="assistant-header">
            <div className="assistant-avatar">CG</div>
            <div className="assistant-heading"><strong>Ask Campus Guide</strong><span>Policies · attendance · leave</span></div>
            <span className="secure-label">DEMO MODE</span>
          </div>

          <div className="conversation" aria-live="polite" aria-relevant="additions text">
            {messages.length === 0 && <div className="empty-state">
              <div className="sparkle">✳</div>
              <h2>What would you like to know?</h2>
              <p>Start with one of these questions or type your own.</p>
              <div className="suggestions">
                {suggestions.map((item) => <button key={item} type="button" onClick={() => askQuestion(item)}>{item}<span>↗</span></button>)}
              </div>
            </div>}

            {messages.map((message, index) => <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
              <div className="message-caption">{message.role === 'user' ? 'YOU' : 'CAMPUS GUIDE'}</div>
              <div className="message-body">{message.role === 'user' ? message.text : message.answer}</div>
              {message.role === 'assistant' && <>
                {message.route && <div className="route-chip">{message.route === 'policy_rag' ? 'POLICY SEARCH' : message.route === 'deterministic_service_tool' ? 'SERVICE RULE' : message.route.toUpperCase()}</div>}
                {message.citations?.length > 0 && <div className="source-list">
                  <div className="source-title">SOURCES</div>
                  {message.citations.map((citation) => <div className="source-card" key={citation.id}>
                    <strong>{citation.title}</strong>
                    <span>{citation.source}</span>
                    <p>{citation.snippet}</p>
                  </div>)}
                </div>}
                {message.fallback && message.citations?.length > 0 && <p className="fallback-hint">Answer shown from the retrieved passage because local AI wasn’t available or didn’t cite a source.</p>}
              </>}
            </article>)}
            {busy && <div className="loading-line"><span className="loader" /> Searching policy sources…</div>}
            <div ref={threadEnd} />
          </div>

          <form className="composer" onSubmit={(event) => { event.preventDefault(); askQuestion() }}>
            <input
              aria-label="Ask about student services"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask a question about student services…"
              maxLength={2000}
            />
            <button type="submit" className="send-button" disabled={!question.trim() || busy} aria-label="Send question">↑</button>
          </form>
          <div className="assistant-footer"><span>Responses use synthetic demo data.</span><span>STU-001</span></div>
        </section>

        <section className="utilities" aria-label="Demo utilities">
          <article className="utility-card">
            <div className="utility-icon">＋</div>
            <div className="utility-content">
              <strong>Add a policy source</strong>
              <span>TXT, Markdown, or text-based PDF · up to 5 MiB</span>
              {uploadMessage && <small role="status">{uploadMessage}</small>}
            </div>
            <input ref={fileInput} type="file" accept=".txt,.md,.pdf" hidden onChange={uploadPolicy} />
            <button className="utility-button" type="button" onClick={() => fileInput.current?.click()}>Choose file <span>↗</span></button>
          </article>

          <article className="utility-card">
            <div className="utility-icon chart-icon">↗</div>
            <div className="utility-content">
              <strong>Check retrieval quality</strong>
              <span>Run the bundled 20-question source evaluation</span>
              {evaluation?.loading && <small>Running evaluation…</small>}
              {evaluation?.error && <small role="status">{evaluation.error}</small>}
              {evaluation && !evaluation.loading && !evaluation.error && <small role="status">Top 1: {Math.round(evaluation.top1_accuracy * 100)}% · Recall@{evaluation.top_k}: {Math.round(evaluation.recall_at_k * 100)}%</small>}
            </div>
            <button className="utility-button" type="button" onClick={runEvaluation} disabled={evaluation?.loading}>Run check <span>↗</span></button>
          </article>
        </section>
      </main>

      <footer className="page-footer"><span>Campus Guide <i>·</i> Hackathon MVP</span><span>Confirm important decisions with the official university office.</span></footer>
    </div>
  )
}
