<template>
  <a class="other" href="https://fsight.fr">
    <span class="line"><span class="name">F<span>Sight</span></span><span aria-hidden="true">→</span></span>
    <span class="pitch">My other project: ask five companies' annual reports.</span>
    <span class="chips" aria-hidden="true"><i>AAPL</i><i>MSFT</i><i>GOOGL</i><i>AMZN</i><i>META</i></span>
  </a>
</template>

<style scoped>
/* A small glimpse of FSight, in its own colours and face. */
.other { display: flex; flex-direction: column; gap: 5px; width: 260px; max-width: 100%; margin-top: 48px; padding: 9px 12px 10px; background: #0f2a22; color: #e6efea; text-decoration: none; border-radius: 4px; font-family: 'IBM Plex Sans', var(--sans); }
.line { display: flex; justify-content: space-between; align-items: baseline; }
.name { font-size: 16px; font-weight: 600; line-height: 1.2; }
.name span { color: #6fd3a5; }
.pitch { font-size: 12px; line-height: 1.4; color: #9fbdb0; }
.chips { display: flex; gap: 3px; }
.chips i { flex: 1; text-align: center; font: 500 9px/1.6 ui-monospace, monospace; font-style: normal; border: 1px solid #2f5646; border-radius: 2px; color: #9fbdb0; }
.other:hover .name { text-decoration: underline; text-underline-offset: 3px; }
</style>
