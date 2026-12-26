import { readFileSync } from 'node:fs'
import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { parse } from 'yaml'

interface FrontendConfig {
  dev_server?: { host?: string; port?: number }
  api?: { url?: string }
}

// Settings live in config.yaml next to this file, so nobody has to edit code to change a port.
const config = (parse(readFileSync(path.resolve(import.meta.dirname, 'config.yaml'), 'utf8')) ?? {}) as FrontendConfig

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, 'src') } },
  server: {
    host: config.dev_server?.host ?? 'localhost',
    port: config.dev_server?.port ?? 5173,
    strictPort: true,
    // The API is proxied so the browser talks to one origin and needs no CORS setup in development.
    proxy: { '/api': config.api?.url ?? 'http://127.0.0.1:8000' },
  },
})
