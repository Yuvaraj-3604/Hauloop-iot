import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import tailwindcss from '@tailwindcss/vite';
import { fileURLToPath, URL } from 'node:url';

import { readFileSync } from 'node:fs';

// One switch for the backend: frontend/server.config.json -> "active": "local" | "dev" | "production"
// (override for one run:  set VITE_SERVER=local  or  set VITE_BACKEND_URL=http://host:port)
const SRV = JSON.parse(readFileSync(new URL('./server.config.json', import.meta.url), 'utf8'));
const ACTIVE = process.env.VITE_SERVER || SRV.active;
const BACKEND = process.env.VITE_BACKEND_URL || SRV.servers[ACTIVE];
if (!BACKEND) throw new Error(`server.config.json: no URL for "${ACTIVE}" - paste it in "servers"`);
console.log(`\n  Hauloop backend: ${ACTIVE.toUpperCase()} -> ${BACKEND}\n`);

export default defineConfig({
  // npm run build: call active server directly unless on Vercel (where vercel.json rewrites proxy /api, /iot, /mock, /bridge)
  define: { 'import.meta.env.VITE_API_BASE': JSON.stringify(process.env.VITE_API_BASE ?? (process.argv.includes('build') && !process.env.VERCEL ? BACKEND : '')),
            'import.meta.env.VITE_SERVER_NAME': JSON.stringify(ACTIVE) },
  plugins: [vue(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    port: 5173,
    proxy: {
      '/api': BACKEND,
      '/iot': BACKEND,
      '/mock': BACKEND,
      '/bridge': BACKEND,
      '/ws': { target: BACKEND.replace('http', 'ws'), ws: true }
    }
  }
});
