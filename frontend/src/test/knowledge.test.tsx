import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { KnowledgePage } from '../pages/KnowledgePage'
import { businessApi } from '../services/api'
import type { FAQ } from '../types/business'
import { renderPage } from './render'

const faq: FAQ = {
  id: 'faq-1',
  question: 'When are you open?',
  answer: 'Weekdays, 9 AM to 5 PM.',
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
}
const updatedFaq = { ...faq, answer: 'Monday to Friday, 8 AM to 4 PM.' }

describe('knowledge base management', () => {
  it('creates, edits, and confirms deletion of an FAQ', async () => {
    vi.spyOn(businessApi, 'listFaqs')
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([faq])
      .mockResolvedValueOnce([updatedFaq])
      .mockResolvedValueOnce([])
    const create = vi.spyOn(businessApi, 'createFaq').mockResolvedValue(faq)
    const update = vi.spyOn(businessApi, 'updateFaq').mockResolvedValue(updatedFaq)
    const remove = vi.spyOn(businessApi, 'deleteFaq').mockResolvedValue()
    const user = userEvent.setup()
    renderPage(<KnowledgePage />)

    await user.click(await screen.findByRole('button', { name: 'Add FAQ' }))
    const addDialog = screen.getByRole('dialog', { name: 'Add FAQ' })
    await user.type(within(addDialog).getByLabelText('Question'), faq.question)
    await user.type(within(addDialog).getByLabelText('Answer'), faq.answer)
    await user.click(within(addDialog).getByRole('button', { name: 'Add FAQ' }))

    expect(await screen.findByText('FAQ added.')).toBeInTheDocument()
    expect(create).toHaveBeenCalledWith({ question: faq.question, answer: faq.answer })
    await user.click(await screen.findByRole('button', { name: `Edit FAQ ${faq.question}` }))
    const editDialog = screen.getByRole('dialog', { name: 'Edit FAQ' })
    await user.clear(within(editDialog).getByLabelText('Answer'))
    await user.type(within(editDialog).getByLabelText('Answer'), updatedFaq.answer)
    await user.click(within(editDialog).getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('FAQ updated.')).toBeInTheDocument()
    expect(update).toHaveBeenCalledWith(faq.id, { question: faq.question, answer: updatedFaq.answer })
    await user.click(await screen.findByRole('button', { name: `Delete FAQ ${faq.question}` }))
    const confirmation = screen.getByRole('dialog', { name: 'Delete this FAQ?' })
    await user.click(within(confirmation).getByRole('button', { name: 'Delete' }))

    await waitFor(() => expect(remove).toHaveBeenCalledWith(faq.id))
    expect(await screen.findByText('FAQ deleted.')).toBeInTheDocument()
    expect(await screen.findByText('No FAQs yet')).toBeInTheDocument()
  })
})
