import { sveltekit } from '@sveltejs/kit/vite';

export default {
  plugins: [sveltekit()],
  server: {
    proxy: {
      // dev: forward API calls to the local FastAPI engine
      '/api': 'http://127.0.0.1:8000'
    }
  }
};
