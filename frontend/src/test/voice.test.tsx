import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { VoiceReceptionistPage } from '../pages/VoiceReceptionistPage'
import { voiceApi } from '../services/api'
import type { VoiceSession, VoiceTurn } from '../types/voice'
import { renderPage } from './render'

const session: VoiceSession = {
  id: 'session-1',
  business_id: 'business-1',
  customer_id: null,
  status: 'active',
  summary: null,
  started_at: new Date().toISOString(),
  ended_at: null,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  messages: [{
    id: 'greeting-1',
    role: 'assistant',
    content: 'Welcome to the clinic.',
    created_at: new Date().toISOString(),
  }],
}

describe('mock voice receptionist', () => {
  it('starts a text-only session, displays the transcript, and ends it', async () => {
    const start = vi.spyOn(voiceApi, 'startSession').mockResolvedValue(session)
    const send = vi.spyOn(voiceApi, 'sendMessage').mockResolvedValue({
      session_id: session.id,
      status: 'active',
      human_handoff: false,
      user_message: {
        id: 'user-1',
        role: 'user',
        content: 'What time do you open?',
        created_at: new Date().toISOString(),
      },
      assistant_message: {
        id: 'assistant-1',
        role: 'assistant',
        content: 'We open at nine.',
        created_at: new Date().toISOString(),
      },
    } satisfies VoiceTurn)
    const end = vi.spyOn(voiceApi, 'endSession').mockResolvedValue({
      ...session,
      status: 'ended',
      ended_at: new Date().toISOString(),
      messages: [
        ...session.messages,
        {
          id: 'user-1',
          role: 'user',
          content: 'What time do you open?',
          created_at: new Date().toISOString(),
        },
        {
          id: 'assistant-1',
          role: 'assistant',
          content: 'We open at nine.',
          created_at: new Date().toISOString(),
        },
      ],
    })
    const user = userEvent.setup()
    renderPage(<VoiceReceptionistPage />)

    expect(screen.getByText(/audio mode is available only when STT\/TTS providers are explicitly configured/i)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /start mock call/i }))
    expect(start).toHaveBeenCalledOnce()

    await user.type(screen.getByLabelText('Type a message'), 'What time do you open?')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(await screen.findByText('We open at nine.')).toBeInTheDocument()
    expect(send).toHaveBeenCalledWith(session.id, 'What time do you open?')

    await user.click(screen.getByRole('button', { name: /end call/i }))
    expect(end).toHaveBeenCalledWith(session.id)
    expect(await screen.findByText('Call ended')).toBeInTheDocument()
  })
})
