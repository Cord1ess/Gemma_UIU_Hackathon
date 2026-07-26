<script>
  import { t, lang } from '$lib/i18n';
  import BandBadge from './BandBadge.svelte';
  import FindingsChart from './FindingsChart.svelte';

  let { result = null } = $props();

  let reasoning = $derived(
    !result ? '' : $lang === 'bn' ? result.reasoning_bn || result.reasoning_en : result.reasoning_en
  );
</script>

{#if !result}
  <div class="empty">
    <p>{$t('result.empty')}</p>
  </div>
{:else}
  <div class="result">
    <BandBadge band={result.band} />

    {#if result.degraded}
      <p class="degraded">
        <strong>{$t('degraded.title')}</strong>
        {$t('degraded.body')}
      </p>
    {/if}

    {#if result.concordance && result.concordance !== 'N/A'}
      <p class="concordance" class:warn={result.concordance === 'DISCORDANT'}>
        <strong>{$t('result.concordance')}:</strong>
        {$t('result.concordance.' + result.concordance)}
      </p>
    {/if}

    <!-- The dual-reader evidence. This is the thing that shows Gemma is
         reasoning, not narrating — keep it visible, not behind a toggle. -->
    <section class="readers">
      <div class="reader">
        <h3>{$t('reader.a')}</h3>
        {#if result.specialist_raw && Object.keys(result.specialist_raw).length}
          <FindingsChart findings={result.specialist_raw} />
        {:else}
          <p class="muted sm">{$t('reader.a.none')}</p>
        {/if}
      </div>

      {#if result.gemma_visual_read}
        <div class="reader">
          <h3>{$t('reader.b')}</h3>
          <p class="quote">{result.gemma_visual_read}</p>
        </div>
      {/if}
    </section>

    {#if reasoning}
      <section class="synthesis">
        <h3>{$t('result.why')}</h3>
        <p>{reasoning}</p>
      </section>
    {/if}

    {#if result.record_modifiers?.length}
      <section>
        <h3>{$t('result.modifiers')}</h3>
        <ul class="plain">
          {#each result.record_modifiers as m}<li>{m}</li>{/each}
        </ul>
      </section>
    {/if}

    {#if result.differential?.length}
      <section>
        <h3>{$t('result.differential')}</h3>
        <ul class="diff">
          {#each result.differential as d}
            <li>
              <span class="lk {d.likelihood}">{$t('likelihood.' + d.likelihood)}</span>
              <span>
                <strong>{d.condition}</strong>
                {#if d.rationale}<em>{d.rationale}</em>{/if}
              </span>
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    {#if result.next_test}
      <section class="next">
        <h3>{$t('result.next')}</h3>
        <p class="test">{result.next_test}</p>
      </section>
    {/if}
  </div>
{/if}

<style>
  .empty {
    color: var(--ink-muted);
    text-align: center;
    padding: var(--s7) var(--s4);
  }
  .result {
    display: flex;
    flex-direction: column;
    gap: var(--s5);
  }
  section {
    display: block;
  }
  h3 {
    margin-bottom: var(--s2);
  }
  .concordance {
    margin: 0;
    font-size: 0.875rem;
    color: var(--ink-2);
  }
  .concordance.warn {
    color: var(--critical);
  }
  .degraded {
    margin: 0;
    padding: var(--s3);
    border: 1px solid var(--warning);
    border-radius: var(--r-md);
    background: color-mix(in oklab, var(--warning) 10%, var(--surface));
    font-size: 0.875rem;
  }
  .degraded strong {
    display: block;
  }
  .readers {
    display: flex;
    flex-direction: column;
    gap: var(--s5);
    padding: var(--s4);
    background: var(--surface-2);
    border-radius: var(--r-md);
  }
  .reader h3 {
    margin-bottom: var(--s2);
  }
  .quote {
    margin: 0;
    font-size: 0.875rem;
    border-left: 3px solid var(--accent);
    padding-left: var(--s3);
    color: var(--ink-2);
  }
  .sm {
    font-size: 0.875rem;
    margin: 0;
  }
  .synthesis {
    border-left: 3px solid var(--accent);
    padding-left: var(--s3);
  }
  .plain {
    margin: 0;
    padding-left: 1.1em;
  }
  .plain li {
    margin-bottom: var(--s1);
  }
  .diff {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--s2);
  }
  .diff li {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: var(--s3);
    align-items: baseline;
  }
  .lk {
    font-size: 0.6875rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 2px var(--s2);
    border-radius: var(--r-sm);
    border: 1px solid var(--border);
    white-space: nowrap;
    font-family: var(--font-latin);
  }
  .lk.LIKELY {
    color: var(--critical);
    border-color: var(--critical);
  }
  .lk.POSSIBLE {
    color: var(--ink-2);
  }
  .lk.UNLIKELY {
    color: var(--ink-muted);
  }
  .diff em {
    display: block;
    font-style: normal;
    font-size: 0.8125rem;
    color: var(--ink-muted);
  }
  .next .test {
    font-size: 1.0625rem;
    font-weight: 600;
    margin: 0;
  }
</style>
