<script>
  import { t } from '$lib/i18n';
  import { screen } from '$lib/api';
  import PipelineStatus from '$lib/components/PipelineStatus.svelte';
  import ResultPanel from '$lib/components/ResultPanel.svelte';
  import PrintSlip from '$lib/components/PrintSlip.svelte';

  const SYMPTOMS = ['cough', 'fever', 'weightloss', 'nightsweats', 'haemoptysis'];
  const RECORD = ['priortb', 'priortb_done', 'diabetes', 'hiv', 'contact', 'antibiotics', 'smoker'];
  const STAGE_KEYS = ['received', 'readerA', 'readerB', 'record', 'synthesis'];

  let patient = $state({ ref: '', age: '', sex: '', union: '' });
  let symptoms = $state(Object.fromEntries(SYMPTOMS.map((k) => [k, false])));
  let record = $state(Object.fromEntries(RECORD.map((k) => [k, false])));

  let file = $state(null);
  let preview = $state(null);
  let fileError = $state('');

  let running = $state(false);
  let stages = $state([]);
  let result = $state(null);
  let error = $state('');

  function pickFile(e) {
    const f = e.target.files?.[0];
    fileError = '';
    if (!f) return;
    if (!f.type.startsWith('image/')) {
      fileError = $t('xray.badtype');
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      fileError = $t('xray.toolarge').replace('{size}', (f.size / 1048576).toFixed(1));
      return;
    }
    file = f;
    preview = URL.createObjectURL(f);
  }

  function resetStages() {
    stages = STAGE_KEYS.map((key) => ({ key, state: 'pending', ms: 0 }));
  }

  function onStage(evt) {
    stages = stages.map((s) => {
      if (s.key !== evt.stage) return s;
      if (evt.state === 'active') return { ...s, state: 'active', startedAt: Date.now() };
      return { ...s, state: evt.state, ms: evt.ms ?? 0, message: evt.message };
    });
  }

  async function run() {
    if (!file || running) return;
    running = true;
    error = '';
    result = null;
    resetStages();
    try {
      result = await screen({ image: file, symptoms, record, patient }, onStage);
    } catch (e) {
      error = e.message || $t('error.failed');
      stages = stages.map((s) => (s.state === 'active' ? { ...s, state: 'failed' } : s));
    } finally {
      running = false;
    }
  }
</script>

