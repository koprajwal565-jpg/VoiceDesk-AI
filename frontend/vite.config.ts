import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'
import { loadEnv } from 'vite'

function validateProductionApiUrl(value: string | undefined): void {
  if (!value) {
    throw new Error('VITE_API_BASE_URL must be set to an HTTPS URL for production builds.')
  }

  let url: URL
  try {
    url = new URL(value)
  } catch {
    throw new Error('VITE_API_BASE_URL must be a valid HTTPS URL for production builds.')
  }
  if (
    url.protocol !== 'https:'
    || !url.host
    || url.username
    || url.password
    || url.search
    || url.hash
  ) {
    throw new Error('VITE_API_BASE_URL must be a valid HTTPS URL for production builds.')
  }
}

export default defineConfig(({ command, mode }) => {
  if (command === 'build' && mode !== 'development') {
    const env = loadEnv(mode, process.cwd(), 'VITE_')
    validateProductionApiUrl(env.VITE_API_BASE_URL)
  }

  return {
    plugins: [react()],
    test: {
      environment: 'jsdom',
      setupFiles: './src/test/setup.ts',
      clearMocks: true,
      restoreMocks: true,
      testTimeout: 15000,
      exclude: ['e2e/**', 'node_modules/**'],
    },
  }
})
