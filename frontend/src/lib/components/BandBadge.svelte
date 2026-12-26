<script>
  import { t } from '$lib/i18n';

  let { band = 'INSUFFICIENT', size = 'lg' } = $props();

  // Shape carries the meaning as much as colour — this prints in greyscale.
  const MAP = {
    REFER_NOW: { color: 'var(--band-refer)', shape: 'triangle' },
    REVIEW: { color: 'var(--band-review)', shape: 'dot' },
    LOW_CONCERN: { color: 'var(--band-low)', shape: 'ring' },
    INSUFFICIENT: { color: 'var(--band-insuf)', shape: 'dash' }
  };

  let cfg = $derived(MAP[band] ?? MAP.INSUFFICIENT);
</script>

<div class="band {size}" style="--band-color: {cfg.color}">
  <svg class="icon" viewBox="0 0 16 16" aria-hidden="true">
    {#if cfg.shape === 'triangle'}
      <path d="M8 1.5 15 14.5H1z" fill="currentColor" />
    {:else if cfg.shape === 'dot'}
      <circle cx="8" cy="8" r="6" fill="currentColor" />
    {:else if cfg.shape === 'ring'}
      <circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" stroke-width="2.5" />
    {:else}
      <rect x="2" y="6.75" width="12" height="2.5" rx="1.25" fill="currentColor" />
    {/if}
  </svg>
  <div class="labels">
    <strong>{$t('band.' + band)}</strong>
    <span class="en">{band.replace('_', ' ')}</span>
  </div>
</div>

<style>
  /* Tinted surface + saturated small marks. Never a large filled block —
     see docs/DESIGN.md §7: this is what keeps --warning legible on light. */
  .band {
    display: flex;
    align-items: center;
    gap: var(--s3);
    padding: var(--s3) var(--s4);
    border-radius: var(--r-md);
    border: 1px solid var(--border);
    border-left: 4px solid var(--band-color);
    background: color-mix(in oklab, var(--band-color) 10%, var(--surface));
    color: var(--ink);
  }
  .icon {
    width: 22px;
    height: 22px;
    flex: none;
    color: var(--band-color);
  }
  .sm .icon {
    width: 16px;
    height: 16px;
  }
  .labels {
    display: flex;
    flex-direction: column;
    line-height: 1.3;
    min-width: 0;
  }
  .lg strong {
    font-size: 1.125rem;
  }
  .sm {
    padding: var(--s1) var(--s2);
    gap: var(--s2);
  }
  .sm strong {
    font-size: 0.875rem;
  }
  .en {
    font-size: 0.75rem;
    color: var(--ink-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-family: var(--font-latin);
  }
  .sm .en {
    display: none;
  }
</style>
