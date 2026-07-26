<script>
  import { t } from '$lib/i18n';

  // stages: [{ key, state: 'pending'|'active'|'done'|'failed', ms?, message? }]
  let { stages = [], startedAt = null } = $props();

  // Live counter for the active stage. Users tolerate a long wait they can see moving.
  let now = $state(Date.now());
  $effect(() => {
    if (!stages.some((s) => s.state === 'active')) return;
    const id = setInterval(() => (now = Date.now()), 100);
    return () => clearInterval(id);
  });

  function elapsed(s) {
    if (s.state === 'done' || s.state === 'failed') return (s.ms / 1000).toFixed(1) + 's';
    if (s.state === 'active' && s.startedAt) return ((now - s.startedAt) / 1000).toFixed(0) + 's…';
    return '';
  }
</script>

<ul class="pipeline" aria-live="polite">
  {#each stages as s (s.key)}
    <li class={s.state}>
      <span class="mark" aria-hidden="true">
        {#if s.state === 'done'}✓{:else if s.state === 'active'}●{:else if s.state === 'failed'}✕{:else}○{/if}
      </span>
      <span class="label">
        {$t('pipeline.' + s.key)}
        {#if s.message}<em class="msg">{s.message}</em>{/if}
      </span>
      <span class="time">{elapsed(s)}</span>
    </li>
  {/each}
</ul>

<style>
  .pipeline {
    list-style: none;
    margin: 0;
    padding: var(--s3);
    background: var(--surface-2);
    border-radius: var(--r-md);
    display: flex;
    flex-direction: column;
    gap: var(--s2);
    font-size: 0.875rem;
  }
  li {
    display: grid;
    grid-template-columns: 20px 1fr auto;
    gap: var(--s2);
    align-items: baseline;
    color: var(--ink-muted);
  }
  li.done,
  li.active {
    color: var(--ink);
  }
  li.active .mark {
    color: var(--accent);
  }
  li.done .mark {
    color: var(--good);
  }
  li.failed {
    color: var(--critical);
  }
  .mark {
    text-align: center;
    font-family: var(--font-latin);
  }
  .time {
    font-family: var(--font-latin);
    font-variant-numeric: tabular-nums;
    font-size: 0.8125rem;
    color: var(--ink-muted);
  }
  .msg {
    display: block;
    font-style: normal;
    font-size: 0.8125rem;
    color: var(--critical);
  }
</style>
