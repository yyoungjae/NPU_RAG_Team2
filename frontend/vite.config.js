import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 개발 서버 설정. /api로 시작하는 요청은 로컬 FastAPI로 넘긴다.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
