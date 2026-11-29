import { useCallback, useEffect, useState } from 'react'
import { Bell, CheckCircle2, History } from 'lucide-react'
import { ModuleCard, ModuleEmpty, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { ApiError, businessApi } from '../services/api'

type Handoff = Awaited<ReturnType<typeof businessApi.listHandoffs>>[number]
type Staff = Awaited<ReturnType<typeof businessApi.listHandoffStaff>>[number]
type Notification = Awaited<ReturnType<typeof businessApi.listHandoffNotifications>>[number]

export function HandoffsPage() {
  const [status, setStatus] = useState('')
  const [handoffs, setHandoffs] = useState<Handoff[]>([])
  const [staff, setStaff] = useState<Staff[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [history, setHistory] = useState<Record<string, Array<{ event_type: string; details: Record<string, unknown>; created_at: string }>>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState<string | null>(null)
  const [staffName, setStaffName] = useState('')
  const [staffEmail, setStaffEmail] = useState('')
  const [staffRole, setStaffRole] = useState('staff')

  const load = useCallback(async () => {
    try {
      const [rows, staffRows, noticeRows] = await Promise.all([
        businessApi.listHandoffs(status), businessApi.listHandoffStaff(), businessApi.listHandoffNotifications(),
      ])
      setHandoffs(rows); setStaff(staffRows); setNotifications(noticeRows)
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'Unable to load handoff requests.')
    } finally { setLoading(false) }
  }, [status])

  useEffect(() => {
    let active = true
    Promise.all([
      businessApi.listHandoffs(status),
      businessApi.listHandoffStaff(),
      businessApi.listHandoffNotifications(),
    ]).then(([rows, staffRows, noticeRows]) => {
      if (!active) return
      setHandoffs(rows)
      setStaff(staffRows)
      setNotifications(noticeRows)
      setLoading(false)
    }).catch((reason) => {
      if (!active) return
      setError(reason instanceof ApiError ? reason.message : 'Unable to load handoff requests.')
      setLoading(false)
    })
    return () => { active = false }
  }, [status])

  const update = async (handoff: Handoff, values: Parameters<typeof businessApi.updateHandoff>[1]) => {
    setError('')
    try { await businessApi.updateHandoff(handoff.id, values); await load() }
    catch (reason) { setError(reason instanceof ApiError ? reason.message : 'Unable to update this handoff.') }
  }

  const toggleHistory = async (handoff: Handoff) => {
    if (expanded === handoff.id) { setExpanded(null); return }
    setExpanded(handoff.id)
    if (!history[handoff.id]) {
      try {
        const rows = await businessApi.listHandoffHistory(handoff.id)
        setHistory((current) => ({ ...current, [handoff.id]: rows }))
      }
      catch (reason) { setError(reason instanceof ApiError ? reason.message : 'Unable to load handoff history.') }
    }
  }

  const markRead = async (notification: Notification) => {
    try { await businessApi.markHandoffNotificationRead(notification.id); await load() }
    catch (reason) { setError(reason instanceof ApiError ? reason.message : 'Unable to update notification.') }
  }

  const addStaff = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    try {
      await businessApi.createStaff({
        name: staffName,
        email: staffEmail,
        role: staffRole,
      })
      setStaffName('')
      setStaffEmail('')
      setStaffRole('staff')
      await load()
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'Unable to add staff member.')
    }
  }

  return (
    <section className="workspace-page">
      <ModuleHeader eyebrow="Staff workspace" title="Human handoffs" description="Assign, prioritize and resolve customer requests from the receptionist." />
      {error && <ModuleNotice kind="error" onRetry={() => void load()}>{error}</ModuleNotice>}
      <div className="workspace-status-list" style={{ marginBottom: 16 }}>
        <div><Bell size={16} /><span><strong>Notifications</strong><small>{notifications.filter((item) => !item.read_at).length} unread</small></span></div>
      </div>
      <ModuleCard>
        <div className="card-heading"><div><h2>Add staff</h2><p>Create a tenant-scoped staff recipient for handoff assignments.</p></div></div>
        <form className="filter-bar" onSubmit={(event) => void addStaff(event)}>
          <input aria-label="Staff name" minLength={2} maxLength={160} value={staffName} onChange={(event) => setStaffName(event.target.value)} placeholder="Staff name" required />
          <input aria-label="Staff email" type="email" maxLength={320} value={staffEmail} onChange={(event) => setStaffEmail(event.target.value)} placeholder="staff@example.com" required />
          <input aria-label="Staff role" minLength={2} maxLength={80} value={staffRole} onChange={(event) => setStaffRole(event.target.value)} placeholder="Role" required />
          <button className="button button-dark" type="submit">Add staff</button>
        </form>
      </ModuleCard>
      <div className="filter-bar" role="group" aria-label="Filter handoffs">
        {[
          ['', 'All'], ['pending', 'Pending'], ['assigned', 'Assigned'], ['in_progress', 'In progress'], ['resolved', 'Resolved'], ['rejected', 'Rejected'], ['closed', 'Closed'],
        ].map(([value, label]) => <button key={value} className={status === value ? 'filter-button active' : 'filter-button'} onClick={() => setStatus(value)}>{label}</button>)}
      </div>
      {loading ? <ModuleLoading label="Loading handoff requests…" /> : handoffs.length === 0 ? (
        <ModuleEmpty title="No handoff requests" description="Requests created from the receptionist will appear here." />
      ) : <div className="handoff-grid">
        {handoffs.map((handoff) => (
          <ModuleCard key={handoff.id}>
            <div className="card-heading">
              <div><h2>{handoff.subject}</h2><p>{handoff.customer_name || 'Customer not linked'} · {new Date(handoff.created_at).toLocaleString()}</p></div>
              <span className="coming-soon-pill">{handoff.priority}</span>
            </div>
            <p>{handoff.reason}</p>
            {(handoff.customer_phone || handoff.customer_email) && <p><strong>Customer:</strong> {[handoff.customer_phone, handoff.customer_email].filter(Boolean).join(' · ')}</p>}
            <div className="filter-bar">
              <select aria-label="Assign staff" value={handoff.assigned_staff_id || ''} onChange={(event) => void update(handoff, { assigned_staff_id: event.target.value || null })}>
                <option value="">Unassigned</option>
                {staff.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
              </select>
              <select aria-label="Change priority" value={handoff.priority} onChange={(event) => void update(handoff, { priority: event.target.value as Handoff['priority'] })}>
                {(['low', 'normal', 'high', 'urgent'] as const).map((value) => <option key={value} value={value}>{value}</option>)}
              </select>
              <select aria-label="Change status" value={handoff.status} onChange={(event) => void update(handoff, { status: event.target.value as Handoff['status'] })}>
                {(['pending', 'assigned', 'in_progress', 'resolved', 'rejected', 'closed'] as const).map((value) => <option key={value} value={value}>{value.replace('_', ' ')}</option>)}
              </select>
            </div>
            <button className="button button-light" onClick={() => void toggleHistory(handoff)}><History size={15} /> History</button>
            {handoff.status !== 'resolved' && handoff.status !== 'closed' && <button className="button button-dark" onClick={() => void update(handoff, { status: 'resolved' })}><CheckCircle2 size={15} /> Resolve</button>}
            {expanded === handoff.id && (
              <div>
                {handoff.context_messages.length > 0 && <><h3>Conversation context</h3>{handoff.context_messages.map((message, index) => <p key={index}><strong>{message.role}:</strong> {message.content}</p>)}</>}
                {history[handoff.id]?.map((item, index) => <p key={index}><strong>{item.event_type}</strong> · {new Date(item.created_at).toLocaleString()}</p>)}
              </div>
            )}
          </ModuleCard>
        ))}
      </div>}
      <ModuleCard>
        <div className="card-heading"><div><h2>Notification history</h2><p>Read and unread handoff notifications</p></div></div>
        {notifications.length === 0 ? <ModuleEmpty title="No notifications" description="No handoff notifications are available." /> : notifications.map((notification) => (
          <div key={notification.id} className="workspace-status-list">
            <div><span className={notification.read_at ? 'status-dot available' : 'status-dot coming'} /><span><strong>{notification.title}</strong><small>{notification.body} · {new Date(notification.created_at).toLocaleString()}</small></span>{!notification.read_at && <button className="button button-light" onClick={() => void markRead(notification)}>Mark read</button>}</div>
          </div>
        ))}
      </ModuleCard>
    </section>
  )
}
