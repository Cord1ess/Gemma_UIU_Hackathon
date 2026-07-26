import { writable } from 'svelte/store';
import { browser } from '$app/environment';

const KEY = 'nirnoy-theme';

/** 'system' | 'light' | 'dark' */
export const theme = writable(
  (browser && localStorage.getItem(KEY)) || 'system'
);

theme.subscribe((t) => {
  if (!browser) return;
  if (t === 'system') {
    delete document.documentElement.dataset.theme;
    localStorage.removeItem(KEY);
  } else {
    document.documentElement.dataset.theme = t;
    localStorage.setItem(KEY, t);
  }
});

const CYCLE = { system: 'light', light: 'dark', dark: 'system' };
export function cycleTheme() {
  theme.update((t) => CYCLE[t] ?? 'system');
}
