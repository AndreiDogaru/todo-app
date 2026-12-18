import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Where the FastAPI app runs. Set API_URL to test against another port.
const apiUrl = process.env.API_URL ?? 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The dev server forwards API calls to FastAPI, so the browser sees a single
    // address and the API needs no CORS setup.
    proxy: {
      '/auth': apiUrl,
      '/tags': apiUrl,
      '/todos': apiUrl,
    },
  },
})
