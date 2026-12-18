import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In development the Vite dev server proxies /api to the FastAPI server, so the browser sees a
// single origin (no CORS). In production, nginx does the same job (see nginx.conf).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': process.env.VITE_PROXY_TARGET ?? 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.js'],
    globals: true,
  },
});
