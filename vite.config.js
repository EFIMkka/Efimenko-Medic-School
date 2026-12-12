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
})
