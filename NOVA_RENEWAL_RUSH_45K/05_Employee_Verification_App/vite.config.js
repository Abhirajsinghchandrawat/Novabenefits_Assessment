import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { viteSingleFile } from 'vite-plugin-singlefile'

// Single-file build: dist/index.html opens directly from disk (no server needed).
export default defineConfig({ plugins: [react(), viteSingleFile()], base: './' })
