import { useEffect, useState } from 'react'
import { AudioLines, Check } from 'lucide-react'
import { businessApi, ApiError } from '../services/api'
import type { ReceptionistSettings } from '../types/business'
import { FormActions, ModuleCard, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { useToast } from '../contexts/useToast'

function showError(error: unknown) {
  return error instanceof ApiError ? error.message : 'Unable to reach the server. Check your connection and try again.'
}

export function ReceptionistPage() {
  const notify = useToast()
  const [settings, setSettings] = useState<ReceptionistSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  useEffect(() => {
    let active = true
    void businessApi.getReceptionist()
      .then((result) => {
        if (active) {
          setSettings(result)
          setLoadFailed(false)
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(showError(reason))
          setLoadFailed(true)
        }
      })
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    setSuccess('')
    try {
      const saved = await businessApi.updateReceptionist({
        name: String(values.get('name') ?? ''),
        greeting_message: String(values.get('greeting_message') ?? ''),
        language: String(values.get('language') ?? ''),
        tone: String(values.get('tone') ?? ''),
        instructions: String(values.get('instructions') ?? ''),
        is_available: values.get('is_available') === 'on',
      })
      setSettings(saved)
      setSuccess('')
      setLoadFailed(false)
      notify('Receptionist configuration saved. Voice calling is not connected yet.')
    } catch (reason) {
      setError(showError(reason))
      setLoadFailed(false)
      notify(showError(reason), 'error')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <ModuleLoading label="Loading receptionist settings…" />

  return (
    <section className="workspace-page">
      <ModuleHeader title="AI receptionist" description="Configure how your receptionist should introduce itself and respond." />
      {error && <ModuleNotice kind="error" onRetry={loadFailed ? () => {
        setLoading(true)
        setError('')
        void businessApi.getReceptionist().then((result) => {
          setSettings(result)
          setLoadFailed(false)
        }).catch((reason: unknown) => {
          setError(showError(reason))
          setLoadFailed(true)
        }).finally(() => setLoading(false))
      } : undefined}>{error}</ModuleNotice>}
      {success && <ModuleNotice kind="success">{success}</ModuleNotice>}
      {settings && <div className="receptionist-layout">
        <form onSubmit={save} className="module-form">
          <ModuleCard>
            <div className="module-card-heading"><div><h2>Receptionist profile</h2><p>These settings are stored for your business workspace.</p></div></div>
            <div className="module-form-grid">
              <label className="module-field">Receptionist name<input name="name" required minLength={2} maxLength={100} defaultValue={settings.name} /></label>
              <label className="module-field">Language<input name="language" required minLength={2} maxLength={80} defaultValue={settings.language} /></label>
              <label className="module-field module-field-full">Greeting message<textarea name="greeting_message" rows={3} required minLength={2} maxLength={1000} defaultValue={settings.greeting_message} /></label>
              <label className="module-field">Tone<input name="tone" required minLength={2} maxLength={80} defaultValue={settings.tone} placeholder="Warm and professional" /></label>
              <label className="module-field module-field-full">Business instructions<textarea name="instructions" rows={5} maxLength={5000} defaultValue={settings.instructions} placeholder="Describe how the receptionist should handle common requests." /><small>Do not include secrets or sensitive customer data.</small></label>
            </div>
            <label className="availability-setting"><input name="is_available" type="checkbox" defaultChecked={settings.is_available} /><span><b>Mark receptionist as available</b><small>This stores availability preference only; voice services are not connected in this release.</small></span></label>
            <FormActions busy={busy} submitText="Save configuration" busyText="Saving…" />
          </ModuleCard>
        </form>
        <ModuleCard className="receptionist-preview-card">
          <span className="preview-label">CONFIGURATION PREVIEW</span>
          <div className="preview-receptionist-icon"><AudioLines size={22} /></div>
          <h2>{settings.name}</h2>
          <p>{settings.language} · {settings.tone}</p>
          <div className="preview-greeting">{settings.greeting_message}</div>
          <div className="preview-not-connected"><Check size={15} /> Settings saved to your workspace</div>
          <p className="preview-disclaimer">No microphone, AI model, or voice provider is connected yet.</p>
        </ModuleCard>
      </div>}
    </section>
  )
}
