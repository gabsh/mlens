<template>
  <section>
    <p v-if="showing" class="review">
      <template v-for="(part, i) in segments" :key="i"><mark v-if="part.tone" :class="part.tone" :style="strength(part.share)" :title="part.weight.toFixed(3)">{{ part.text }}</mark><template v-else>{{ part.text }}</template></template>
    </p>
    <textarea v-else id="review" v-model="text" rows="3" maxlength="10000" aria-label="Your review" placeholder="Write a movie review…" :disabled="busy" @keydown.enter.exact.prevent="roll" />

    <div class="actions">
      <span v-if="showing" class="row small muted">
        <button class="link" :disabled="busy" @click="editing = true">Edit the review</button>
        <span v-if="explaining">Reading the words…</span>
        <span v-else-if="explanation">Words marked for {{ fullName(selected) }}: <mark>positive</mark>, <mark class="neg">negative</mark>.</span>
      </span>
      <span v-else class="row small muted">
        Try
        <button class="link" :disabled="busy" @click="text = EXAMPLES.pos">a glowing one</button>
        <button class="link" :disabled="busy" @click="text = EXAMPLES.neg">a harsh one</button>
        <button class="link" :disabled="busy" @click="text = EXAMPLES.mixed">a mixed one</button>
      </span>
      <button class="btn primary" :disabled="!canRoll" @click="roll">{{ rollLabel }}</button>
    </div>

    <p v-if="voteError" class="error">{{ voteError }}</p>

    <template v-if="rolling || jury.length">
      <div class="verdict" aria-live="polite">
        <p v-if="verdict" class="sentence">{{ verdict.lead }} <strong v-if="verdict.label" :class="verdict.label">{{ verdict.label }}</strong>{{ verdict.tail }}</p>
        <p v-else class="sentence">Asking the models… {{ jury.length }} of {{ models.length }}</p>
        <p v-if="verdict" class="muted small">{{ verdict.detail }} Select a model to see which words counted for it.</p>
      </div>

      <table class="votes">
        <thead><tr><th></th><th v-for="c in columns" :key="c">{{ label(c) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in rows" :key="r">
            <th scope="row">{{ label(r) }}</th>
            <td v-for="c in columns" :key="c">
              <button
                v-if="modelAt(r, c)" :class="['cell', vote(modelAt(r, c))?.label, showing && selected === modelAt(r, c) && 'on']"
                :disabled="!vote(modelAt(r, c)) || busy" :aria-label="fullName(modelAt(r, c))" :aria-pressed="showing && selected === modelAt(r, c)" @click="pick(modelAt(r, c))"
              >
                <span class="says">{{ vote(modelAt(r, c))?.label ?? '—' }}</span>
                <span class="conf">{{ vote(modelAt(r, c)) ? percent(vote(modelAt(r, c)).confidence) : '' }}</span>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </template>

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
import { ref, computed, watch, onUnmounted } from 'vue'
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
const strength = share => ({ '--strength': `${Math.round(30 + 70 * share)}%` })

const vote = m => jury.value.find(r => r.model_name === m)
const remaining = computed(() => props.models.filter(m => !vote(m)))
const busy = computed(() => rolling.value || explaining.value)
const showing = computed(() => !editing.value)
const canRoll = computed(() => !busy.value && text.value.trim().length > 0 && remaining.value.length > 0)
const rollLabel = computed(() => {
  if (rolling.value) return 'Asking…'
  if (jury.value.length && remaining.value.length) return 'Ask the remaining models'
  return 'Ask the models'
})

const explanation = computed(() => explanations.value[selected.value])
const sortedExplanation = computed(() =>
  significantWords(explanation.value ?? []).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
)
const segments = computed(() => highlight(text.value, explanation.value ?? []))

const NUMBERS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
const inWords = n => NUMBERS[n] ?? String(n)
const sentenceCase = text => text.charAt(0).toUpperCase() + text.slice(1)

const verdict = computed(() => {
  if (rolling.value || !jury.value.length) return null
  const positive = jury.value.filter(r => r.label === 'positive')
  const negative = jury.value.filter(r => r.label === 'negative')
  const total = jury.value.length
  if (positive.length === negative.length) {
    return { lead: `The models are split, ${inWords(positive.length)} against ${inWords(negative.length)}.`, tail: '', detail: '' }
  }
  const [winners, losers] = positive.length > negative.length ? [positive, negative] : [negative, positive]
  const lead = losers.length
    ? `${sentenceCase(inWords(winners.length))} of ${inWords(total)} models find this review`
    : `All ${inWords(total)} models find this review`
  let detail = ''
  if (losers.length === 1) detail = `The exception is ${fullName(losers[0].model_name)}.`
  else if (losers.length) detail = `The exceptions are ${losers.map(r => fullName(r.model_name)).join(', ')}.`
  return { lead, label: winners[0].label, tail: '.', detail }
})

// The grid has embeddings as rows, and is turned on its side on a narrow screen.
const media = window.matchMedia('(max-width: 640px)')
const narrow = ref(media.matches)
const onMedia = e => { narrow.value = e.matches }
media.addEventListener('change', onMedia)
onUnmounted(() => media.removeEventListener('change', onMedia))

const embeddings = computed(() => [...new Set(props.models.map(m => m.split('_')[0]))])
const classifiers = computed(() => [...new Set(props.models.map(m => m.split('_').slice(1).join('_')))])
const rows = computed(() => (narrow.value ? classifiers.value : embeddings.value))
const columns = computed(() => (narrow.value ? embeddings.value : classifiers.value))
const label = key => EMBEDDINGS[key] ?? CLASSIFIERS[key] ?? key
function modelAt(row, column) {
  const id = narrow.value ? `${column}_${row}` : `${row}_${column}`
  return props.models.includes(id) ? id : null
}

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
.review, textarea { font: 400 28px/1.6 var(--serif); width: 100%; max-width: 900px; }
.review { white-space: pre-wrap; overflow-wrap: break-word; }
textarea { display: block; border: none; border-bottom: 1px solid var(--rule); background: transparent; resize: vertical; padding-bottom: 8px; }
textarea:focus { border-bottom-color: var(--ink); }
.actions { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px 24px; margin-top: 18px; }
.verdict { border-top: 1px solid var(--ink); margin-top: 32px; padding: 20px 0 18px; }
.sentence { font: 400 38px/1.3 var(--serif); margin-bottom: 6px; }
.sentence strong.positive { color: var(--pos-text); }
.sentence strong.negative { color: var(--neg-text); }
.votes { table-layout: fixed; }
.votes th, .votes td { text-align: left; white-space: normal; padding: 0; }
.votes thead th { padding: 6px 8px; vertical-align: bottom; }
.votes tbody th { border-bottom: 1px solid var(--rule); font-size: 13px; }
.cell { display: flex; flex-direction: column; width: 100%; text-align: left; background: none; border: none; padding: 10px 8px; cursor: pointer; }
.cell:disabled { cursor: default; }
.cell:hover:not(:disabled), .cell.on { background: var(--tint); }
.cell.on { box-shadow: inset 0 -3px 0 var(--ink); }
.says { font: 400 19px var(--serif); text-transform: capitalize; color: var(--soft); }
.cell.positive .says { color: var(--pos-text); }
.cell.negative .says { color: var(--neg-text); }
.conf { font-size: 13px; color: var(--soft); }
.words { list-style: none; display: flex; flex-wrap: wrap; gap: 8px 24px; font-size: 14px; }
.words mark { font: 400 17px var(--serif); }
@media (max-width: 640px) {
  .review, textarea { font-size: 21px; }
  .sentence { font-size: 27px; }
  .actions .btn { width: 100%; }
}
</style>
