<script>
  import { onMount } from 'svelte';
  import { t } from '$lib/i18n';

  const BANDS = [
    { key: 'REFER_NOW', color: 'var(--band-refer)', shape: 'triangle' },
    { key: 'REVIEW', color: 'var(--band-review)', shape: 'dot' },
    { key: 'LOW_CONCERN', color: 'var(--band-low)', shape: 'ring' },
    { key: 'INSUFFICIENT', color: 'var(--band-insuf)', shape: 'dash' }
  ];

  let stats = $state(null);
  let loaded = $state(false);
  let asTable = $state(false);

  onMount(async () => {
    try {
      stats = await (await fetch('/api/stats')).json();
    } catch {
      stats = null;
    }
    loaded = true;
  });

  let bandRows = $derived(
    !stats ? [] : BANDS.map((b) => ({ ...b, n: stats.by_band?.[b.key] ?? 0 }))
  );
  let bandMax = $derived(Math.max(1, ...bandRows.map((r) => r.n)));
  let unionMax = $derived(Math.max(1, ...(stats?.by_union ?? []).map((r) => r.n)));
</script>

<h1>{$t('nav.dashboard')}</h1>
<p class="muted lead">
  Anonymous aggregate only — no patient identifiers. Answers the question a clinic cannot
  currently answer: <strong>where is TB clustering?</strong>
</p>

{#if loaded && (!stats || !stats.total)}
  <p class="muted empty">No screenings recorded yet. This fills in as the clinic uses the tool.</p>
{:else if stats}
  <div class="tiles">
    <div class="card tile">
      <span class="k">Total screenings</span>
      <strong class="v">{stats.total}</strong>
    </div>
    <div class="card tile">
      <span class="k">Referred</span>
      <strong class="v" style="color: var(--band-refer)">{stats.by_band?.REFER_NOW ?? 0}</strong>
    </div>
    <div class="card tile">
      <span class="k">Needs review</span>
      <strong class="v">{stats.by_band?.REVIEW ?? 0}</strong>
    </div>
  </div>

  <div class="card">
    <div class="head">
      <h3>Screenings by band</h3>
      <button type="button" onclick={() => (asTable = !asTable)}>
        {asTable ? $t('chart.chart') : $t('chart.table')}
      </button>
    </div>

    {#if asTable}
      <table>
        <thead><tr><th>Band</th><th>Count</th></tr></thead>
        <tbody>
          {#each bandRows as r}
            <tr><td>{$t('band.' + r.key)}</td><td class="num">{r.n}</td></tr>
          {/each}
        </tbody>
      </table>
    {:else}
      <ul class="bars">
        {#each bandRows as r}
          <li title="{$t('band.' + r.key)} — {r.n}">
            <span class="lbl">
              <svg viewBox="0 0 16 16" style="color: {r.color}" aria-hidden="true">
                {#if r.shape === 'triangle'}<path d="M8 1.5 15 14.5H1z" fill="currentColor" />
                {:else if r.shape === 'dot'}<circle cx="8" cy="8" r="6" fill="currentColor" />
                {:else if r.shape === 'ring'}<circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" stroke-width="2.5" />
                {:else}<rect x="2" y="6.75" width="12" height="2.5" rx="1.25" fill="currentColor" />{/if}
              </svg>
              {$t('band.' + r.key)}
            </span>
            <span class="track">
              <span class="fill" style="width: {(r.n / bandMax) * 100}%; background: {r.color}"></span>
            </span>
            <span class="num">{r.n}</span>
          </li>
        {/each}
      </ul>
    {/if}
  </div>

  {#if stats.by_union?.length}
    <div class="card">
      <h3>Referrals by union</h3>
      <p class="muted sub">Where outreach should go next.</p>
      <ul class="bars">
        {#each stats.by_union as u}
          <li title="{u.u} — {u.n}">
            <span class="lbl">{u.u}</span>
            <span class="track">
              <span class="fill" style="width: {(u.n / unionMax) * 100}%; background: var(--band-refer)"></span>
            </span>
            <span class="num">{u.n}</span>
          </li>
        {/each}
      </ul>
    </div>
  {/if}
{/if}

<style>
  h1 {
    margin-bottom: var(--s2);
  }
  .lead {
    font-size: 0.875rem;
    margin-bottom: var(--s5);
    max-width: 60ch;
  }
  .empty {
    padding: var(--s7) 0;
    text-align: center;
  }
  .tiles {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: var(--s3);
    margin-bottom: var(--s4);
  }
  .tile {
    display: flex;
    flex-direction: column;
    gap: var(--s1);
  }
  .k {
    font-size: 0.8125rem;
    color: var(--ink-muted);
  }
  .v {
    font-size: 2rem;
    line-height: 1.1;
  }
  .card + .card {
    margin-top: var(--s4);
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: var(--s3);
  }
  .head button,
  .card button {
    background: none;
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    padding: var(--s1) var(--s2);
    font-size: 0.8125rem;
    color: var(--ink-2);
    cursor: pointer;
    min-height: 32px;
  }
  .sub {
    font-size: 0.8125rem;
    margin: calc(-1 * var(--s2)) 0 var(--s3);
  }
  .bars {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--s3);
  }
  .bars li {
    display: grid;
    grid-template-columns: minmax(120px, 34%) 1fr 2.5rem;
    gap: var(--s3);
    align-items: center;
    font-size: 0.875rem;
  }
  .lbl {
    display: flex;
    align-items: center;
    gap: var(--s2);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .lbl svg {
    width: 14px;
    height: 14px;
    flex: none;
  }
  .track {
    height: 10px;
    background: var(--surface-2);
    border-radius: var(--r-sm);
    overflow: hidden;
  }
  .fill {
    display: block;
    height: 100%;
    border-radius: 0 var(--r-sm) var(--r-sm) 0;
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    font-family: var(--font-latin);
    color: var(--ink-2);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.875rem;
  }
  th,
  td {
    text-align: left;
    padding: var(--s2);
    border-bottom: 1px solid var(--border);
  }
  th {
    color: var(--ink-muted);
    font-weight: 600;
  }
  td.num {
    text-align: right;
  }
</style>
