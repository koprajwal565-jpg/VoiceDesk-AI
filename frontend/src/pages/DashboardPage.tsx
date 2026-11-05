import { useCallback, useEffect, useState } from 'react'
import {
  ArrowRight,
  AudioLines,
  BarChart3,
  BookOpenText,
  CalendarDays,
  Clock3,
  Phone,
  Plus,
  Settings2,
  UsersRound,
} from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { ModuleCard, ModuleEmpty, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { useAuth } from '../contexts/useAuth'
import { ApiError, businessApi } from '../services/api'
import type { Appointment } from '../types/business'

const sectionInfo: Record<string, { title: string; description: string; icon: typeof Phone }> = {
  analytics: { title: 'Analytics', description: 'Analytics will be available when call and activity data is connected.', icon: BarChart3 },
  integrations: { title: 'Integrations', description: 'Provider integrations are not available in this release.', icon: Settings2 },
}

const errorText = (error: unknown) => error instanceof ApiError
  ? error.message
  : 'Unable to reach the server. Check your connection and try again.'

function formatAppointment(value: string, timeZone: string) {
  return new Intl.DateTimeFormat(undefined, {
    timeZone,
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(value))
}

export function DashboardPage() {
  const { user } = useAuth()
  const location = useLocation()
  const sectionKey = location.pathname.split('/')[2]
  const section = sectionKey ? sectionInfo[sectionKey] : null
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [businessTimeZone, setBusinessTimeZone] = useState('UTC')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadAppointments = useCallback(async () => {
    setError('')
    setLoading(true)
    try {
      const rows = await businessApi.listAppointments({
        starts_after: new Date().toISOString(),
        limit: 5,
      })
      setAppointments(rows)
    } catch (reason) {
      setError(errorText(reason))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void Promise.all([
      businessApi.listAppointments({ starts_after: new Date().toISOString(), limit: 5 }),
      businessApi.getProfile(),
    ]).then(([rows, profile]) => {
      setAppointments(rows)
      setBusinessTimeZone(profile.timezone)
    }).catch((reason: unknown) => {
      setError(errorText(reason))
    }).finally(() => {
      setLoading(false)
    })
  }, [])

  if (section) {
    const SectionIcon = section.icon
    return (
      <section className="workspace-page">
        <ModuleHeader title={section.title} description={section.description} />
        <div className="coming-soon-panel">
          <span className="coming-soon-icon"><SectionIcon size={22} /></span>
          <span className="coming-soon-pill">Coming soon</span>
          <h2>This module is not available yet</h2>
          <p>It will appear here when the related service is implemented. No sample records or activity are shown.</p>
          <Link to="/app" className="button button-light">Back to overview <ArrowRight size={16} /></Link>
        </div>
      </section>
    )
  }

  return (
    <section className="workspace-page">
      <ModuleHeader
        eyebrow={user?.business?.name ?? 'Your workspace'}
        title={`Welcome back, ${user?.full_name.split(' ')[0] ?? 'there'}`}
        description="Manage business details, customer records, and upcoming bookings."
        action={<Link to="/app/appointments" className="button button-dark"><Plus size={17} /> New appointment</Link>}
      />
      <div className="overview-quick-actions" aria-label="Quick actions">
        <Link to="/app/customers"><span className="quick-action-icon"><UsersRound size={18} /></span><span><strong>Add a customer</strong><small>Save contact details</small></span><ArrowRight size={16} /></Link>
        <Link to="/app/appointments"><span className="quick-action-icon"><CalendarDays size={18} /></span><span><strong>Manage appointments</strong><small>Review your bookings</small></span><ArrowRight size={16} /></Link>
        <Link to="/app/knowledge"><span className="quick-action-icon"><BookOpenText size={18} /></span><span><strong>Add a business answer</strong><small>Organize an FAQ</small></span><ArrowRight size={16} /></Link>
        <Link to="/app/receptionist"><span className="quick-action-icon"><AudioLines size={18} /></span><span><strong>Configure receptionist</strong><small>Set greeting and preferences</small></span><ArrowRight size={16} /></Link>
      </div>

      <div className="overview-panels phase-four-overview">
        <ModuleCard className="activity-card">
          <div className="card-heading">
            <div><h2>Upcoming appointments</h2><p>Real bookings in your business timezone</p></div>
            <Link to="/app/appointments" className="text-link">View all <ArrowRight size={15} /></Link>
          </div>
          {error && <ModuleNotice kind="error" onRetry={() => void loadAppointments()}>{error}</ModuleNotice>}
          {loading ? <ModuleLoading label="Loading appointments…" /> : appointments.length === 0 ? (
            <ModuleEmpty
              title="No upcoming appointments"
              description="Appointments you create will appear here. Past bookings remain available in the appointments list."
              action={<Link to="/app/appointments" className="button button-light">Open appointments</Link>}
            />
          ) : (
            <ul className="upcoming-list">
              {appointments.map((appointment) => (
                <li key={appointment.id}>
                  <span className="upcoming-date"><Clock3 size={16} /></span>
                  <span><strong>{appointment.customer_name}</strong><small>{appointment.service}</small></span>
                  <time dateTime={appointment.starts_at}>{formatAppointment(appointment.starts_at, businessTimeZone)}</time>
                </li>
              ))}
            </ul>
          )}
        </ModuleCard>
        <ModuleCard className="activity-card">
          <div className="card-heading"><div><h2>Workspace status</h2><p>What is available in this release</p></div></div>
          <div className="workspace-status-list">
            <div><span className="status-dot available" /><span><strong>Business management</strong><small>Profile, customers, appointments, and FAQs</small></span><Link to="/app/settings" aria-label="Open business settings"><ArrowRight size={16} /></Link></div>
            <div><span className="status-dot coming" /><span><strong>AI voice and call handling</strong><small>Not connected or available yet</small></span><span className="coming-soon-pill">Coming soon</span></div>
          </div>
          <div className="workspace-shortcuts">
            <Link to="/app/settings"><Settings2 size={16} /> Business settings</Link>
            <Link to="/app/analytics"><BarChart3 size={16} /> Analytics <span>Coming soon</span></Link>
          </div>
        </ModuleCard>
      </div>
    </section>
  )
}
