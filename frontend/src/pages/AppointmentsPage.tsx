import { useCallback, useEffect, useMemo, useState } from 'react'
import { CalendarDays, ChevronLeft, ChevronRight, Eye, List, Pencil, Plus, Search, Trash2, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ApiError, businessApi } from '../services/api'
import type { Appointment, AppointmentStatus, Customer } from '../types/business'
import { FormActions, ModuleCard, ModuleEmpty, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { useToast } from '../contexts/useToast'

type AppointmentValues = {
  customer_id: string
  service: string
  starts_at: string
  ends_at: string
  status: AppointmentStatus
  notes: string
}
const defaultValues: AppointmentValues = { customer_id: '', service: '', starts_at: '', ends_at: '', status: 'confirmed', notes: '' }
const statuses: AppointmentStatus[] = ['pending', 'confirmed', 'rescheduled', 'completed', 'cancelled']
const pageSize = 25
const errorText = (error: unknown) => error instanceof ApiError ? error.message : error instanceof Error && error.name === 'RangeError' ? error.message : 'Unable to reach the server. Check your connection and try again.'
const operationKey = (action: string, id: string) => `${action}-${id}-${crypto.randomUUID?.() ?? `${Date.now()}-${Math.random()}`}`

function localDateTime(value: string, timeZone: string) {
  const date = new Date(value)
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(date)
  const values = Object.fromEntries(parts.map((part) => [part.type, part.value]))
  return `${values.year}-${values.month}-${values.day}T${values.hour}:${values.minute}`
}

function businessTimeToIso(value: string, timeZone: string) {
  const [datePart, timePart] = value.split('T')
  const [year, month, day] = datePart.split('-').map(Number)
  const [hour, minute] = timePart.split(':').map(Number)
  const requested = Date.UTC(year, month - 1, day, hour, minute)
  let timestamp = requested
  for (let attempt = 0; attempt < 4; attempt += 1) {
    const parts = new Intl.DateTimeFormat('en-CA', {
      timeZone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23',
    }).formatToParts(new Date(timestamp))
    const values = Object.fromEntries(parts.map((part) => [part.type, Number(part.value)]))
    const represented = Date.UTC(values.year, values.month - 1, values.day, values.hour, values.minute)
    const next = requested - (represented - timestamp)
    if (next === timestamp) return new Date(timestamp).toISOString()
    timestamp = next
  }
  const normalized = localDateTime(new Date(timestamp).toISOString(), timeZone)
  if (normalized !== value) {
    throw new RangeError(`That local time does not exist in ${timeZone} because of a daylight-saving transition.`)
  }
  return new Date(timestamp).toISOString()
}

function statusLabel(status: AppointmentStatus) {
  return status[0].toUpperCase() + status.slice(1)
}

function dateKeyInZone(value: string | Date, timeZone: string) {
  const date = value instanceof Date ? value : new Date(value)
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(date)
  const values = Object.fromEntries(parts.map((part) => [part.type, part.value]))
  return `${values.year}-${values.month}-${values.day}`
}

function calendarDateKey(year: number, month: number, day: number) {
  return `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

export function AppointmentsPage() {
  const notify = useToast()
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [businessTimeZone, setBusinessTimeZone] = useState('UTC')
  const [todayDateKey, setTodayDateKey] = useState(() => dateKeyInZone(new Date(), 'UTC'))
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [statusFilter, setStatusFilter] = useState<AppointmentStatus | ''>('')
  const [editing, setEditing] = useState<Appointment | null>(null)
  const [selected, setSelected] = useState<Appointment | null>(null)
  const [confirmation, setConfirmation] = useState<{ type: 'cancel' | 'delete'; appointment: Appointment } | null>(null)
  const [view, setView] = useState<'list' | 'calendar'>('list')
  const [selectedDate, setSelectedDate] = useState(() => dateKeyInZone(new Date(), 'UTC'))
  const [calendarMonth, setCalendarMonth] = useState(() => dateKeyInZone(new Date(), 'UTC').slice(0, 7))
  const [adding, setAdding] = useState(false)
  const [values, setValues] = useState(defaultValues)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  const load = useCallback(async (term = query, selectedStatus = statusFilter, pageNumber = page) => {
    setLoading(true)
    setError('')
    try {
      const [appointmentsResult, customersResult, businessProfile] = await Promise.all([
        businessApi.listAppointments({ q: term, status: selectedStatus, limit: pageSize, offset: pageNumber * pageSize }),
        businessApi.listCustomers('', { limit: 100 }),
        businessApi.getProfile(),
      ])
      setAppointments(appointmentsResult)
      setCustomers(customersResult)
      setBusinessTimeZone(businessProfile.timezone)
      setLoadFailed(false)
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(true)
    } finally {
      setLoading(false)
    }
  }, [page, query, statusFilter])

  useEffect(() => {
    let active = true
    void Promise.all([
      businessApi.listAppointments({ limit: pageSize, offset: 0 }),
      businessApi.listCustomers('', { limit: 100 }),
      businessApi.getProfile(),
    ]).then(([appointmentRows, customerRows, profile]) => {
      if (!active) return
      setAppointments(appointmentRows)
      setCustomers(customerRows)
      setBusinessTimeZone(profile.timezone)
      const today = dateKeyInZone(new Date(), profile.timezone)
      setTodayDateKey(today)
      setSelectedDate(today)
      setCalendarMonth(today.slice(0, 7))
    }).catch((reason: unknown) => {
      if (active) {
        setError(errorText(reason))
        setLoadFailed(true)
      }
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [])

  const openAdd = () => {
    setEditing(null)
    setValues({ ...defaultValues, customer_id: customers[0]?.id ?? '' })
    setAdding(true)
    setError('')
  }

  const openEdit = (appointment: Appointment) => {
    setEditing(appointment)
    setValues({
      customer_id: appointment.customer_id,
      service: appointment.service,
      starts_at: localDateTime(appointment.starts_at, businessTimeZone),
      ends_at: localDateTime(appointment.ends_at, businessTimeZone),
      status: appointment.status,
      notes: appointment.notes ?? '',
    })
    setAdding(true)
    setError('')
  }

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload = {
        ...values,
        starts_at: businessTimeToIso(values.starts_at, businessTimeZone),
        ends_at: businessTimeToIso(values.ends_at, businessTimeZone),
        notes: values.notes.trim() || null,
      }
      if (editing) {
        const customer = customers.find((item) => item.id === editing.customer_id)
        const timesChanged = new Date(editing.starts_at).getTime() !== new Date(payload.starts_at).getTime()
          || new Date(editing.ends_at).getTime() !== new Date(payload.ends_at).getTime()
        if (timesChanged) {
          if (!customer?.phone) throw new Error('A customer phone number is required to verify a reschedule.')
          await businessApi.rescheduleAppointment(editing.id, {
            customer_id: editing.customer_id,
            customer_phone: customer.phone,
            confirmation: true,
            idempotency_key: operationKey('reschedule', editing.id),
            starts_at: payload.starts_at,
            ends_at: payload.ends_at,
          })
        }
        await businessApi.updateAppointment(editing.id, payload)
      }
      else await businessApi.createAppointment(payload)
      setAdding(false)
      notify(editing ? 'Appointment updated.' : 'Appointment created.')
      await load()
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(false)
      notify(errorText(reason), 'error')
    } finally {
      setBusy(false)
    }
  }

  const cancel = async (appointment: Appointment) => {
    setConfirmation({ type: 'cancel', appointment })
  }

  const remove = async (appointment: Appointment) => {
    setConfirmation({ type: 'delete', appointment })
  }

  const confirmAction = async () => {
    if (!confirmation) return
    const { type, appointment } = confirmation
    setBusy(true)
    setError('')
    try {
      if (type === 'cancel') {
        const customer = customers.find((item) => item.id === appointment.customer_id)
        if (!customer?.phone) throw new Error('A customer phone number is required to verify cancellation.')
        await businessApi.cancelAppointment(appointment.id, {
          customer_id: appointment.customer_id,
          customer_phone: customer.phone,
          confirmation: true,
          idempotency_key: operationKey('cancel', appointment.id),
        })
      }
      else await businessApi.deleteAppointment(appointment.id)
      setConfirmation(null)
      notify(type === 'cancel' ? 'Appointment cancelled.' : 'Appointment deleted.')
      await load()
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(false)
      notify(errorText(reason), 'error')
    } finally {
      setBusy(false)
    }
  }

  const submitSearch = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    const term = search.trim()
    setQuery(term)
    setPage(0)
    await load(term, statusFilter, 0)
  }

  const filterStatus = async (status: AppointmentStatus | '') => {
    setError('')
    setStatusFilter(status)
    setPage(0)
    await load(query, status, 0)
  }

  const calendarCells = useMemo(() => {
    const [year, month] = calendarMonth.split('-').map(Number)
    const firstWeekday = new Date(year, month - 1, 1).getDay()
    const dayCount = new Date(year, month, 0).getDate()
    return [...Array<null>(firstWeekday).fill(null), ...Array.from({ length: dayCount }, (_, index) => index + 1)]
  }, [calendarMonth])
  const monthParts = calendarMonth.split('-').map(Number)
  const moveCalendarMonth = (offset: number) => {
    const [year, month] = monthParts
    const target = new Date(year, month - 1 + offset, 1)
    const monthKey = `${target.getFullYear()}-${String(target.getMonth() + 1).padStart(2, '0')}`
    setCalendarMonth(monthKey)
    setSelectedDate(`${monthKey}-01`)
  }
  const appointmentsByDate = useMemo(() => appointments.reduce<Record<string, Appointment[]>>((grouped, appointment) => {
    const key = dateKeyInZone(appointment.starts_at, businessTimeZone)
    grouped[key] = [...(grouped[key] ?? []), appointment]
    return grouped
  }, {}), [appointments, businessTimeZone])
  const selectedDateAppointments = appointmentsByDate[selectedDate] ?? []
  const displayMonth = new Intl.DateTimeFormat(undefined, { month: 'long', year: 'numeric' }).format(new Date(`${calendarMonth}-15T12:00:00`))

  return (
    <section className="workspace-page">
      <ModuleHeader
        title="Appointments"
        description="Schedule customer visits and manage booking status."
        action={<button className="button button-dark" type="button" onClick={openAdd}><Plus size={16} /> New appointment</button>}
      />
      {error && <ModuleNotice kind="error" onRetry={loadFailed ? () => void load() : undefined}>{error}</ModuleNotice>}
      {adding && <Dialog title={editing ? 'Edit appointment' : 'New appointment'} onClose={() => setAdding(false)}>
        <p className="dialog-description">Times are entered in {businessTimeZone} and stored as UTC.</p>
        {customers.length === 0 ? <ModuleEmpty title="Add a customer first" description="Appointments must belong to a customer in this business workspace." action={<Link className="button button-light" to="/app/customers"><Plus size={15} /> Manage customers</Link>} /> : <form className="module-form" onSubmit={save}>
          <div className="module-form-grid">
            <label className="module-field">Customer<select required value={values.customer_id} onChange={(event) => setValues({ ...values, customer_id: event.target.value })}><option value="" disabled>Select a customer</option>{customers.map((customer) => <option value={customer.id} key={customer.id}>{customer.name}</option>)}</select></label>
            <label className="module-field">Service<input required minLength={2} maxLength={160} value={values.service} onChange={(event) => setValues({ ...values, service: event.target.value })} placeholder="Consultation" /></label>
            <label className="module-field">Starts at<input type="datetime-local" required value={values.starts_at} onChange={(event) => setValues({ ...values, starts_at: event.target.value })} /></label>
            <label className="module-field">Ends at<input type="datetime-local" required value={values.ends_at} onChange={(event) => setValues({ ...values, ends_at: event.target.value })} /></label>
            <label className="module-field">Status<select value={values.status} onChange={(event) => setValues({ ...values, status: event.target.value as AppointmentStatus })}>{statuses.map((status) => <option value={status} key={status}>{statusLabel(status)}</option>)}</select></label>
            <label className="module-field module-field-full">Notes<textarea rows={3} maxLength={4000} value={values.notes} onChange={(event) => setValues({ ...values, notes: event.target.value })} /></label>
          </div>
          <FormActions busy={busy} onCancel={() => setAdding(false)} submitText={editing ? 'Save changes' : 'Create appointment'} busyText="Saving…" />
        </form>}
      </Dialog>}
      <ModuleCard>
        <form className="module-toolbar" onSubmit={submitSearch}>
          <div className="module-search"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search customer or service" aria-label="Search appointments" /></div>
          <select aria-label="Filter by status" value={statusFilter} onChange={(event) => void filterStatus(event.target.value as AppointmentStatus | '')}><option value="">All statuses</option>{statuses.map((status) => <option value={status} key={status}>{statusLabel(status)}</option>)}</select>
          <button type="submit" className="button button-light"><Search size={15} /> Search</button>
          <div className="view-switch" role="group" aria-label="Appointment view">
            <button type="button" className={view === 'list' ? 'active' : ''} aria-pressed={view === 'list'} onClick={() => setView('list')}><List size={15} /> List</button>
            <button type="button" className={view === 'calendar' ? 'active' : ''} aria-pressed={view === 'calendar'} onClick={() => setView('calendar')}><CalendarDays size={15} /> Calendar</button>
          </div>
        </form>
        {loading ? <ModuleLoading label="Loading appointments…" /> : view === 'calendar' ? (
          <div className="calendar-view">
            <div className="calendar-heading">
              <button type="button" className="icon-button" aria-label="Previous month" onClick={() => moveCalendarMonth(-1)}><ChevronLeft size={18} /></button>
              <h2>{displayMonth}</h2>
              <button type="button" className="icon-button" aria-label="Next month" onClick={() => moveCalendarMonth(1)}><ChevronRight size={18} /></button>
              <span className="calendar-timezone">{businessTimeZone}</span>
            </div>
            <div className="calendar-grid" role="grid" aria-label={`Appointments calendar for ${displayMonth}`}>
              {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((day) => <span className="calendar-weekday" role="columnheader" key={day}>{day}</span>)}
              {calendarCells.map((day, index) => {
                if (day === null) return <span className="calendar-day empty" role="gridcell" aria-hidden="true" key={`empty-${index}`} />
                const dateKey = calendarDateKey(monthParts[0], monthParts[1] - 1, day)
                const count = appointmentsByDate[dateKey]?.length ?? 0
                return <button type="button" role="gridcell" key={dateKey} className={`calendar-day${selectedDate === dateKey ? ' selected' : ''}${dateKey === todayDateKey ? ' today' : ''}`} aria-label={`${dateKey}${count ? `, ${count} appointments` : ''}`} aria-pressed={selectedDate === dateKey} onClick={() => setSelectedDate(dateKey)}>
                  <span>{day}</span>{count > 0 && <small>{count} {count === 1 ? 'booking' : 'bookings'}</small>}
                </button>
              })}
            </div>
            <div className="calendar-day-list">
              <div className="calendar-day-heading"><h3>{new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric', timeZone: businessTimeZone }).format(new Date(`${selectedDate}T12:00:00Z`))}</h3><span>{selectedDateAppointments.length} bookings on this page</span></div>
              {selectedDateAppointments.length === 0 ? <ModuleEmpty title="No appointments on this day" description="Choose another date or create a new appointment." action={<button type="button" className="button button-light" onClick={openAdd}><Plus size={15} /> New appointment</button>} /> : selectedDateAppointments.map((appointment) => (
                <button type="button" className="calendar-appointment" key={appointment.id} onClick={() => setSelected(appointment)}>
                  <span className="calendar-appointment-time">{new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit', timeZone: businessTimeZone }).format(new Date(appointment.starts_at))}</span>
                  <span><strong>{appointment.customer_name}</strong><small>{appointment.service}</small></span>
                  <span className={`status-badge status-${appointment.status}`}>{statusLabel(appointment.status)}</span>
                  <Eye size={16} />
                </button>
              ))}
            </div>
          </div>
        ) : appointments.length === 0 ? (
          <ModuleEmpty
            title={query || statusFilter ? 'No matching appointments' : 'No appointments yet'}
            description={query || statusFilter ? 'Try changing your search or status filter.' : 'Create an appointment to begin managing your bookings.'}
            action={!query && !statusFilter ? <button type="button" className="button button-light" onClick={openAdd}><Plus size={15} /> New appointment</button> : undefined}
          />
        ) : (
          <div className="module-table-wrap"><table className="module-table"><thead><tr><th>Customer</th><th>Service</th><th>Date & time · {businessTimeZone}</th><th>Status</th><th>Notes</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
            {appointments.map((appointment) => <tr key={appointment.id}>
              <td data-label="Customer"><button className="table-primary table-primary-button" type="button" onClick={() => setSelected(appointment)}><span className="table-avatar"><CalendarDays size={15} /></span>{appointment.customer_name}</button></td>
              <td data-label="Service">{appointment.service}</td>
              <td data-label={`Date & time · ${businessTimeZone}`}><time dateTime={appointment.starts_at}>{new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short', timeZone: businessTimeZone }).format(new Date(appointment.starts_at))}</time></td>
              <td data-label="Status"><span className={`status-badge status-${appointment.status}`}>{statusLabel(appointment.status)}</span></td>
              <td data-label="Notes" className="notes-cell">{appointment.notes || <span className="cell-muted">—</span>}</td>
              <td data-label="Actions"><div className="table-actions"><button type="button" className="icon-button" aria-label={`View appointment for ${appointment.customer_name}`} title="View appointment" onClick={() => setSelected(appointment)}><Eye size={15} /></button><button type="button" className="icon-button" aria-label={`Edit appointment for ${appointment.customer_name}`} title="Edit appointment" onClick={() => openEdit(appointment)}><Pencil size={15} /></button>{!['cancelled', 'completed'].includes(appointment.status) && <button type="button" className="icon-button" aria-label={`Cancel appointment for ${appointment.customer_name}`} onClick={() => void cancel(appointment)} title="Cancel appointment"><X size={15} /></button>}<button type="button" className="icon-button danger-action" aria-label={`Delete appointment for ${appointment.customer_name}`} title="Delete appointment" onClick={() => void remove(appointment)}><Trash2 size={15} /></button></div></td>
            </tr>)}
          </tbody></table></div>
        )}
        {!loading && appointments.length > 0 && <div className="pagination">
          <span>Page {page + 1}{appointments.length === pageSize ? ' · More records may be available' : ''}</span>
          <div><button type="button" className="button button-light button-small" disabled={page === 0 || loading} onClick={() => { const next = page - 1; setPage(next); void load(query, statusFilter, next) }}>Previous</button><button type="button" className="button button-light button-small" disabled={appointments.length < pageSize || loading} onClick={() => { const next = page + 1; setPage(next); void load(query, statusFilter, next) }}>Next</button></div>
        </div>}
      </ModuleCard>
      {selected && <Dialog title="Appointment details" onClose={() => setSelected(null)} className="record-dialog">
        <div className="appointment-detail-title"><strong>{selected.service}</strong><span className={`status-badge status-${selected.status}`}>{statusLabel(selected.status)}</span></div>
        <dl className="record-details">
          <div><dt>Customer</dt><dd>{selected.customer_name}</dd></div>
          <div><dt>Date and time</dt><dd>{new Intl.DateTimeFormat(undefined, { dateStyle: 'full', timeStyle: 'short', timeZone: businessTimeZone }).format(new Date(selected.starts_at))} ({businessTimeZone})</dd></div>
          <div><dt>Ends</dt><dd>{new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short', timeZone: businessTimeZone }).format(new Date(selected.ends_at))}</dd></div>
          <div><dt>Notes</dt><dd>{selected.notes || 'No notes yet'}</dd></div>
        </dl>
        <div className="dialog-actions">
          <button type="button" className="button button-light" onClick={() => setSelected(null)}>Close</button>
          {!['cancelled', 'completed'].includes(selected.status) && <button type="button" className="button button-light" onClick={() => { const appointment = selected; setSelected(null); void cancel(appointment) }}>Cancel booking</button>}
          <button type="button" className="button button-dark" onClick={() => { const appointment = selected; setSelected(null); openEdit(appointment) }}><Pencil size={15} /> Edit</button>
        </div>
      </Dialog>}
      {confirmation && <ConfirmDialog
        title={confirmation.type === 'cancel' ? 'Cancel this appointment?' : 'Delete this appointment?'}
        description={confirmation.type === 'cancel'
          ? `Cancel the appointment for ${confirmation.appointment.customer_name}?`
          : `Permanently delete the appointment for ${confirmation.appointment.customer_name}? This cannot be undone.`}
        confirmLabel={confirmation.type === 'cancel' ? 'Cancel appointment' : 'Delete appointment'}
        busy={busy}
        onCancel={() => setConfirmation(null)}
        onConfirm={() => void confirmAction()}
      />}
    </section>
  )
}
