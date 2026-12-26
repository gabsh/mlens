<template>
  <a class="other" href="https://fsight.fr">
    <span class="from">My other project</span>
    <span class="name">F<span>Sight</span></span>
    <span class="pitch">Ask the annual reports of Apple, Microsoft, Alphabet, Amazon and Meta. Every answer shows the passage of the filing it comes from.</span>
    <span class="chips" aria-hidden="true"><i>AAPL</i><i>MSFT</i><i>GOOGL</i><i>AMZN</i><i>META</i></span>
    <span class="go">Ask a question →</span>
  </a>
</template>

<style scoped>
/* Wears FSight's own colours and faces, as a glimpse of the other site. */
.other { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px 28px; align-items: center; margin-top: 56px; padding: 22px 26px; background: #0f2a22; color: #e6efea; text-decoration: none; border-radius: 6px; font-family: 'IBM Plex Sans', var(--sans); }
.from { grid-column: 1 / -1; font-size: 13px; color: #9fbdb0; }
.name { grid-row: span 2; font-size: 30px; font-weight: 600; }
.name span { color: #6fd3a5; }
.pitch { font-size: 15px; max-width: 52ch; }
.chips { grid-column: 2; display: flex; flex-wrap: wrap; gap: 6px; }
.chips i { font: 500 11px ui-monospace, monospace; font-style: normal; border: 1px solid #2f5646; border-radius: 3px; padding: 1px 6px; color: #9fbdb0; }
.go { grid-column: 3; grid-row: 2 / span 2; background: #6fd3a5; color: #0b1f18; font-weight: 600; font-size: 14px; padding: 9px 16px; border-radius: 4px; white-space: nowrap; }
.other:hover .go { background: #8ee0b9; }
@media (max-width: 720px) {
  .other { display: flex; flex-direction: column; align-items: flex-start; }
}
</style>
