import { Activity, Clock3, Mic, MicOff, Phone, PhoneOff, Send, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ModuleCard, ModuleHeader, ModuleNotice } from '../components/ModuleUI'
import { ApiError, voiceApi } from '../services/api'
import type { VoiceMessage, VoiceSession } from '../types/voice'

function describeError(error: unknown): string {
  return error instanceof ApiError
    ? error.message
    : 'The voice session could not reach the service. Check your connection and try again.'
}

function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, '0')
  const remainder = (seconds % 60).toString().padStart(2, '0')
  return `${minutes}:${remainder}`
}

export function VoiceReceptionistPage() {
  const [session, setSession] = useState<VoiceSession | null>(null)
  const [messages, setMessages] = useState<VoiceMessage[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [microphoneEnabled, setMicrophoneEnabled] = useState(false)
  const [recording, setRecording] = useState(false)
  const [muted, setMuted] = useState(true)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const streamRef = useRef<MediaStream | null>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const transcriptRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!session || session.status !== 'active') return
    const timer = window.setInterval(() => {
      setElapsedSeconds(Math.max(0, Math.floor((Date.now() - new Date(session.started_at).getTime()) / 1000)))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [session])

  useEffect(() => {
    const transcript = transcriptRef.current
    if (transcript && typeof transcript.scrollTo === 'function') {
      transcript.scrollTo({ top: transcript.scrollHeight, behavior: 'smooth' })
    }
  }, [messages, busy])

  useEffect(() => () => {
    recorderRef.current?.stop()
    streamRef.current?.getTracks().forEach((track) => track.stop())
  }, [])

  const startSession = async () => {
    setBusy(true)
    setError('')
    try {
      const started = await voiceApi.startSession()
      setSession(started)
      setMessages(started.messages)
      setElapsedSeconds(0)
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      setBusy(false)
    }
  }

  const endSession = async () => {
    if (!session) return
    setBusy(true)
    setError('')
    try {
      const ended = await voiceApi.endSession(session.id)
      setSession(ended)
      setMessages(ended.messages)
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      streamRef.current?.getTracks().forEach((track) => track.stop())
      streamRef.current = null
      setMicrophoneEnabled(false)
      setMuted(true)
      setBusy(false)
    }
  }

  const resumeSession = async () => {
    if (!session) return
    setBusy(true)
    setError('')
    try {
      const resumed = await voiceApi.resumeSession(session.id)
      setSession(resumed)
      setMessages(resumed.messages)
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      setBusy(false)
    }
  }

  const enableMicrophone = async () => {
    setError('')
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Microphone access is not available in this browser. You can still use typed mock conversation.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current?.getTracks().forEach((track) => track.stop())
      streamRef.current = stream
      stream.getAudioTracks().forEach((track) => { track.enabled = !muted })
      setMicrophoneEnabled(true)
    } catch {
      setError('Microphone permission was denied or unavailable. Typed mock conversation remains available.')
    }
  }

  const toggleMute = () => {
    const nextMuted = !muted
    streamRef.current?.getAudioTracks().forEach((track) => { track.enabled = !nextMuted })
    setMuted(nextMuted)
  }

  const finishAudioTurn = async (blob: Blob) => {
    if (!session || !blob.size) return
    setBusy(true)
    setError('')
    try {
      const turn = await voiceApi.sendAudio(session.id, blob)
      setMessages((current) => [...current, turn.user_message, turn.assistant_message])
      setSession((current) => current ? { ...current, status: turn.status } : current)
      if (turn.audio_base64 && turn.audio_content_type) {
        const audio = new Audio(`data:${turn.audio_content_type};base64,${turn.audio_base64}`)
        await audio.play()
      }
    } catch (reason) {
      setError(describeError(reason))
    } finally {
      setBusy(false)
    }
  }

  const toggleRecording = () => {
    if (!session || !microphoneEnabled || busy) return
    if (recorderRef.current?.state === 'recording') {
      recorderRef.current.stop()
      return
    }
    if (typeof MediaRecorder === 'undefined' || !streamRef.current) {
      setError('Audio recording is not available in this browser. Typed conversation remains available.')
      return
    }
    try {
      const recorder = new MediaRecorder(streamRef.current)
      audioChunksRef.current = []
      recorder.ondataavailable = (event) => {
        if (event.data.size) audioChunksRef.current.push(event.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        recorderRef.current = null
        setRecording(false)
        void finishAudioTurn(blob)
      }
      recorder.onerror = () => {
        recorderRef.current = null
        setRecording(false)
        setError('Audio recording failed. Typed conversation remains available.')
      }
      recorderRef.current = recorder
      setRecording(true)
      recorder.start()
    } catch {
      setError('Audio recording could not start. Typed conversation remains available.')
    }
  }

  const sendMessage = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!session || session.status !== 'active' || !input.trim() || busy) return
    const content = input.trim()
    setInput('')
    setBusy(true)
    setError('')
    try {
      const turn = await voiceApi.sendMessage(session.id, content)
      setMessages((current) => [...current, turn.user_message, turn.assistant_message])
      setSession((current) => current ? { ...current, status: turn.status } : current)
    } catch (reason) {
      setInput(content)
      setError(describeError(reason))
    } finally {
      setBusy(false)
    }
  }

  const active = session?.status === 'active'

  return (
    <section className="workspace-page">
      <ModuleHeader
        title="Live voice lab"
        description="Try the tenant-scoped receptionist workflow with text. This is a local mock, not a real phone or voice call."
      />
      {error && <ModuleNotice kind="error">{error}</ModuleNotice>}
      <ModuleNotice kind="info">
        Audio mode is available only when STT/TTS providers are explicitly configured. Mock mode keeps typed conversation available and never claims audio processing.
      </ModuleNotice>
      <div className="voice-lab-grid">
        <ModuleCard className="voice-console">
          <div className="voice-console-heading">
            <div className="voice-avatar"><Sparkles size={22} /></div>
            <div><h2>Receptionist simulator</h2><p>Business FAQs and appointment tools are scoped to your workspace.</p></div>
          </div>
          <div className="voice-status-strip" aria-live="polite">
            <span className={active ? 'voice-status-dot active' : 'voice-status-dot'} />
            <strong>{active ? (busy ? 'Processing message' : microphoneEnabled ? 'Ready for text or audio' : 'Ready for typed input') : session?.status === 'interrupted' ? 'Session interrupted' : session?.status === 'ended' ? 'Call ended' : 'Not connected'}</strong>
            <span className="voice-duration"><Clock3 size={15} />{formatDuration(elapsedSeconds)}</span>
          </div>
          <div className="voice-transcript" ref={transcriptRef} aria-label="Conversation transcript" aria-live="polite">
            {messages.length === 0
              ? <div className="voice-empty"><Activity size={21} /><p>Start a mock session to test your receptionist settings and saved FAQs.</p></div>
              : messages.map((message) => (
                <article key={message.id} className={`voice-message ${message.role}`}>
                  <span>{message.role === 'user' ? 'You' : message.role === 'assistant' ? 'Receptionist · mock' : 'System'}</span>
                  <p>{message.content}</p>
                </article>
              ))}
            {busy && active && <div className="voice-thinking" role="status">Preparing a mock response…</div>}
          </div>
          <form className="voice-input-form" onSubmit={(event) => void sendMessage(event)}>
            <label className="sr-only" htmlFor="voice-message-input">Type a message</label>
            <input
              id="voice-message-input"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder={active ? 'Type a question or request…' : 'Start a session to chat'}
              maxLength={4000}
              disabled={!active || busy}
            />
            <button type="submit" className="button button-dark" disabled={!active || busy || !input.trim()} aria-label="Send message"><Send size={17} /> Send</button>
          </form>
          <div className="voice-controls">
            {!session || session.status === 'ended'
              ? <button className="button button-dark" onClick={() => void startSession()} disabled={busy}><Phone size={17} /> Start mock call</button>
              : session.status === 'interrupted' || session.status === 'failed'
                ? <button className="button button-dark" onClick={() => void resumeSession()} disabled={busy}><Phone size={17} /> Resume session</button>
                : <button className="button button-danger" onClick={() => void endSession()} disabled={busy}><PhoneOff size={17} /> End call</button>}
            {active && <>
              {!microphoneEnabled
                ? <button className="button button-light" onClick={() => void enableMicrophone()}><Mic size={17} /> Check mic permission</button>
                : <button className="button button-light" onClick={toggleMute} aria-pressed={!muted}>{muted ? <MicOff size={17} /> : <Mic size={17} />}{muted ? 'Mic muted' : 'Mute mic'}</button>}
                {microphoneEnabled && <button className="button button-light" onClick={toggleRecording} disabled={busy} aria-pressed={recording}><Mic size={17} />{recording ? 'Stop recording' : 'Record audio'}</button>}
            </>}
          </div>
          {microphoneEnabled && <p className="voice-mic-note">Microphone permission is enabled. Recording sends audio only when you choose Record audio; provider availability is reported without pretending mock mode is live voice.</p>}
        </ModuleCard>
        <aside className="voice-side-column">
          <ModuleCard className="voice-info-card">
            <span className="voice-card-eyebrow">WHAT WORKS IN MOCK MODE</span>
            <ul>
              <li>Business-specific answers from saved FAQs</li>
              <li>Exact-time booking check against configured hours and existing appointments</li>
              <li>Booking is created only after explicit confirmation and a second availability check</li>
              <li>Unknown requests can be flagged for human follow-up</li>
            </ul>
          </ModuleCard>
          <ModuleCard className="voice-info-card">
            <span className="voice-card-eyebrow">NOT CONNECTED</span>
            <p>No STT, generated speech, phone/telephony, live staff transfer, or external LLM provider is connected.</p>
            <Link to="/app/call-history" className="voice-history-link">View call history</Link>
          </ModuleCard>
        </aside>
      </div>
    </section>
  )
}
