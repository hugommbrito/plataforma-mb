import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Em desenvolvimento, o Vite (:5173) repassa ao Django tudo o que é do backend. O navegador só
// enxerga localhost:5173 e o proxy mantém esse Host, então sessão e CSRF funcionam como em produção
// (mesma origem), sem CORS. BACKEND_URL troca a porta do Django, se preciso.
const backend = { target: process.env.BACKEND_URL ?? 'http://localhost:8000', changeOrigin: false }

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, 'src') },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': backend,
      '/admin': backend,
      '/static': backend,
      '/documentos': backend,
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
  },
})
