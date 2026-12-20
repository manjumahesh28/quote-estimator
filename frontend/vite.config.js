import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development the React app (port 5173) forwards API calls to Django (port 8000).
// In production Vercel serves the built app and the Django API from the same domain.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/admin': 'http://127.0.0.1:8000',
    },
  },
})
