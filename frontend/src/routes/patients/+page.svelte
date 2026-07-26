<script>
  import { onMount } from 'svelte';
  import { t } from '$lib/i18n';
  import { listPatients } from '$lib/api';
  import BandBadge from '$lib/components/BandBadge.svelte';

  let rows = $state([]);
  let loaded = $state(false);
  let q = $state('');

  onMount(async () => {
    try {
      rows = await listPatients();
    } catch {
      rows = [];
    }
    loaded = true;
  });

  let filtered = $derived(
    rows.filter((r) => !q || String(r.clinic_ref ?? '').toLowerCase().includes(q.toLowerCase()))
  );
</script>

<h1>{$t('nav.patients')}</h1>

<input class="search" placeholder={$t('patient.ref')} bind:value={q} />

{#if loaded && !rows.length}
  <p class="muted empty">No screenings recorded yet.</p>
{:else}
  <div class="scroll-x card">
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>{$t('patient.ref')}</th>
          <th>{$t('patient.age')}</th>
          <th>{$t('patient.union')}</th>
          <th>Last</th>
        </tr>
      </thead>
      <tbody>
        {#each filtered as r}
          <tr>
            <td>{r.id}</td>
            <td>{r.clinic_ref ?? '—'}</td>
            <td class="num">{r.age ?? '—'}</td>
            <td>{r.union_name ?? '—'}</td>
            <td>{#if r.last_band}<BandBadge band={r.last_band} size="sm" />{:else}—{/if}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}

<style>
  h1 {
    margin-bottom: var(--s4);
  }
  .search {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    padding: var(--s2);
    min-height: 44px;
    width: 100%;
    max-width: 320px;
    margin-bottom: var(--s4);
    color: var(--ink);
  }
  .empty {
    padding: var(--s7) 0;
    text-align: center;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.875rem;
  }
  th,
  td {
    text-align: left;
    padding: var(--s3) var(--s2);
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  th {
    color: var(--ink-muted);
    font-weight: 600;
  }
  .num {
    font-variant-numeric: tabular-nums;
  }
</style>
