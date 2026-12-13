import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'node:path'

const backendTarget = process.env.OAS_BACKEND_URL || 'http://127.0.0.1:22267'

export default defineConfig({
  plugins: [vue()],
  base: '/',
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  build: {
    outDir: path.resolve(__dirname, '../module/server/web/ui'),
    emptyOutDir: true,
    sourcemap: false,
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: {
      '/home': { target: backendTarget, changeOrigin: true },
      '/tool': { target: backendTarget, changeOrigin: true, ws: true },
      '/test': { target: backendTarget, changeOrigin: true },
      '/script_menu': { target: backendTarget, changeOrigin: true },
      '/config': { target: backendTarget, changeOrigin: true },
      '/ws': { target: backendTarget, ws: true, changeOrigin: true },
    },
  },
})
