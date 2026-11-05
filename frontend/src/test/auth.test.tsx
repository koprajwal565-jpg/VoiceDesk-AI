import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../services/api'
import type { AuthResponse } from '../types/auth'
import { renderAuthPage } from './render'

const session: AuthResponse = {
  access_token: 'test-access-token',
  token_type: 'bearer',
  user: {
    id: 'user-1',
    email: 'owner@example.com',
    full_name: 'Jordan Lee',
    business: { id: 'business-1', name: 'Northside Clinic', industry: 'Healthcare' },
  },
}

describe('authentication flows', () => {
  beforeEach(() => {
    vi.spyOn(api, 'restoreSession').mockResolvedValue(null)
  })

  it('validates login input and authenticates a user', async () => {
    vi.spyOn(api.authApi, 'login').mockResolvedValue(session)
    const user = userEvent.setup()
    renderAuthPage('login')

    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText('Enter a valid email address')).toBeInTheDocument()
    expect(screen.getByText('Enter your password')).toBeInTheDocument()

    await user.type(screen.getByPlaceholderText('you@company.com'), 'owner@example.com')
    await user.type(screen.getByPlaceholderText('Your password'), 'secure-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByText('Dashboard loaded')).toBeInTheDocument()
    expect(api.authApi.login).toHaveBeenCalledWith({ email: 'owner@example.com', password: 'secure-password' })
  })

  it('submits business onboarding with validated fields', async () => {
    vi.spyOn(api.authApi, 'register').mockResolvedValue(session)
    const user = userEvent.setup()
    renderAuthPage('signup')

    await user.type(screen.getByLabelText('Your name'), 'Jordan Lee')
    await user.type(screen.getByLabelText('Business name'), 'Northside Clinic')
    await user.type(screen.getByLabelText('Work email'), 'owner@example.com')
    await user.selectOptions(screen.getByLabelText('Industry'), 'Healthcare')
    await user.type(screen.getByLabelText('Password'), 'a-long-secure-password')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    await waitFor(() => expect(api.authApi.register).toHaveBeenCalledWith({
      full_name: 'Jordan Lee',
      email: 'owner@example.com',
      password: 'a-long-secure-password',
      business_name: 'Northside Clinic',
      industry: 'Healthcare',
    }))
    expect(await screen.findByText('Dashboard loaded')).toBeInTheDocument()
  })

  it('shows API login errors without navigating', async () => {
    vi.spyOn(api.authApi, 'login').mockRejectedValue(new Error('Invalid credentials'))
    const user = userEvent.setup()
    renderAuthPage('login')

    await user.type(screen.getByPlaceholderText('you@company.com'), 'owner@example.com')
    await user.type(screen.getByPlaceholderText('Your password'), 'incorrect-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Unable to reach VoiceDesk AI')
    expect(screen.queryByText('Dashboard loaded')).not.toBeInTheDocument()
  })
})
