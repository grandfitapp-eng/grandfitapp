import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig({
  plugins: [
    tailwindcss(),
    svelte(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'icons/apple-touch-icon.png', 'icons/icon-192.png', 'icons/icon-512.png'],
      manifest: {
        name: 'GrandFit — Nutrição & Calorias',
        short_name: 'GrandFit',
        description: 'Contador de calorias, macros e código de barras brasileiro, rápido e offline-first.',
        lang: 'pt-BR',
        dir: 'ltr',
        start_url: '/?source=pwa',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait-primary',
        background_color: '#F4F8F6',
        theme_color: '#F4F8F6',
        categories: ['health', 'fitness', 'lifestyle'],
        icons: [
          { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          {
            src: '/icons/icon-512-maskable.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable'
          }
        ]
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,png,ico}'],
        globIgnores: ['**/scanner-*.js', '**/zxing*.wasm'],
        navigateFallback: '/index.html',
        // Recebe e exibe os lembretes (Web Push).
        importScripts: ['push-sw.js'],
        runtimeCaching: [
          // Só o catálogo. Diário, perfil, treinos e favoritos já têm cópia própria no aparelho:
          // guardar essas respostas aqui devolveria dados velhos, ou de outra conta, como atuais.
          {
            urlPattern: /\/api\/v1\/(foods\/search|exercises\/catalog)/i,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'grandfit-catalog-v2',
              networkTimeoutSeconds: 4,
              expiration: { maxEntries: 150, maxAgeSeconds: 60 * 60 * 24 * 7 }
            }
          },
          {
            urlPattern: /\/media\/exercises\/.+\.webp$/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'grandfit-exercise-media-v1',
              expiration: { maxEntries: 1200, maxAgeSeconds: 60 * 60 * 24 * 30 }
            }
          },
          {
            urlPattern: /\.(?:wasm)$/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'grandfit-scanner-wasm-v1',
              expiration: { maxEntries: 5, maxAgeSeconds: 60 * 60 * 24 * 90 }
            }
          }
        ]
      }
    })
  ],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true
      },
      '/health': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true
      }
    }
  },
  preview: {
    host: '0.0.0.0',
    port: 4173,
    allowedHosts: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true
      },
      '/health': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true
      }
    }
  },
  build: {
    target: 'es2022',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('zxing-wasm')) return 'scanner-zxing';
          return undefined;
        }
      }
    }
  }
});
