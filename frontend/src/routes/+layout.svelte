<script>
  import '../app.css';
  import { t, lang, toggleLang } from '$lib/i18n';
  import { theme, cycleTheme } from '$lib/theme';
  import { health } from '$lib/api';
  import { onMount } from 'svelte';

  let { children } = $props();
  let engine = $state({ ok: null });

  onMount(async () => {
    engine = await health();
  });

  const THEME_LABEL = { system: 'theme.system', light: 'theme.light', dark: 'theme.dark' };
</script>

<header>
  <div class="bar">
    <a class="brand" href="/">
      <strong>{$t('app.title')}</strong>
      <span class="tag">{$t('app.tagline')}</span>
    </a>

    <nav>
      <a href="/">{$t('nav.new')}</a>
      <a href="/patients">{$t('nav.patients')}</a>
      <a href="/dashboard">{$t('nav.dashboard')}</a>
    </nav>

    <div class="controls">
      <button type="button" onclick={toggleLang} aria-label="Switch language">
        {$lang === 'bn' ? 'EN' : 'বাংলা'}
      </button>
      <button type="button" onclick={cycleTheme} aria-label={$t(THEME_LABEL[$theme])}>
        {$theme === 'dark' ? '●' : $theme === 'light' ? '○' : '◐'}
      </button>
    </div>
  </div>

  {#if engine.ok === false}
    <p class="banner">
      <span>
        {$t('error.backend')}
        {#if engine.detail}<em>{engine.detail}</em>{/if}
      </span>
      <button type="button" onclick={async () => (engine = await health())}>
        {$t('action.retry')}
      </button>
    </p>
  {/if}
</header>

<main>
  {@render children()}
</main>

<footer>{$t('app.disclaimer')}</footer>

<style>
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 10;
  }
  .bar {
    max-width: 1200px;
    margin: 0 auto;
    padding: var(--s3) var(--s4);
    display: flex;
    align-items: center;
    gap: var(--s4);
    flex-wrap: wrap;
  }
  .brand {
    text-decoration: none;
    color: inherit;
    display: flex;
    flex-direction: column;
    line-height: 1.2;
    margin-right: auto;
  }
  .brand strong {
    font-size: 1.125rem;
  }
  .tag {
    font-size: 0.75rem;
    color: var(--ink-muted);
  }
  nav {
    display: flex;
    gap: var(--s4);
    font-size: 0.875rem;
  }
  nav a {
    color: var(--ink-2);
    text-decoration: none;
    padding: var(--s2) 0;
  }
  nav a:hover {
    color: var(--ink);
  }
  .controls {
    display: flex;
    gap: var(--s2);
  }
  .controls button {
    min-width: 44px;
    min-height: 44px;
    background: none;
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    color: var(--ink-2);
    cursor: pointer;
  }
  .controls button:hover {
    background: var(--surface-2);
  }
  .banner {
    margin: 0;
    padding: var(--s3) var(--s4);
    background: color-mix(in oklab, var(--critical) 12%, var(--surface));
    border-top: 1px solid var(--border);
    font-size: 0.875rem;
    display: flex;
    gap: var(--s3);
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
  }
  .banner em {
    display: block;
    font-style: normal;
    font-size: 0.75rem;
    color: var(--ink-2);
    font-family: var(--font-latin);
  }
  .banner button {
    background: none;
    border: 1px solid var(--critical);
    color: var(--ink);
    border-radius: var(--r-sm);
    padding: var(--s1) var(--s3);
    min-height: 32px;
    cursor: pointer;
  }
  main {
    max-width: 1200px;
    margin: 0 auto;
    padding: var(--s5) var(--s4);
  }
  footer {
    max-width: 1200px;
    margin: 0 auto;
    padding: var(--s5) var(--s4) var(--s7);
    text-align: center;
    font-size: 0.8125rem;
    color: var(--ink-muted);
  }
  @media print {
    header,
    nav,
    .controls {
      display: none;
    }
  }
</style>
