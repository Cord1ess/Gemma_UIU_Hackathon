<script>
  import { t, lang } from '$lib/i18n';

  let { result = null, patient = {} } = $props();

  // Greyscale-safe: band identity is carried by the glyph and the words,
  // never by colour. This prints on a mono laser printer in a clinic.
  const GLYPH = {
    REFER_NOW: '▲', // filled triangle
    REVIEW: '●', // filled circle
    LOW_CONCERN: '○', // outline circle
    INSUFFICIENT: '—' // dash
  };

  const today = new Date().toISOString().slice(0, 10);
  let reasoning = $derived(
    !result ? '' : $lang === 'bn' ? result.reasoning_bn || result.reasoning_en : result.reasoning_en
  );
</script>

{#if result}
  <div class="slip">
    <header>
      <div>
        <strong>নির্ণয় · Nirnoy</strong>
        <span>যক্ষ্মা স্ক্রিনিং · TB screening</span>
      </div>
      <div class="meta">
        <span>{today}</span>
        {#if result.patient_id}<span>ID {result.patient_id}</span>{/if}
        {#if patient.ref}<span>Ref {patient.ref}</span>{/if}
      </div>
    </header>

    <div class="band">
      <span class="glyph">{GLYPH[result.band] ?? '—'}</span>
      <div>
        <strong>{$t('band.' + result.band)}</strong>
        <span class="en">{result.band.replace('_', ' ')}</span>
      </div>
    </div>

    {#if result.next_test}
      <section>
        <h4>{$t('result.next')}</h4>
        <p class="test">{result.next_test}</p>
      </section>
    {/if}

    {#if result.key_findings?.length}
      <section>
        <h4>{$t('result.findings')}</h4>
        <p>{result.key_findings.join(' · ')}</p>
      </section>
    {/if}

    {#if reasoning}
      <section>
        <h4>{$t('result.why')}</h4>
        <p>{reasoning}</p>
      </section>
    {/if}

    {#if result.record_modifiers?.length}
      <section>
        <h4>{$t('result.modifiers')}</h4>
        <p>{result.record_modifiers.join(' · ')}</p>
      </section>
    {/if}

    <footer>
      <p>{$t('app.disclaimer')}</p>
      <p class="en">
        Screening support — not a diagnosis. Confirmation requires bacteriological testing.
      </p>
      <div class="sign"><span>চিকিৎসকের স্বাক্ষর / Clinician signature</span></div>
    </footer>
  </div>
{/if}

<style>
  .slip {
    display: none;
  }

  @media print {
    .slip {
      display: block;
      color: #000;
      background: #fff;
      font-size: 11pt;
      line-height: 1.5;
    }
    header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      border-bottom: 1.5pt solid #000;
      padding-bottom: 6pt;
      margin-bottom: 10pt;
    }
    header strong {
      display: block;
      font-size: 14pt;
    }
    header span {
      font-size: 9pt;
    }
    .meta {
      text-align: right;
      font-size: 9pt;
    }
    .meta span {
      display: block;
    }

    .band {
      display: flex;
      align-items: center;
      gap: 10pt;
      border: 1.5pt solid #000;
      padding: 8pt 10pt;
      margin-bottom: 10pt;
    }
    .glyph {
      font-size: 20pt;
      line-height: 1;
    }
    .band strong {
      display: block;
      font-size: 14pt;
    }
    .en {
      font-size: 8.5pt;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }

    section {
      margin-bottom: 8pt;
      break-inside: avoid;
    }
    h4 {
      margin: 0 0 2pt;
      font-size: 8.5pt;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }
    p {
      margin: 0;
    }
    .test {
      font-size: 12pt;
      font-weight: 700;
    }

    footer {
      margin-top: 14pt;
      padding-top: 6pt;
      border-top: 0.75pt solid #000;
      font-size: 8.5pt;
    }
    footer p {
      margin: 0 0 2pt;
    }
    .sign {
      margin-top: 22pt;
      border-top: 0.75pt solid #000;
      width: 55%;
      padding-top: 3pt;
      font-size: 8pt;
    }

    @page {
      size: A5;
      margin: 12mm;
    }
  }
</style>
