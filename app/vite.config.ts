import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Localhost only (DEC-047): the API is the Python server started by scripts/app/serve.py.
export default defineConfig({
  plugins: [react()],
  server: { host: '127.0.0.1', port: 5173, proxy: { '/api': 'http://127.0.0.1:8765' } },
  test: { environment: 'jsdom' },
})
