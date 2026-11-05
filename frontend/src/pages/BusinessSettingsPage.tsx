import { useEffect, useState } from 'react'
import { businessApi, ApiError } from '../services/api'
import type { BusinessProfile, DaySchedule } from '../types/business'
import { useAuth } from '../contexts/useAuth'
import { FormActions, ModuleCard, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { useToast } from '../contexts/useToast'

const days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
const blankHours = Object.fromEntries(days.map((day) => [day, { closed: true, open: null, close: null }])) as Record<string, DaySchedule>

function showError(error: unknown) {
  return error instanceof ApiError ? error.message : 'Unable to reach the server. Check your connection and try again.'
}

export function BusinessSettingsPage() {
  const { refreshUser } = useAuth()
  const notify = useToast()
  const [profile, setProfile] = useState<BusinessProfile | null>(null)
  const [hours, setHours] = useState<Record<string, DaySchedule>>(blankHours)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  useEffect(() => {
    let active = true
    void businessApi.getProfile()
      .then((result) => {
        if (!active) return
        setProfile(result)
        setHours({ ...blankHours, ...result.working_hours })
        setLoadFailed(false)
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

  const updateDay = (day: string, value: Partial<DaySchedule>) => {
    setHours((current) => ({ ...current, [day]: { ...current[day], ...value } }))
  }

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!profile) return
    const values = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    setSuccess('')
    try {
      const saved = await businessApi.updateProfile({
        name: String(values.get('name') ?? ''),
        industry: String(values.get('industry') ?? ''),
        description: String(values.get('description') ?? ''),
        contact_phone: String(values.get('contact_phone') ?? ''),
        contact_email: String(values.get('contact_email') ?? ''),
        address: String(values.get('address') ?? ''),
        timezone: String(values.get('timezone') ?? ''),
        working_hours: hours,
      })
      setProfile(saved)
      setHours({ ...blankHours, ...saved.working_hours })
      await refreshUser()
      setSuccess('')
      setLoadFailed(false)
      notify('Business settings saved.')
    } catch (reason) {
      setError(showError(reason))
      setLoadFailed(false)
      notify(showError(reason), 'error')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <ModuleLoading label="Loading business profile…" />

  return (
    <section className="workspace-page">
      <ModuleHeader title="Business settings" description="Keep your business information and operating schedule up to date." />
      {error && <ModuleNotice kind="error" onRetry={loadFailed ? () => {
        setLoading(true)
        setError('')
        void businessApi.getProfile().then((result) => {
          setProfile(result)
          setHours({ ...blankHours, ...result.working_hours })
          setLoadFailed(false)
        }).catch((reason: unknown) => {
          setError(showError(reason))
          setLoadFailed(true)
        }).finally(() => setLoading(false))
      } : undefined}>{error}</ModuleNotice>}
      {success && <ModuleNotice kind="success">{success}</ModuleNotice>}
      {profile && <form onSubmit={save} className="module-form">
        <ModuleCard>
          <div className="module-card-heading"><div><h2>Business profile</h2><p>These details help shape your customer experience.</p></div></div>
          <div className="module-form-grid">
            <label className="module-field">Business name<input name="name" required minLength={2} maxLength={160} defaultValue={profile.name} /></label>
            <label className="module-field">Industry<input name="industry" required minLength={2} maxLength={80} defaultValue={profile.industry} /></label>
            <label className="module-field module-field-full">Description<textarea name="description" rows={3} maxLength={4000} defaultValue={profile.description ?? ''} placeholder="What does your business do?" /></label>
            <label className="module-field">Contact phone<input name="contact_phone" type="tel" maxLength={40} defaultValue={profile.contact_phone ?? ''} placeholder="+1 555 0100" /></label>
            <label className="module-field">Contact email<input name="contact_email" type="email" defaultValue={profile.contact_email ?? ''} placeholder="hello@business.com" /></label>
            <label className="module-field module-field-full">Address<textarea name="address" rows={2} maxLength={1000} defaultValue={profile.address ?? ''} placeholder="Street, city, region, postal code" /></label>
            <label className="module-field">Timezone<input name="timezone" required defaultValue={profile.timezone} placeholder="America/Chicago" /><small>Use an IANA timezone, e.g. Asia/Kolkata.</small></label>
          </div>
        </ModuleCard>
        <ModuleCard>
          <div className="module-card-heading"><div><h2>Working hours</h2><p>Set each day as open or closed. Timezone: {profile.timezone}</p></div></div>
          <div className="working-hours-list">
            {days.map((day) => {
              const schedule = hours[day] ?? blankHours[day]
              return <div className="working-hours-row" key={day}>
                <strong>{day[0].toUpperCase() + day.slice(1)}</strong>
                <label className="toggle-field"><input type="checkbox" checked={!schedule.closed} onChange={(event) => updateDay(day, event.target.checked ? { closed: false, open: '09:00', close: '17:00' } : { closed: true, open: null, close: null })} /><span>{schedule.closed ? 'Closed' : 'Open'}</span></label>
                {!schedule.closed && <>
                  <label className="sr-only" htmlFor={`${day}-open`}>{day} opening time</label>
                  <input id={`${day}-open`} type="time" value={schedule.open ?? ''} required onChange={(event) => updateDay(day, { open: event.target.value })} />
                  <span className="hours-separator">to</span>
                  <label className="sr-only" htmlFor={`${day}-close`}>{day} closing time</label>
                  <input id={`${day}-close`} type="time" value={schedule.close ?? ''} required onChange={(event) => updateDay(day, { close: event.target.value })} />
                </>}
              </div>
            })}
          </div>
          <FormActions busy={busy} submitText="Save business settings" busyText="Saving…" />
        </ModuleCard>
      </form>}
    </section>
  )
}
