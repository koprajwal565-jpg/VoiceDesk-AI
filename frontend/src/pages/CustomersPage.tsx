import { useCallback, useEffect, useState } from 'react'
import { Eye, Pencil, Plus, Search, Trash2, UserRound } from 'lucide-react'
import { ApiError, businessApi } from '../services/api'
import type { Customer } from '../types/business'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { FormActions, ModuleCard, ModuleEmpty, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { useToast } from '../contexts/useToast'

type CustomerValues = { name: string; phone: string; email: string; notes: string }
const emptyValues: CustomerValues = { name: '', phone: '', email: '', notes: '' }
const pageSize = 25
const errorText = (error: unknown) => error instanceof ApiError ? error.message : 'Unable to reach the server. Check your connection and try again.'

export function CustomersPage() {
  const notify = useToast()
  const [customers, setCustomers] = useState<Customer[]>([])
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [hasEmail, setHasEmail] = useState<boolean | null>(null)
  const [hasPhone, setHasPhone] = useState<boolean | null>(null)
  const [editing, setEditing] = useState<Customer | null>(null)
  const [selected, setSelected] = useState<Customer | null>(null)
  const [deleting, setDeleting] = useState<Customer | null>(null)
  const [adding, setAdding] = useState(false)
  const [values, setValues] = useState(emptyValues)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  const load = useCallback(async (
    term = query,
    pageNumber = page,
    emailFilter = hasEmail,
    phoneFilter = hasPhone,
  ) => {
    setLoading(true)
    setError('')
    try {
      setCustomers(await businessApi.listCustomers(term, {
        limit: pageSize,
        offset: pageNumber * pageSize,
        has_email: emailFilter,
        has_phone: phoneFilter,
      }))
      setLoadFailed(false)
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(true)
    } finally {
      setLoading(false)
    }
  }, [hasEmail, hasPhone, page, query])

  useEffect(() => {
    let active = true
    void businessApi.listCustomers('', { limit: pageSize, offset: 0 }).then((rows) => {
      if (active) setCustomers(rows)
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
    setValues(emptyValues)
    setAdding(true)
    setError('')
  }

  const openEdit = (customer: Customer) => {
    setEditing(customer)
    setValues({ name: customer.name, phone: customer.phone ?? '', email: customer.email ?? '', notes: customer.notes ?? '' })
    setAdding(true)
    setError('')
  }

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload = {
        name: values.name.trim(),
        phone: values.phone.trim() || null,
        email: values.email.trim() || null,
        notes: values.notes.trim() || null,
      }
      if (editing) await businessApi.updateCustomer(editing.id, payload)
      else await businessApi.createCustomer(payload)
      setAdding(false)
      notify(editing ? 'Customer updated.' : 'Customer added.')
      await load()
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(false)
      notify(errorText(reason), 'error')
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    setError('')
    try {
      await businessApi.deleteCustomer(deleting.id)
      setDeleting(null)
      notify('Customer deleted.')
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
    const term = search.trim()
    setQuery(term)
    setPage(0)
    await load(term, 0)
  }

  const updateFilter = async (kind: 'email' | 'phone', value: string) => {
    const next = value === '' ? null : value === 'yes'
    const email = kind === 'email' ? next : hasEmail
    const phone = kind === 'phone' ? next : hasPhone
    setHasEmail(email)
    setHasPhone(phone)
    setPage(0)
    await load(query, 0, email, phone)
  }

  return (
    <section className="workspace-page">
      <ModuleHeader
        title="Customers"
        description="Keep customer contact details and notes together."
        action={<button className="button button-dark" type="button" onClick={openAdd}><Plus size={16} /> Add customer</button>}
      />
      {error && <ModuleNotice kind="error" onRetry={loadFailed ? () => void load() : undefined}>{error}</ModuleNotice>}
      <ModuleCard>
        <form className="module-toolbar" onSubmit={(event) => void submitSearch(event)}>
          <div className="module-search"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name, email or phone" aria-label="Search customers" /></div>
          <label className="filter-field">Email
            <select aria-label="Filter by email availability" value={hasEmail === null ? '' : hasEmail ? 'yes' : 'no'} onChange={(event) => void updateFilter('email', event.target.value)}>
              <option value="">Any</option><option value="yes">Has email</option><option value="no">No email</option>
            </select>
          </label>
          <label className="filter-field">Phone
            <select aria-label="Filter by phone availability" value={hasPhone === null ? '' : hasPhone ? 'yes' : 'no'} onChange={(event) => void updateFilter('phone', event.target.value)}>
              <option value="">Any</option><option value="yes">Has phone</option><option value="no">No phone</option>
            </select>
          </label>
          <button type="submit" className="button button-light"><Search size={15} /> Search</button>
        </form>
        {loading ? <ModuleLoading label="Loading customers…" /> : customers.length === 0 ? (
          <ModuleEmpty
            title={query || hasEmail !== null || hasPhone !== null ? 'No matching customers' : 'No customers yet'}
            description={query || hasEmail !== null || hasPhone !== null ? 'Try another search or clear a filter.' : 'Add a customer to start building your business records.'}
            action={!query && hasEmail === null && hasPhone === null ? <button className="button button-light" onClick={openAdd}><Plus size={15} /> Add customer</button> : undefined}
          />
        ) : (
          <>
            <div className="module-table-wrap"><table className="module-table"><thead><tr><th>Customer</th><th>Phone</th><th>Email</th><th>Notes</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
              {customers.map((customer) => <tr key={customer.id}>
                <td data-label="Customer"><button className="table-primary table-primary-button" type="button" onClick={() => setSelected(customer)}><span className="table-avatar"><UserRound size={15} /></span>{customer.name}</button></td>
                <td data-label="Phone">{customer.phone || <span className="cell-muted">—</span>}</td>
                <td data-label="Email">{customer.email || <span className="cell-muted">—</span>}</td>
                <td data-label="Notes" className="notes-cell">{customer.notes || <span className="cell-muted">—</span>}</td>
                <td data-label="Actions"><div className="table-actions">
                  <button type="button" className="icon-button" aria-label={`View ${customer.name}`} title="View customer" onClick={() => setSelected(customer)}><Eye size={15} /></button>
                  <button type="button" className="icon-button" aria-label={`Edit ${customer.name}`} title="Edit customer" onClick={() => openEdit(customer)}><Pencil size={15} /></button>
                  <button type="button" className="icon-button danger-action" aria-label={`Delete ${customer.name}`} title="Delete customer" onClick={() => setDeleting(customer)}><Trash2 size={15} /></button>
                </div></td>
              </tr>)}
            </tbody></table></div>
            <div className="pagination">
              <span>Page {page + 1}{customers.length === pageSize ? ' · More records may be available' : ''}</span>
              <div><button type="button" className="button button-light button-small" disabled={page === 0 || loading} onClick={() => { const next = page - 1; setPage(next); void load(query, next) }}>Previous</button><button type="button" className="button button-light button-small" disabled={customers.length < pageSize || loading} onClick={() => { const next = page + 1; setPage(next); void load(query, next) }}>Next</button></div>
            </div>
          </>
        )}
      </ModuleCard>

      {adding && <Dialog title={editing ? 'Edit customer' : 'Add customer'} onClose={() => setAdding(false)}>
        <p className="dialog-description">Customer details are only visible within your business workspace.</p>
        <form className="module-form" onSubmit={(event) => void save(event)}>
          <div className="module-form-grid">
            <label className="module-field">Name<input required minLength={2} maxLength={160} autoFocus value={values.name} onChange={(event) => setValues({ ...values, name: event.target.value })} /></label>
            <label className="module-field">Phone<input type="tel" maxLength={40} autoComplete="tel" value={values.phone} onChange={(event) => setValues({ ...values, phone: event.target.value })} /></label>
            <label className="module-field module-field-full">Email<input type="email" autoComplete="email" value={values.email} onChange={(event) => setValues({ ...values, email: event.target.value })} /></label>
            <label className="module-field module-field-full">Notes<textarea rows={4} maxLength={4000} value={values.notes} onChange={(event) => setValues({ ...values, notes: event.target.value })} /></label>
          </div>
          <FormActions busy={busy} onCancel={() => setAdding(false)} submitText={editing ? 'Save changes' : 'Add customer'} busyText="Saving…" />
        </form>
      </Dialog>}
      {selected && <Dialog title={selected.name} onClose={() => setSelected(null)} className="record-dialog">
        <dl className="record-details">
          <div><dt>Phone</dt><dd>{selected.phone || 'Not provided'}</dd></div>
          <div><dt>Email</dt><dd>{selected.email || 'Not provided'}</dd></div>
          <div><dt>Notes</dt><dd>{selected.notes || 'No notes yet'}</dd></div>
          <div><dt>Added</dt><dd>{new Date(selected.created_at).toLocaleDateString()}</dd></div>
        </dl>
        <div className="dialog-actions"><button type="button" className="button button-light" onClick={() => setSelected(null)}>Close</button><button type="button" className="button button-dark" onClick={() => { setSelected(null); openEdit(selected) }}><Pencil size={15} /> Edit customer</button></div>
      </Dialog>}
      {deleting && <ConfirmDialog
        title="Delete this customer?"
        description={`Delete ${deleting.name}? This cannot be undone. Customers with appointment history cannot be deleted.`}
        busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={() => void remove()}
      />}
    </section>
  )
}
