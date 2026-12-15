import { defineConfig } from 'vite';

export default defineConfig({
  server: {
    host: '127.0.0.1', port: 8180, strictPort: true,
    proxy: Object.fromEntries(['/api', '/apidocs', '/apispec_1.json', '/flasgger_static'].map(path => [path, 'http://127.0.0.1:8181'])),
  },
});
