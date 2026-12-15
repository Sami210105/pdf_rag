import React, { useState } from 'react'

export default function Uploader({ disabled, onUpload }) {
  const [file, setFile] = useState(null)

  return (
    <form className="upload-form" onSubmit={(event) => {
      event.preventDefault()
      if (file) onUpload(file)
    }}>
      <label htmlFor="pdf">PDF document</label>
      <p className="hint" id="pdf-hint">Choose a PDF up to 10 MiB. Scans require local OCR setup.</p>
      <input id="pdf" type="file" accept=".pdf,application/pdf" aria-describedby="pdf-hint"
        disabled={disabled} onChange={(event) => setFile(event.target.files[0] ?? null)} />
      <button disabled={disabled || !file}>Upload PDF</button>
    </form>
  )
}
