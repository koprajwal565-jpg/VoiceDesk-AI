import { Clock3, MessageSquareText, Phone, UserRound } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ModuleCard, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { ApiError, voiceApi } from '../services/api'
import type { VoiceSession, VoiceSessionHistoryItem } from '../types/voice'

function describeError(error: unknown): string {
  return error instanceof ApiError
    ? error.message
    : 'Call history could not be loaded. Check your connection and retry.'
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export function CallHistoryPage() {
  const [sessions, setSessions] = useState<VoiceSessionHistoryItem[]>([])
  const [selected, setSelected] = useState<VoiceSession | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    setError('')
    void voiceApi.listSessions()
      .then(setSessions)
      .catch((reason: unknown) => setError(describeError(reason)))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    let active = true
    void voiceApi.listSessions()
      .then((items) => {
        if (active) setSessions(items)
      })
      .catch((reason: unknown) => {
        if (active) setError(describeError(reason))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [])

  const showSession = async (id: string) => {
    setError('')
    try {
      setSelected(await voiceApi.getSession(id))
    } catch (reason) {
      setError(describeError(reason))
    }
  }

  if (loading) return <ModuleLoading label="Loading call history…" />

  return (
    <section className="workspace-page">
      <ModuleHeader title="Call history" description="Review saved text transcripts from browser-based mock sessions. No real calls or audio recordings are stored." />
      {error && <ModuleNotice kind="error" onRetry={load}>{error}</ModuleNotice>}
      {!error && sessions.length === 0 && <ModuleNotice kind="info">No voice sessions yet. Start a mock call from Live voice lab.</ModuleNotice>}
      <div className="voice-history-layout">
        <div className="voice-history-list">
          {sessions.map((item) => (
            <button type="button" className="voice-history-item" key={item.id} onClick={() => void showSession(item.id)}>
              <span className="voice-history-icon"><Phone size={18} /></span>
              <span className="voice-history-main">
                <strong>{item.summary ?? 'Mock voice session'}</strong>
                <small><Clock3 size={13} /> {formatDate(item.started_at)}</small>
              </span>
              <span className={`voice-history-status ${item.status}`}>{item.status}</span>
              {item.human_handoff && <span className="voice-handoff-badge">Follow-up flagged</span>}
            </button>
          ))}
        </div>
        <ModuleCard className="voice-history-transcript">
          {!selected
            ? <div className="voice-empty"><MessageSquareText size={22} /><p>Select a session to review its saved transcript.</p></div>
            : <>
              <div className="voice-transcript-header">
                <div><h2>Session transcript</h2><p>{formatDate(selected.started_at)} · {selected.status}</p></div>
                {selected.customer_id && <span title="Associated customer"><UserRound size={16} /></span>}
              </div>
              <div className="voice-transcript history-transcript">
                {selected.messages.map((message) => (
                  <article key={message.id} className={`voice-message ${message.role}`}>
                    <span>{message.role === 'user' ? 'Caller' : message.role === 'assistant' ? 'Receptionist · mock' : 'System'}</span>
                    <p>{message.content}</p>
                  </article>
                ))}
              </div>
            </>}
        </ModuleCard>
      </div>
    </section>
  )
}
