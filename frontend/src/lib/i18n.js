import { writable, derived } from 'svelte/store';
import { browser } from '$app/environment';
import en from './locales/en.json';
import bn from './locales/bn.json';

const dict = { en, bn };

// Bangla is the default — the user is a Bangladeshi clinic technician.
export const lang = writable((browser && localStorage.getItem('nirnoy-lang')) || 'bn');

lang.subscribe((v) => {
  if (!browser) return;
  localStorage.setItem('nirnoy-lang', v);
  document.documentElement.lang = v; // screen readers need this
});

/** t('some.key') — falls back en → raw key. A missing string shows the key, never a blank. */
export const t = derived(lang, ($l) => (key) => dict[$l]?.[key] ?? dict.en[key] ?? key);

export function toggleLang() {
  lang.update((l) => (l === 'bn' ? 'en' : 'bn'));
}
