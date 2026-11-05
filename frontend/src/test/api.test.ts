import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, businessApi, getApiBaseUrl, restoreSession, setAccessToken } from '../services/api'

describe('API error handling', () => {
  let fetchMock: ReturnType<typeof vi.fn<typeof fetch>>

  beforeEach(() => {
    fetchMock = vi.fn<typeof fetch>()
    vi.stubGlobal('fetch', fetchMock)
    setAccessToken(null)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('requires HTTPS for production API URLs', () => {
    expect(getApiBaseUrl('https://api.example.com/', true)).toBe('https://api.example.com')
    expect(() => getApiBaseUrl('http://api.example.com', true)).toThrow(
      'The API URL must use HTTPS in production.',
    )
    expect(() => getApiBaseUrl('file:///etc/passwd', false)).toThrow('The API URL is invalid.')
    expect(() => getApiBaseUrl('https://user:secret@api.example.com', false)).toThrow(
      'The API URL is invalid.',
    )
  })

  it('formats FastAPI validation details as a readable API error', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({
      detail: [{ loc: ['body', 'name'], msg: 'Field required' }],
    }), { status: 422, headers: { 'Content-Type': 'application/json' } }))

    await expect(businessApi.getProfile()).rejects.toMatchObject({
      name: 'ApiError',
      status: 422,
      message: 'body.name: Field required',
    } satisfies Partial<ApiError>)
  })

  it('treats a missing refresh cookie as signed out but propagates service failures', async () => {
    fetchMock.mockResolvedValueOnce(new Response('', { status: 401 }))
    await expect(restoreSession()).resolves.toBeNull()

    fetchMock.mockRejectedValueOnce(new TypeError('Network unavailable'))
    await expect(restoreSession()).rejects.toThrow('Network unavailable')
  })
})
