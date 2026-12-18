import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

const defaultPublicSiteUrl = 'https://efimenko-wp-2026-efimkka.msk1.amvera.tech'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  const [repositoryOwner, repositoryName] = (process.env.GITHUB_REPOSITORY ?? '').split('/')
  const isProjectPage =
    process.env.GITHUB_ACTIONS === 'true' &&
    repositoryName &&
    repositoryName.toLowerCase() !== `${repositoryOwner}.github.io`.toLowerCase()

  return {
    base: isProjectPage ? `/${repositoryName}/` : '/',
    define: {
      'import.meta.env.VITE_PUBLIC_SITE_URL': JSON.stringify(
        env.VITE_PUBLIC_SITE_URL ?? defaultPublicSiteUrl,
      ),
    },
    plugins: [vue()],
    server: {
      proxy: {
        '/api': {
          target: process.env.BACKEND_URL ?? 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
  }
})
