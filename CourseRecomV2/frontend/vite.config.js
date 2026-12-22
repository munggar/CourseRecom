import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  // Views use React state. Unknown paths (including API docs) must return 404
  // instead of a successful SPA fallback on the standalone frontend.
  appType: 'mpa',
  plugins: [react(), {
    name: 'preview-security-headers',
    configurePreviewServer(server) {
      server.middlewares.use((request, response, next) => {
        if (!request.url.startsWith('/api/')) {
          response.setHeader('Content-Security-Policy',
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; " +
            "form-action 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:")
          response.setHeader('X-Frame-Options', 'DENY')
          response.setHeader('X-Content-Type-Options', 'nosniff')
          if (request.socket.encrypted || request.headers['x-forwarded-proto']?.split(',')[0].trim() === 'https') {
            response.setHeader('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
          }
        }
        next()
      })
    },
  }],
  server: {
    proxy: {
      '/api': {
        target: process.env.API_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    allowedHosts: [
      'courserecom.onrender.com',
      '.onrender.com',
    ],
    proxy: {
      '/api': {
        target: process.env.API_PROXY_TARGET || 'http://backend:8000',
        changeOrigin: true,
      },
    },
  },
})
