import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: 'charts', test: /node_modules\/recharts/ },
            { name: 'vendor', test: /node_modules\/(react|react-dom|axios|lucide-react)/ },
          ],
        },
      },
    },
  },
})
