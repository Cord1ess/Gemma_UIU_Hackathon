<script>
  import { t } from '$lib/i18n';

  let { findings = {} } = $props();

  const TB_RELEVANT = new Set([
    'Consolidation',
    'Infiltration',
    'Nodule',
    'Lung Opacity',
    'Fibrosis',
    'Effusion',
    'Pleural_Thickening',
    'Lung Lesion'
  ]);

  let showAll = $state(false);
  let asTable = $state(false);

  let rows = $derived(
    Object.entries(findings)
      .map(([name, value]) => ({ name, value, relevant: TB_RELEVANT.has(name) }))
      .sort((a, b) => b.value - a.value)
  );
  let shown = $derived(showAll ? rows : rows.slice(0, 6));

  const pretty = (n) => n.replace(/_/g, ' ');
</script>

<div class="head">
  <h3>{$t('result.findings')}</h3>
  <div class="toggles">
    <button type="button" onclick={() => (asTable = !asTable)}>
      {asTable ? $t('chart.chart') : $t('chart.table')}
    </button>
    {#if rows.length > 6}
      <button type="button" onclick={() => (showAll = !showAll)}>
        {showAll ? $t('chart.showtop') : $t('chart.showall')}
      </button>
    {/if}
  </div>
</div>

{#if asTable}
  <div class="scroll-x">
    <table>
      <thead>
        <tr><th>{$t('chart.finding')}</th><th>{$t('chart.value')}</th></tr>
      </thead>
      <tbody>
        {#each shown as r}
          <tr>
            <td>{pretty(r.name)}</td>
            <td class="num">{r.value.toFixed(2)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{:else}
  <ul class="bars">
    {#each shown as r, i}
      <li title="{pretty(r.name)} — {r.value.toFixed(2)}">
        <span class="name" class:dim={!r.relevant}>{pretty(r.name)}</span>
        <span class="track">
          <span
            class="fill"
            class:relevant={r.relevant}
            style="width: {Math.max(r.value * 100, 1)}%"
          ></span>
        </span>
        <!-- direct-label the top 3 only; the rest live in the tooltip and table -->
        <span class="val">{i < 3 ? r.value.toFixed(2) : ''}</span>
      </li>
    {/each}
  </ul>
  <p class="legend">
    <span class="swatch relevant"></span>{$t('chart.relevant')}
  </p>
{/if}

<style>
  .head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--s3);
    margin-bottom: var(--s3);
  }
  .toggles {
    display: flex;
    gap: var(--s2);
  }
  .toggles button {
    background: none;
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    padding: var(--s1) var(--s2);
    font-size: 0.8125rem;
    color: var(--ink-2);
    cursor: pointer;
    min-height: 32px;
  }
  .toggles button:hover {
    background: var(--surface-2);
  }

  .bars {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--s2);
  }
  li {
    display: grid;
    grid-template-columns: minmax(90px, 30%) 1fr 2.5rem;
    gap: var(--s3);
    align-items: center;
    font-size: 0.8125rem;
  }
  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-family: var(--font-latin);
  }
  .name.dim {
    color: var(--ink-muted);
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
    background: var(--ink-muted);
    border-radius: 0 var(--r-sm) var(--r-sm) 0;
  }
  .fill.relevant {
    background: var(--accent);
  }
  .val {
    font-family: var(--font-latin);
    font-variant-numeric: tabular-nums;
    text-align: right;
    color: var(--ink-2);
  }

  .legend {
    display: flex;
    align-items: center;
    gap: var(--s2);
    margin: var(--s3) 0 0;
    font-size: 0.75rem;
    color: var(--ink-muted);
  }
  .swatch {
    width: 10px;
    height: 10px;
    border-radius: 2px;
    background: var(--accent);
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8125rem;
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
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    font-family: var(--font-latin);
  }
</style>
