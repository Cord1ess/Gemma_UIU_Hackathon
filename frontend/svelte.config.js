import adapter from '@sveltejs/adapter-static';

/** @type {import('@sveltejs/kit').Config} */
export default {
  kit: {
    adapter: adapter({ fallback: 'index.html' }),
    // GitHub Pages serves the showcase from /docs; the app itself runs locally.
    paths: { base: '' }
  }
};
