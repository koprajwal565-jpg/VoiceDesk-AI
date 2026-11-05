import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import { ToastProvider } from '../components/ToastProvider'
import { AppointmentsPage } from '../pages/AppointmentsPage'
import { businessApi } from '../services/api'
import type { Appointment, BusinessProfile, Customer } from '../types/business'

const customer: Customer = {
  id: 'customer-1',
  name: 'Casey Customer',
  phone: null,
  email: 'casey@example.com',
  notes: null,
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
}
const appointment: Appointment = {
  id: 'appointment-1',
  customer_id: customer.id,
  customer_name: customer.name,
  service: 'Consultation',
  starts_at: '2027-01-15T10:00:00Z',
  ends_at: '2027-01-15T10:30:00Z',
  status: 'confirmed',
  notes: 'Bring paperwork',
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
}
const updatedAppointment = { ...appointment, service: 'Follow-up' }
const businessProfile: BusinessProfile = {
  id: 'business-1',
  name: 'Northside Clinic',
  industry: 'Healthcare',
  description: null,
  contact_phone: null,
  contact_email: null,
  address: null,
  timezone: 'UTC',
  working_hours: {},
}

describe('appointment management', () => {
  it('moves the selected day into the displayed month after navigation', async () => {
    vi.spyOn(businessApi, 'listAppointments').mockResolvedValue([])
    vi.spyOn(businessApi, 'listCustomers').mockResolvedValue([customer])
    vi.spyOn(businessApi, 'getProfile').mockResolvedValue(businessProfile)

    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <ToastProvider><AppointmentsPage /></ToastProvider>
      </MemoryRouter>,
    )

    await user.click(await screen.findByRole('button', { name: 'Calendar' }))
    const monthHeading = screen.getByRole('heading', { name: /^[A-Za-z]+ \d{4}$/ })
    const initialMonth = monthHeading.textContent
    await user.click(screen.getByRole('button', { name: 'Next month' }))

    expect(monthHeading).not.toHaveTextContent(initialMonth ?? '')
    expect(screen.getByRole('gridcell', { name: /^\d{4}-\d{2}-01$/ })).toHaveAttribute('aria-pressed', 'true')
  })

  it('keeps Shift+Tab inside the appointment dialog from its initial focus', async () => {
    vi.spyOn(businessApi, 'listAppointments').mockResolvedValue([])
    vi.spyOn(businessApi, 'listCustomers').mockResolvedValue([customer])
    vi.spyOn(businessApi, 'getProfile').mockResolvedValue(businessProfile)

    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <ToastProvider><AppointmentsPage /></ToastProvider>
      </MemoryRouter>,
    )

    await user.click((await screen.findAllByRole('button', { name: 'New appointment' }))[0])
    const dialog = screen.getByRole('dialog', { name: 'New appointment' })
    const lastControl = within(dialog).getByRole('button', { name: 'Create appointment' })

    expect(dialog).toHaveFocus()
    await user.keyboard('{Shift>}{Tab}{/Shift}')
    expect(lastControl).toHaveFocus()
  })

  it('creates, edits, and deletes an appointment after confirming the destructive action', async () => {
    vi.spyOn(businessApi, 'listAppointments')
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([appointment])
      .mockResolvedValueOnce([updatedAppointment])
      .mockResolvedValueOnce([])
    vi.spyOn(businessApi, 'listCustomers').mockResolvedValue([customer])
    vi.spyOn(businessApi, 'getProfile').mockResolvedValue(businessProfile)
    const create = vi.spyOn(businessApi, 'createAppointment').mockResolvedValue(appointment)
    const update = vi.spyOn(businessApi, 'updateAppointment').mockResolvedValue(updatedAppointment)
    const remove = vi.spyOn(businessApi, 'deleteAppointment').mockResolvedValue()
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <ToastProvider><AppointmentsPage /></ToastProvider>
      </MemoryRouter>,
    )

    await user.click((await screen.findAllByRole('button', { name: 'New appointment' }))[0])
    const createDialog = screen.getByRole('dialog', { name: 'New appointment' })
    await user.selectOptions(within(createDialog).getByLabelText('Customer'), customer.id)
    await user.type(within(createDialog).getByLabelText('Service'), 'Consultation')
    await user.type(within(createDialog).getByLabelText('Starts at'), '2027-01-15T10:00')
    await user.type(within(createDialog).getByLabelText('Ends at'), '2027-01-15T10:30')
    await user.click(within(createDialog).getByRole('button', { name: 'Create appointment' }))

    expect(await screen.findByText('Appointment created.')).toBeInTheDocument()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({
      customer_id: customer.id,
      service: 'Consultation',
      status: 'confirmed',
    }))
    await user.click(await screen.findByRole('button', { name: `Edit appointment for ${customer.name}` }))
    const editDialog = screen.getByRole('dialog', { name: 'Edit appointment' })
    await user.clear(within(editDialog).getByLabelText('Service'))
    await user.type(within(editDialog).getByLabelText('Service'), updatedAppointment.service)
    await user.click(within(editDialog).getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Appointment updated.')).toBeInTheDocument()
    expect(update).toHaveBeenCalledWith(appointment.id, expect.objectContaining({ service: 'Follow-up' }))
    await user.click(await screen.findByRole('button', { name: `Delete appointment for ${customer.name}` }))
    const confirmation = screen.getByRole('dialog', { name: 'Delete this appointment?' })
    await user.click(within(confirmation).getByRole('button', { name: 'Delete appointment' }))

    await waitFor(() => expect(remove).toHaveBeenCalledWith(appointment.id))
    expect(await screen.findByText('Appointment deleted.')).toBeInTheDocument()
    expect(await screen.findByText('No appointments yet')).toBeInTheDocument()
  })
})
