import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

const [repositoryOwner, repositoryName] = (process.env.GITHUB_REPOSITORY ?? '').split('/')
const isProjectPage =
  process.env.GITHUB_ACTIONS === 'true' &&
  repositoryName &&
  repositoryName.toLowerCase() !== `${repositoryOwner}.github.io`.toLowerCase()

export default defineConfig({
  base: isProjectPage ? `/${repositoryName}/` : '/',
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: process.env.BACKEND_URL ?? 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
