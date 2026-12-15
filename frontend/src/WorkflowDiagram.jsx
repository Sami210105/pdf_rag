import React from 'react'

const nodes = [
  { x: 32, y: 54, kind: 'React', label: 'Upload PDF', detail: 'Send file and poll status' },
  { x: 270, y: 54, kind: 'FastAPI worker', label: 'Extract & embed', detail: 'PyMuPDF + MiniLM' },
  { x: 508, y: 54, kind: 'Local vector store', label: 'Qdrant', detail: 'Chunks scoped to one PDF', style: 'storage' },
  { x: 746, y: 54, kind: 'LangGraph agent', label: 'Generate quiz', detail: 'Retrieve and draft 5 MCQs', style: 'agent' },
  { x: 746, y: 236, kind: 'LangGraph agent', label: 'Validate quiz', detail: 'Check evidence and answers', style: 'agent' },
  { x: 508, y: 236, kind: 'React', label: 'Take quiz', detail: 'Questions and options only' },
  { x: 270, y: 236, kind: 'FastAPI', label: 'Grade answers', detail: 'Use server-side answer key' },
  { x: 32, y: 236, kind: 'React', label: 'Show results', detail: 'Score and correct choices', style: 'result' },
]

function Block({ x, y, kind, label, detail, style = '' }) {
  return (
    <g className={`flow-block ${style}`} transform={`translate(${x} ${y})`}>
      <rect width="182" height="88" rx="8" />
      <text className="flow-kind" x="13" y="22">{kind}</text>
      <text className="flow-name" x="13" y="47">{label}</text>
      <text className="flow-detail" x="13" y="68">{detail}</text>
    </g>
  )
}

export default function WorkflowDiagram() {
  return (
    <section className="architecture" id="architecture" aria-labelledby="architecture-title">
      <h2 id="architecture-title">Architecture</h2>
      <p className="hint">From PDF upload to quiz results.</p>
      <figure>
        <div className="flow-canvas" tabIndex={0} role="region" aria-label="Architecture diagram, scroll horizontally on narrow screens">
          <svg className="flow-diagram" viewBox="0 0 1000 362" role="img" aria-labelledby="flow-title flow-description">
            <title id="flow-title">PDF Quiz architecture</title>
            <desc id="flow-description">
              React uploads the PDF to FastAPI. PyMuPDF extracts text and MiniLM embeds chunks in local
              Qdrant. The generator and validator retrieve from that PDF. Rejected quizzes loop back
              with feedback for up to three total attempts. React displays approved questions, sends
              answers to FastAPI for grading against the server-side key, and displays the results.
            </desc>
            <defs>
              <marker id="flow-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse">
                <path d="M0 1 L7 4 L0 7" className="flow-arrow" />
              </marker>
            </defs>
            <path className="flow-edge" d="M214 98 H268" />
            <path className="flow-edge" d="M452 98 H506" />
            <path className="flow-edge" d="M690 98 H744" />
            <path className="flow-edge" d="M837 142 V234" />
            <path className="flow-edge" d="M746 280 H692" />
            <path className="flow-edge" d="M508 280 H454" />
            <path className="flow-edge" d="M270 280 H216" />
            <path className="flow-edge supplemental" d="M599 142 V192 H729 Q741 192 741 204 V223 Q741 234 748 236" />
            <path className="flow-edge supplemental" d="M928 280 H953 Q968 280 968 265 V113 Q968 98 953 98 H930" />
            <text className="flow-edge-label" x="626" y="182">Evidence</text>
            <text className="flow-edge-label" x="844" y="186">Draft</text>
            <text className="flow-edge-label" x="718" y="270" textAnchor="middle">Pass</text>
            <text className="flow-edge-label" x="955" y="204" textAnchor="end">Retry</text>
            {nodes.map((node) => <Block key={node.label} {...node} />)}
          </svg>
        </div>
        <figcaption className="hint">Dashed edges show evidence retrieval and the feedback loop. The graph stops after three attempts.</figcaption>
      </figure>
    </section>
  )
}
