import { defineConfig, type PluginOption } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// Lazy-load vite-plugin-compression to avoid warnings when not installed
async function compressionPlugin(): Promise<PluginOption[]> {
  try {
    const mod = await import('vite-plugin-compression')
    const viteCompression = mod.default ?? mod
    return [
      viteCompression({
        algorithm: 'gzip',
        ext: '.gz',
        threshold: 1024,
      }),
    ]
  } catch {
    return []
  }
}

export default defineConfig(async ({ mode }) => {
  const isProd = mode === 'production'

  return {
    plugins: [
      react(),
      ...(isProd ? await compressionPlugin() : []),
    ],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    server: {
      port: 1003,
      host: 'localhost',
      proxy: {
        '/api': {
          target: 'http://localhost:2002',
          changeOrigin: true,
        },
      },
    },
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            'vendor-react': ['react', 'react-dom', 'react-router-dom'],
            'vendor-antd': ['antd', '@ant-design/icons', '@ant-design/pro-components'],
            'vendor-charts': ['echarts', 'echarts-for-react'],
            'vendor-utils': ['axios', 'dayjs'],
          },
        },
      },
      chunkSizeWarningLimit: 1000,
      target: 'es2020',
      minify: 'terser',
      terserOptions: {
        compress: {
          drop_console: isProd,
          drop_debugger: true,
        },
      },
      sourcemap: !isProd,
      cssCodeSplit: true,
      reportCompressedSize: isProd,
    },
    optimizeDeps: {
      include: [
        'react',
        'react-dom',
        'react-router-dom',
        'antd',
        '@ant-design/icons',
        'axios',
        'dayjs',
        'echarts',
      ],
    },
  }
})
