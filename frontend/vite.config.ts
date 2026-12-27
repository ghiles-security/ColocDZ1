import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// En développement, Vite relaie les appels vers FastAPI : pas de CORS ni d'URL à configurer.
const API_TARGET = process.env.API_PROXY_TARGET ?? 'http://localhost:8000';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { '/api': API_TARGET, '/health': API_TARGET, '/docs': API_TARGET },
  },
});
