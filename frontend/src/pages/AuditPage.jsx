import { useCallback, useEffect, useState } from 'react'
import { messageForStatus, requestJson } from '../api/client.js'
import StatusBadge from '../components/StatusBadge.jsx'

const ACTION_LABELS = {
  auth_denied: 'Authentication denied',
  document_answer: 'Answer request',
  document_index: 'Document indexing',
  document_search: 'Document search',
}

export default function AuditPage({ token }) {
  const [limit, setLimit] = useState(50)
  const [feed, setFeed] = useState({ state: 'loading', events: [], error: '' })

  const refresh = useCallback(async () => {
    setFeed((current) => ({ ...current, state: 'loading', error: '' }))
    try {
      const response = await requestJson(`/audit/events?limit=${limit}`, { token })
      if (response.status !== 200 || !Array.isArray(response.data?.events)) {
        setFeed({
          state: response.status === 403 ? 'forbidden' : 'error',
          events: [],
          error: messageForStatus(response.status),
        })
        return
      }
      setFeed({ state: 'ready', events: response.data.events, error: '' })
    } catch (error) {
      setFeed({ state: 'error', events: [], error: error.message })
    }
  }, [limit, token])

  useEffect(() => { refresh() }, [refresh])

  return (
    <section className="audit-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow"><span className="eyebrow-line" /> LOCAL AUDIT</div>
          <h1>Audit trail</h1>
          <p>Review recent activity recorded by this local backend. The server requires an HR token to read the log.</p>
        </div>
        <div className="audit-controls">
          <label htmlFor="audit-limit">Show</label>
          <select id="audit-limit" value={limit} onChange={(event) => setLimit(Number(event.target.value))}>
            <option value={25}>25 events</option>
            <option value={50}>50 events</option>
            <option value={100}>100 events</option>
          </select>
          <button className="button button--secondary" onClick={refresh} disabled={feed.state === 'loading'}>
            {feed.state === 'loading' ? 'Loading…' : '↻ Refresh'}
          </button>
        </div>
      </div>

      <div className="audit-notice">
        <span aria-hidden="true">i</span>
        <p>Only timestamp, action, role, outcome, and result count are shown. Search text, document content, and bearer tokens are not recorded in these events.</p>
      </div>

      {feed.state === 'forbidden' ? (
        <div className="audit-empty" role="status"><strong>HR access required</strong><p>Sign in with the configured HR token. The display preference does not grant access.</p></div>
      ) : feed.state === 'error' ? (
        <div className="audit-empty audit-empty--error" role="alert"><strong>Could not load audit events</strong><p>{feed.error}</p></div>
      ) : feed.state === 'loading' && feed.events.length === 0 ? (
        <div className="audit-empty" role="status">Loading recent audit events…</div>
      ) : feed.events.length === 0 ? (
        <div className="audit-empty" role="status"><strong>No audit events yet</strong><p>Events will appear after the backend records authenticated requests or denied access attempts.</p></div>
      ) : (
        <ol className="audit-list" aria-label="Recent audit events" aria-busy={feed.state === 'loading'}>
          {feed.events.map((event, index) => (
            <li className="audit-event" key={`${event.timestamp}-${event.action}-${index}`}>
              <div className="audit-event-marker" aria-hidden="true" />
              <div className="audit-event-main">
                <div className="audit-event-title">
                  <strong>{ACTION_LABELS[event.action] || 'Recorded event'}</strong>
                  <StatusBadge status={event.outcome === 'success' ? 'passed' : event.outcome === 'denied' ? 'failed' : 'warning'}>
                    {event.outcome}
                  </StatusBadge>
                </div>
                <div className="audit-event-meta">
                  <time dateTime={event.timestamp}>{formatTimestamp(event.timestamp)}</time>
                  <span>{event.role === 'unknown' ? 'Unknown role' : `${event.role} role`}</span>
                  <span>Count {event.result_count}</span>
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
      <p className="audit-footnote">The local JSONL log is intended for development visibility. It is not tamper-proof or a production audit system.</p>
    </section>
  )
}

function formatTimestamp(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}