<div class="layout">
  <form class="input" onsubmit={(e) => { e.preventDefault(); run(); }}>
    <section class="card">
      <h3>{$t('patient.section')}</h3>
      <div class="grid">
        <label>{$t('patient.ref')}<input bind:value={patient.ref} /></label>
        <label>{$t('patient.age')}<input type="number" min="0" max="120" bind:value={patient.age} /></label>
        <label>
          {$t('patient.sex')}
          <select bind:value={patient.sex}>
            <option value="">—</option>
            <option value="M">{$t('patient.male')}</option>
            <option value="F">{$t('patient.female')}</option>
            <option value="O">{$t('patient.other')}</option>
          </select>
        </label>
        <label>{$t('patient.union')}<input bind:value={patient.union} /></label>
      </div>
    </section>

    <section class="card">
      <h3>{$t('xray.section')}</h3>
      <label class="drop">
        <input type="file" accept="image/*" onchange={pickFile} />
        {#if preview}
          <img src={preview} alt="" />
          <span class="change">{$t('xray.change')}</span>
        {:else}
          <span class="hint">{$t('xray.drop')}</span>
        {/if}
      </label>
      {#if fileError}<p class="err">{fileError}</p>{/if}
    </section>

    <section class="card">
      <h3>{$t('symptoms.section')}</h3>
      {#each SYMPTOMS as k}
        <label class="check">
          <input type="checkbox" bind:checked={symptoms[k]} />
          {$t('symptoms.' + k)}
        </label>
      {/each}
    </section>

    <section class="card">
      <h3>{$t('record.section')}</h3>
      {#each RECORD as k}
        <label class="check" class:sub={k === 'priortb_done'}>
          <input type="checkbox" bind:checked={record[k]} />
          {$t('record.' + k)}
        </label>
      {/each}
    </section>

    <div class="actions">
      <button class="primary" type="submit" disabled={!file || running}>
        {running ? $t('action.running') : $t('action.run')}
      </button>
    </div>
  </form>

  <div class="output">
    {#if stages.length}
      <PipelineStatus {stages} />
    {/if}
    {#if error}
      <p class="err block">{error}</p>
    {/if}
    <div class="card panel">
      <ResultPanel {result} />
      {#if result}
        <div class="result-actions">
          <button type="button" onclick={() => window.print()}>{$t('action.print')}</button>
          {#if result.patient_id}
            <span class="saved">{$t('action.saved').replace('{id}', result.patient_id)}</span>
          {/if}
        </div>
      {/if}
    </div>
  </div>
</div>

<PrintSlip {result} {patient} />

<style>
  .layout {
    display: grid;
    gap: var(--s5);
  }
  @media (min-width: 768px) {
    .layout {
      grid-template-columns: 40% 1fr;
      align-items: start;
    }
    .output {
      position: sticky;
      top: 96px;
    }
  }

  .input {
    display: flex;
    flex-direction: column;
    gap: var(--s4);
  }
  .output {
    display: flex;
    flex-direction: column;
    gap: var(--s4);
  }
  .panel {
    min-height: 200px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: var(--s3);
  }
  label {
    display: flex;
    flex-direction: column;
    gap: var(--s1);
    font-size: 0.875rem;
    color: var(--ink-2);
  }
  input[type='text'],
  input[type='number'],
  input:not([type]),
  select {
    background: var(--page);
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    padding: var(--s2);
    min-height: 44px;
    color: var(--ink);
    width: 100%;
  }

  .check {
    flex-direction: row;
    align-items: center;
    gap: var(--s3);
    min-height: 44px;
    color: var(--ink);
    cursor: pointer;
  }
  .check.sub {
    padding-left: var(--s5);
    color: var(--ink-2);
  }
  .check input {
    width: 20px;
    height: 20px;
    flex: none;
    accent-color: var(--accent);
  }

  .drop {
    border: 1px dashed var(--axis);
    border-radius: var(--r-md);
    padding: var(--s5);
    align-items: center;
    justify-content: center;
    text-align: center;
    cursor: pointer;
    min-height: 120px;
  }
  .drop input {
    display: none;
  }
  .drop img {
    max-width: 100%;
    max-height: 60vh;
    border-radius: var(--r-sm);
  }
  .hint,
  .change {
    color: var(--ink-muted);
    font-size: 0.875rem;
  }
  .change {
    margin-top: var(--s2);
  }

  .actions {
    position: sticky;
    bottom: 0;
    padding: var(--s3) 0;
    background: linear-gradient(to top, var(--page) 70%, transparent);
  }
  .primary {
    width: 100%;
    min-height: 48px;
    background: var(--accent);
    color: var(--accent-ink);
    border: none;
    border-radius: var(--r-md);
    font-weight: 600;
    cursor: pointer;
  }
  .primary:disabled {
    background: var(--ink-muted);
    cursor: not-allowed;
  }

  .result-actions {
    display: flex;
    align-items: center;
    gap: var(--s3);
    margin-top: var(--s5);
    padding-top: var(--s4);
    border-top: 1px solid var(--border);
    flex-wrap: wrap;
  }
  .result-actions button {
    min-height: 44px;
    padding: 0 var(--s4);
    background: none;
    border: 1px solid var(--accent);
    color: var(--accent);
    border-radius: var(--r-md);
    cursor: pointer;
    font-weight: 600;
  }
  .result-actions button:hover {
    background: var(--surface-2);
  }
  .saved {
    font-size: 0.8125rem;
    color: var(--good);
  }

  .err {
    color: var(--critical);
    font-size: 0.875rem;
    margin: var(--s2) 0 0;
  }

  /* On print, only the slip shows — everything else is chrome. */
  @media print {
    .layout {
      display: none;
    }
  }
  .err.block {
    padding: var(--s3);
    border: 1px solid var(--critical);
    border-radius: var(--r-md);
    margin: 0;
  }
</style>
