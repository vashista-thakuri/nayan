import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    outDir: '../nayan/static',
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    proxy: {
      '/chat': 'http://localhost:8000',
      '/memory': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
      '/tools': 'http://localhost:8000',
      '/dashboard': 'http://localhost:8000',
    },
  },
})
