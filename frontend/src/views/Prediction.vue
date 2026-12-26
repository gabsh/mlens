<template>
  <section>
    <div class="stage">
      <div>
        <label class="label" for="review">Your review</label>
        <div class="card">
          <p v-if="showing" class="review">
            <template v-for="(part, i) in segments" :key="i"><mark v-if="part.tone" :class="part.tone" :style="strength(part.share)" :title="part.weight.toFixed(3)">{{ part.text }}</mark><template v-else>{{ part.text }}</template></template>
          </p>
          <textarea v-else id="review" v-model="text" rows="4" maxlength="10000" placeholder="Type a movie review…" :disabled="busy" @keydown.enter.exact.prevent="roll" />

          <p v-if="showing" class="legend">
            <span v-if="explaining">Reading the words…</span>
            <span v-else-if="explanation"><mark class="pos">Green</mark> pushed {{ fullName(selected) }} towards positive, <mark class="neg">red</mark> towards negative.</span>
          </p>

          <div class="card-foot">
            <span v-if="showing"><button class="link" :disabled="busy" @click="editing = true">Edit the review</button></span>
            <span v-else class="row">
              Try
              <button class="link" :disabled="busy" @click="text = EXAMPLES.pos">a glowing one</button>
              <button class="link" :disabled="busy" @click="text = EXAMPLES.neg">a harsh one</button>
              <button class="link" :disabled="busy" @click="text = EXAMPLES.mixed">a mixed one</button>
            </span>
            <button class="btn primary" :disabled="!canRoll" @click="roll">{{ rollLabel }}</button>
          </div>
        </div>
      </div>

      <div>
        <span class="label">Verdict</span>
        <div class="ticket" aria-live="polite">
          <template v-if="verdict">
            <p :class="['big', verdict.label]">{{ verdict.title }}</p>
            <p class="score">The jury: {{ verdict.score }}</p>
            <p class="muted">{{ verdict.detail }}</p>
          </template>
          <template v-else>
            <p class="big waiting">{{ rolling ? `${jury.length}/${models.length}` : '?' }}</p>
            <p class="score">{{ rolling ? 'The jury is watching' : 'No screening yet' }}</p>
            <p class="muted">{{ rolling ? 'One model after the other.' : 'Write a review and roll it.' }}</p>
          </template>
        </div>
      </div>
    </div>

    <p v-if="voteError" class="error">{{ voteError }}</p>

    <span class="label jury-label">The jury<span v-if="jury.length" class="hint">click a juror to see what swayed it</span></span>
    <div class="jury">
      <button
        v-for="m in models" :key="m"
        :class="['juror', vote(m)?.label, showing && selected === m && 'on']"
        :disabled="!vote(m) || busy" :aria-pressed="showing && selected === m" @click="pick(m)"
      >
        <span class="says">{{ vote(m)?.label ?? '—' }}</span>
        <span class="name">{{ classifierName(m) }}</span>
        <span class="emb">{{ embeddingName(m) }}</span>
        <span class="conf">{{ vote(m) ? percent(vote(m).confidence) : '' }}</span>
      </button>
    </div>

    <p v-if="explainError" class="error">Explanation unavailable: {{ explainError }}</p>

    <template v-if="showing && explanation">
      <h3>Words that weighed the most for {{ fullName(selected) }}</h3>
      <ul class="words">
        <li v-for="[word, weight] in sortedExplanation" :key="word">
          <mark :class="weight >= 0 ? 'pos' : 'neg'">{{ word }}</mark> {{ weight >= 0 ? '+' : '' }}{{ weight.toFixed(3) }}
        </li>
      </ul>
    </template>
  </section>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { predict, explain } from '../api.js'
import { highlight, significantWords } from '../highlight.js'

const EXAMPLES = {
  pos: 'An absolute masterpiece. The performances are breathtaking and the story kept me riveted from start to finish. One of the best films I have seen in years.',
  neg: 'A complete waste of time. Predictable plot, wooden acting, and a painfully slow pace that dragged on for what felt like hours. I wanted to leave after twenty minutes.',
  mixed: 'The performances are breathtaking, even if the second act feels slow and the ending a little predictable.',
}
const CLASSIFIERS = { lr: 'Logistic regression', svm: 'SVM', nb: 'Naive Bayes', lgbm: 'LightGBM', xgb: 'XGBoost' }
const EMBEDDINGS = { tfidf: 'TF-IDF', bow: 'Bag of words' }
const FIRST_JUROR = 'tfidf_lr'

const props = defineProps({ models: { type: Array, default: () => [] } })

const text = ref('')
const editing = ref(true)
const jury = ref([])
const selected = ref('')
const explanations = ref({})
const rolling = ref(false)
const explaining = ref(false)
const voteError = ref(null)
const explainError = ref(null)

const embeddingName = m => EMBEDDINGS[m.split('_')[0]] ?? m.split('_')[0]
const classifierName = m => CLASSIFIERS[m.split('_').slice(1).join('_')] ?? m.split('_').slice(1).join('_')
const fullName = m => `${classifierName(m)} (${embeddingName(m)})`
const percent = v => `${(v * 100).toFixed(1)}%`
// Stronger words get a more opaque marker.
const strength = share => ({ background: `color-mix(in srgb, var(--mark) ${Math.round(30 + 70 * share)}%, transparent)` })

const vote = m => jury.value.find(r => r.model_name === m)
const remaining = computed(() => props.models.filter(m => !vote(m)))
const busy = computed(() => rolling.value || explaining.value)
const showing = computed(() => !editing.value)
const canRoll = computed(() => !busy.value && text.value.trim().length > 0 && remaining.value.length > 0)
const rollLabel = computed(() => {
  if (rolling.value) return 'Rolling…'
  if (jury.value.length && remaining.value.length) return 'Finish the vote'
  return 'Roll it'
})

