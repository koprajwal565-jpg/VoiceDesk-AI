import { useCallback, useEffect, useState } from 'react'
import { BookOpenText, Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { ApiError, businessApi } from '../services/api'
import type { FAQ } from '../types/business'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { FormActions, ModuleCard, ModuleEmpty, ModuleHeader, ModuleLoading, ModuleNotice } from '../components/ModuleUI'
import { useToast } from '../contexts/useToast'

type FAQValues = { question: string; answer: string }
const emptyValues: FAQValues = { question: '', answer: '' }
const errorText = (error: unknown) => error instanceof ApiError ? error.message : 'Unable to reach the server. Check your connection and try again.'

export function KnowledgePage() {
  const notify = useToast()
  const [faqs, setFaqs] = useState<FAQ[]>([])
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [editing, setEditing] = useState<FAQ | null>(null)
  const [deleting, setDeleting] = useState<FAQ | null>(null)
  const [adding, setAdding] = useState(false)
  const [values, setValues] = useState(emptyValues)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loadFailed, setLoadFailed] = useState(false)

  const load = useCallback(async (term = query) => {
    setLoading(true)
    setError('')
    try {
      setFaqs(await businessApi.listFaqs(term))
      setLoadFailed(false)
    } catch (reason) {
      setError(errorText(reason))
      setLoadFailed(true)
    } finally {
      setLoading(false)
    }
  }, [query])

  useEffect(() => {
    let active = true
    void businessApi.listFaqs().then((rows) => {
      if (active) setFaqs(rows)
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

  const openEdit = (faq: FAQ) => {
    setEditing(faq)
    setValues({ question: faq.question, answer: faq.answer })
    setAdding(true)
    setError('')
  }

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload = { question: values.question.trim(), answer: values.answer.trim() }
      if (editing) await businessApi.updateFaq(editing.id, payload)
      else await businessApi.createFaq(payload)
      setAdding(false)
      notify(editing ? 'FAQ updated.' : 'FAQ added.')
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
      await businessApi.deleteFaq(deleting.id)
      setDeleting(null)
      notify('FAQ deleted.')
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
    await load(term)
  }

  return (
    <section className="workspace-page">
      <ModuleHeader
        title="Knowledge base"
        description="Maintain verified answers for common customer questions."
        action={<button className="button button-dark" type="button" onClick={openAdd}><Plus size={16} /> Add FAQ</button>}
      />
      {error && <ModuleNotice kind="error" onRetry={loadFailed ? () => void load() : undefined}>{error}</ModuleNotice>}
      <ModuleCard>
        <div className="content-list-heading">
          <div><h2>Business answers</h2><p>{loading ? 'Loading saved answers…' : `${faqs.length} ${faqs.length === 1 ? 'answer' : 'answers'}${query ? ' matching your search' : ' saved'}`}</p></div>
          <span className="content-list-icon"><BookOpenText size={18} /></span>
        </div>
        <form className="module-toolbar" onSubmit={(event) => void submitSearch(event)}>
          <div className="module-search"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search questions and answers" aria-label="Search FAQs" /></div>
          <button type="submit" className="button button-light"><Search size={15} /> Search</button>
        </form>
        {loading ? <ModuleLoading label="Loading FAQs…" /> : faqs.length === 0 ? (
          <ModuleEmpty
            title={query ? 'No matching FAQs' : 'No FAQs yet'}
            description={query ? 'Try another search term.' : 'Add verified answers to keep business information organized. AI retrieval is not connected yet.'}
            action={!query ? <button type="button" className="button button-light" onClick={openAdd}><Plus size={15} /> Add your first FAQ</button> : undefined}
          />
        ) : <div className="faq-records">{faqs.map((faq) => <article className="faq-record" key={faq.id}>
          <div className="faq-record-icon"><BookOpenText size={17} /></div>
          <div className="faq-record-copy"><h3>{faq.question}</h3><p>{faq.answer}</p><small>Updated {new Date(faq.updated_at).toLocaleDateString()}</small></div>
          <div className="table-actions"><button type="button" className="icon-button" aria-label={`Edit FAQ ${faq.question}`} title="Edit FAQ" onClick={() => openEdit(faq)}><Pencil size={15} /></button><button type="button" className="icon-button danger-action" aria-label={`Delete FAQ ${faq.question}`} title="Delete FAQ" onClick={() => setDeleting(faq)}><Trash2 size={15} /></button></div>
        </article>)}</div>}
      </ModuleCard>

      {adding && <Dialog title={editing ? 'Edit FAQ' : 'Add FAQ'} onClose={() => setAdding(false)}>
        <p className="dialog-description">Keep answers concise, accurate, and specific to your business. AI retrieval is not connected yet.</p>
        <form className="module-form" onSubmit={(event) => void save(event)}>
          <div className="module-form-grid">
            <label className="module-field module-field-full">Question<input required minLength={3} maxLength={500} autoFocus value={values.question} onChange={(event) => setValues({ ...values, question: event.target.value })} placeholder="What are your opening hours?" /></label>
            <label className="module-field module-field-full">Answer<textarea required minLength={1} maxLength={8000} rows={6} value={values.answer} onChange={(event) => setValues({ ...values, answer: event.target.value })} placeholder="We are open Monday through Friday…" /></label>
          </div>
          <FormActions busy={busy} onCancel={() => setAdding(false)} submitText={editing ? 'Save changes' : 'Add FAQ'} busyText="Saving…" />
        </form>
      </Dialog>}
      {deleting && <ConfirmDialog
        title="Delete this FAQ?"
        description={`“${deleting.question}” will be permanently removed from your business knowledge base.`}
        busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={() => void remove()}
      />}
    </section>
  )
}
