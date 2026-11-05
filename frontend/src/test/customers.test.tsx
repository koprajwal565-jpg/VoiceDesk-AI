import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { CustomersPage } from '../pages/CustomersPage'
import { businessApi } from '../services/api'
import type { Customer } from '../types/business'
import { renderPage } from './render'

const customer: Customer = {
  id: 'customer-1',
  name: 'Casey Customer',
  phone: '+15550101010',
  email: 'casey@example.com',
  notes: 'Prefers mornings',
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
}
const updatedCustomer = { ...customer, name: 'Casey Updated', notes: 'Updated notes' }

describe('customer management', () => {
  it('creates, edits, and deletes a customer through confirmed API-backed actions', async () => {
    vi.spyOn(businessApi, 'listCustomers')
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([customer])
      .mockResolvedValueOnce([updatedCustomer])
      .mockResolvedValueOnce([])
    const create = vi.spyOn(businessApi, 'createCustomer').mockResolvedValue(customer)
    const update = vi.spyOn(businessApi, 'updateCustomer').mockResolvedValue(updatedCustomer)
    const remove = vi.spyOn(businessApi, 'deleteCustomer').mockResolvedValue()
    const user = userEvent.setup()
    renderPage(<CustomersPage />)

    await user.click((await screen.findAllByRole('button', { name: 'Add customer' }))[0])
    const addDialog = screen.getByRole('dialog', { name: 'Add customer' })
    await user.type(within(addDialog).getByLabelText('Name'), customer.name)
    await user.type(within(addDialog).getByLabelText('Phone'), customer.phone!)
    await user.type(within(addDialog).getByLabelText('Email'), customer.email!)
    await user.type(within(addDialog).getByLabelText('Notes'), customer.notes!)
    await user.click(within(addDialog).getByRole('button', { name: 'Add customer' }))

    expect(await screen.findByText('Customer added.')).toBeInTheDocument()
    expect(create).toHaveBeenCalledWith({
      name: customer.name,
      phone: customer.phone,
      email: customer.email,
      notes: customer.notes,
    })
    await user.click(await screen.findByRole('button', { name: `Edit ${customer.name}` }))
    await user.clear(screen.getByLabelText('Name'))
    await user.type(screen.getByLabelText('Name'), updatedCustomer.name)
    await user.clear(screen.getByLabelText('Notes'))
    await user.type(screen.getByLabelText('Notes'), updatedCustomer.notes!)
    await user.click(within(screen.getByRole('dialog', { name: 'Edit customer' })).getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Customer updated.')).toBeInTheDocument()
    expect(update).toHaveBeenCalledWith(customer.id, {
      name: updatedCustomer.name,
      phone: customer.phone,
      email: customer.email,
      notes: updatedCustomer.notes,
    })
    await user.click(await screen.findByRole('button', { name: `Delete ${updatedCustomer.name}` }))
    const confirmation = screen.getByRole('dialog', { name: 'Delete this customer?' })
    expect(confirmation).toHaveTextContent(updatedCustomer.name)
    await user.click(within(confirmation).getByRole('button', { name: 'Delete' }))

    await waitFor(() => expect(remove).toHaveBeenCalledWith(customer.id))
    expect(await screen.findByText('Customer deleted.')).toBeInTheDocument()
    expect(await screen.findByText('No customers yet')).toBeInTheDocument()
  })
})