const explanation = computed(() => explanations.value[selected.value])
const sortedExplanation = computed(() =>
  significantWords(explanation.value ?? []).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
)
const segments = computed(() => highlight(text.value, explanation.value ?? []))

const verdict = computed(() => {
  if (rolling.value || !jury.value.length) return null
  const positive = jury.value.filter(r => r.label === 'positive')
  const negative = jury.value.filter(r => r.label === 'negative')
  const score = `${Math.max(positive.length, negative.length)} to ${Math.min(positive.length, negative.length)}`
  if (positive.length === negative.length) return { label: 'split', title: 'Split', score, detail: 'No majority either way.' }
  const [winners, losers] = positive.length > negative.length ? [positive, negative] : [negative, positive]
  const average = winners.reduce((sum, r) => sum + r.confidence, 0) / winners.length
  let dissent = 'unanimous'
  if (losers.length === 1) dissent = `dissent: ${fullName(losers[0].model_name)}`
  else if (losers.length) dissent = `${losers.length} dissenting`
  const label = winners[0].label
  return { label, title: label, score, detail: `average confidence ${percent(average)} · ${dissent}` }
})

// A vote only makes sense for one text.
watch(text, () => {
  jury.value = []
  explanations.value = {}
  voteError.value = explainError.value = null
})

// One request at a time, so the jurors come in one after the other.
async function roll() {
  if (!canRoll.value) return
  rolling.value = true
  voteError.value = null
  try {
    for (const model of remaining.value) jury.value.push(await predict(text.value, model))
  } catch (e) {
    voteError.value = e.message
  } finally {
    rolling.value = false
  }
  if (jury.value.length) {
    editing.value = false
    await pick(vote(FIRST_JUROR) ? FIRST_JUROR : jury.value[0].model_name)
  }
}

async function pick(model) {
  if (explaining.value) return
  selected.value = model
  editing.value = false
  explainError.value = null
  if (explanations.value[model]) return
  explaining.value = true
  try {
    const result = await explain(text.value, model)
    explanations.value[model] = result.explanation
  } catch (e) {
    explainError.value = e.message
  } finally {
    explaining.value = false
  }
}
</script>

<style scoped>
.stage { display: grid; grid-template-columns: minmax(0, 1fr) 390px; gap: 40px; }
.stage > div { display: flex; flex-direction: column; }
.card { flex: 1; display: flex; flex-direction: column; background: var(--card); color: var(--card-ink); padding: 26px 30px 20px; box-shadow: 9px 9px 0 #2e221d; }
.review, textarea { flex: 1; font: 400 22px/1.7 var(--serif); }
.review { white-space: pre-wrap; overflow-wrap: break-word; min-height: 150px; }
textarea { width: 100%; min-height: 150px; background: transparent; border: none; resize: vertical; color: var(--card-ink); }
textarea::placeholder { color: #8a7a6e; }
.review mark { padding: 0 2px; }
.review mark.pos { --mark: var(--pos); }
.review mark.neg { --mark: var(--neg); }
.legend { font-size: 13px; color: #6b5a4f; margin-top: 10px; }
.card-foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; border-top: 1.5px dashed #9b8b7c; margin-top: 16px; padding-top: 16px; color: #6b5a4f; }
.card-foot .link { color: #6b5a4f; }
.card-foot .link:hover:not(:disabled) { color: var(--card-ink); }

.ticket { flex: 1; position: relative; display: flex; flex-direction: column; justify-content: center; gap: 8px; text-align: center; border: 2px solid var(--ink); padding: 24px 28px; }
.ticket::before, .ticket::after { content: ''; position: absolute; top: calc(50% - 13px); width: 26px; height: 26px; border-radius: 50%; background: var(--paper); border: 2px solid var(--ink); }
.ticket::before { left: -15px; }
.ticket::after { right: -15px; }
.big { font: 600 66px/1.15 var(--marquee); letter-spacing: .06em; text-transform: uppercase; }
.big.positive { color: var(--pos-text); }
.big.negative { color: var(--neg-text); }
.big.waiting { color: var(--rule); }
.score { font: 500 18px var(--marquee); letter-spacing: .22em; text-transform: uppercase; }

.jury-label { margin-top: 38px; }
.hint { font: 400 13px var(--type); letter-spacing: 0; text-transform: none; margin-left: 14px; }
.jury { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.juror { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; min-height: 142px; text-align: left; background: var(--panel); border: none; border-top: 4px solid var(--rule); padding: 10px 8px; cursor: pointer; }
.juror:disabled { cursor: default; }
.juror.positive { border-top-color: var(--pos-text); }
.juror.negative { border-top-color: var(--neg-text); }
.juror.on { outline: 2px solid var(--ink); }
.says { font: 600 17px var(--marquee); letter-spacing: .03em; text-transform: uppercase; color: var(--soft); margin-bottom: 4px; }
.positive .says { color: var(--pos-text); }
.negative .says { color: var(--neg-text); }
.name { font-size: 13px; line-height: 1.25; }
.emb { font-size: 12px; color: var(--soft); }
.conf { margin-top: auto; font: 500 15px var(--marquee); color: var(--soft); }

.words { list-style: none; display: flex; flex-wrap: wrap; gap: 10px 24px; font-size: 14px; }

@media (min-width: 1100px) {
  .jury { grid-template-columns: repeat(10, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .stage { grid-template-columns: minmax(0, 1fr); gap: 28px; }
}
@media (max-width: 640px) {
  .card { padding: 18px 18px 16px; }
  .review, textarea { font-size: 19px; }
  .big { font-size: 52px; }
  .jury { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .juror { min-height: 120px; }
}
</style>
