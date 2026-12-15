import React from 'react'

export default function StatusBar({ status }) {
  const labels = {
    uploading: 'Uploading',
    processing: 'Processing',
    ready: 'Ready',
    failed: 'Failed',
    paused: 'Status unavailable',
  }
  return (
    <div role="status" aria-live="polite">
      {labels[status] && <p className={`status ${status}`}><span aria-hidden="true" />{labels[status]}</p>}
    </div>
  )
}
