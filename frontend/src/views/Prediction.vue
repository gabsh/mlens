<template>
  <section>
    <label class="label" for="review">Your review</label>
    <textarea id="review" v-model="text" rows="4" maxlength="10000" placeholder="Type a movie review…" :disabled="busy" @keydown.enter.exact.prevent="analyze" />

    <div class="row small examples">
      <span class="muted">Try an example:</span>
      <button class="link" :disabled="busy" @click="text = EXAMPLES.pos">a glowing one</button>
      <button class="link" :disabled="busy" @click="text = EXAMPLES.neg">a harsh one</button>
      <button class="link" :disabled="busy" @click="text = EXAMPLES.mixed">a mixed one</button>
    </div>

    <div v-for="(group, name) in modelGroups" :key="name" class="row group">
      <span class="group-name">{{ name }}</span>
      <button v-for="m in group" :key="m" :class="['btn', selected === m && 'active']" :disabled="busy" @click="pick(m)">{{ shortName(m) }}</button>
    </div>

    <div class="row actions">
      <button class="btn primary" :disabled="!canRun || busy" @click="analyze">{{ loading || explaining ? 'Reading…' : 'Analyze' }}</button>
      <button class="btn" :disabled="!hasText || !models.length || busy" @click="compare">{{ compareLabel }}</button>
    </div>

    <p v-if="predictError" class="error">{{ predictError }}</p>

    <article v-if="prediction" class="result">
      <p class="review">
        <template v-for="(part, i) in segments" :key="i"><mark v-if="part.tone" :class="part.tone" :style="strength(part.share)" :title="part.weight.toFixed(3)">{{ part.text }}</mark><template v-else>{{ part.text }}</template></template>
      </p>
      <p class="verdict">
        <strong>{{ capitalize(prediction.label) }}</strong>, {{ percent(prediction.confidence) }} confidence according to {{ prediction.model_name }}.
        <span v-if="explaining" class="muted">Highlighting the words…</span>
        <span v-else-if="explanation" class="muted"><mark class="pos">Green</mark> pushes towards positive, <mark class="neg">red</mark> towards negative.</span>
      </p>
      <p v-if="explainError" class="error">Explanation unavailable: {{ explainError }}</p>

      <template v-if="explanation">
        <h3>Words that weighed the most</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>word</th><th>weight</th></tr></thead>
            <tbody>
              <tr v-for="[word, weight] in sortedExplanation" :key="word">
                <td><mark :class="weight >= 0 ? 'pos' : 'neg'">{{ word }}</mark></td>
                <td>{{ weight >= 0 ? '+' : '' }}{{ weight.toFixed(3) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </article>

    <template v-if="comparison.length">
      <h3>Every model on the same review</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>model</th><th>verdict</th><th>confidence</th></tr></thead>
          <tbody>
            <tr v-for="r in comparison" :key="r.model_name">
              <td>{{ r.model_name }}</td>
              <td><mark :class="r.label === 'positive' ? 'pos' : 'neg'">{{ r.label }}</mark></td>
              <td>{{ percent(r.confidence) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
    <p v-if="compareError" class="error">{{ compareError }}</p>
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

const props = defineProps({ models: { type: Array, default: () => [] } })

const text = ref('')
const selected = ref('')
const submitted = ref('')
const prediction = ref(null)
const explanation = ref(null)
const predictError = ref(null)
const explainError = ref(null)
const loading = ref(false)
const explaining = ref(false)
const comparing = ref(false)
const comparison = ref([])
const compareError = ref(null)

const busy = computed(() => loading.value || explaining.value || comparing.value)
const hasText = computed(() => text.value.trim().length > 0)
const canRun = computed(() => hasText.value && selected.value)

const modelGroups = computed(() => {
  const groups = {}
  for (const m of props.models) (groups[m.split('_')[0]] ??= []).push(m)
  return groups
})

const sortedExplanation = computed(() =>
  significantWords(explanation.value ?? []).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
)
const segments = computed(() => highlight(submitted.value, explanation.value ?? []))

const remaining = computed(() => props.models.filter(m => !comparison.value.some(r => r.model_name === m)))
const compareLabel = computed(() => {
  if (comparing.value) return `Comparing ${comparison.value.length}/${props.models.length}…`
  if (comparison.value.length && remaining.value.length) return `Compare the ${remaining.value.length} remaining`
  return 'Compare all models'
})

const shortName = m => m.split('_').slice(1).join('_') || m
const capitalize = s => s.charAt(0).toUpperCase() + s.slice(1)
const percent = v => `${(v * 100).toFixed(1)}%`
// Stronger words get a more opaque marker.
const strength = share => ({ '--strength': `${Math.round(30 + 70 * share)}%` })

// A comparison only makes sense for one text.
watch(text, () => { comparison.value = []; compareError.value = null })

function pick(model) {
  selected.value = model
  if (hasText.value) analyze()
}

async function analyze() {
  if (!canRun.value || busy.value) return
  submitted.value = text.value
  prediction.value = explanation.value = predictError.value = explainError.value = null
  loading.value = explaining.value = true

  await Promise.all([
    predict(submitted.value, selected.value)
      .then(r => { prediction.value = r })
      .catch(e => { predictError.value = e.message })
      .finally(() => { loading.value = false }),
    explain(submitted.value, selected.value)
      .then(r => { explanation.value = r.explanation })
      .catch(e => { explainError.value = e.message })
      .finally(() => { explaining.value = false }),
  ])
}

// One request at a time: the API allows 20 predictions a minute.
async function compare() {
  if (!hasText.value || busy.value) return
  comparing.value = true
  compareError.value = null
  if (!remaining.value.length) comparison.value = []
  const review = text.value
  try {
    for (const model of remaining.value) {
      const result = await predict(review, model)
      comparison.value.push(result)
    }
  } catch (e) {
    compareError.value = e.message
  } finally {
    comparing.value = false
  }
}
</script>

<style scoped>
.examples { margin: 8px 0 20px; }
.group { margin-bottom: 8px; }
.group-name { width: 60px; font-style: italic; color: var(--soft); }
.actions { margin-top: 18px; }
.result { margin-top: 32px; border-top: 1px solid var(--rule); padding-top: 24px; }
.review { font-size: 24px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: break-word; }
.verdict { margin-top: 16px; }
table { max-width: 560px; }
@media (max-width: 640px) { .review { font-size: 20px; } }
</style>
