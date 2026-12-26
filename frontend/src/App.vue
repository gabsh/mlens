<template>
  <div class="strip" aria-hidden="true" />
  <div class="page">
    <header class="masthead">
      <span class="brand">M<b>LENS</b></span>
      <nav class="row">
        <button v-for="v in VIEWS" :key="v.key" :class="['tab', view === v.key && 'active']" @click="view = v.key">{{ v.label }}</button>
      </nav>
      <a class="aside-link" href="https://fsight.fr">See also FSight, questions on 10-K filings</a>
    </header>

    <p class="lede">Ten models watch your movie review, then they vote. Each was trained on the Stanford IMDB dataset, and each can show the words that swayed it.</p>

    <p v-if="healthError" class="error">The model list could not be loaded: {{ healthError }}</p>

    <KeepAlive>
      <component :is="current" v-bind="view === 'prediction' ? { models } : {}" />
    </KeepAlive>

    <details class="about">
      <summary>About this project</summary>
      <p>mlens benchmarks embedding × classifier combinations on 50,000 IMDB reviews, tracks experiments with MLflow and serves predictions and LIME explanations through a FastAPI backend.</p>
      <p>Embeddings: TF-IDF, Bag of Words. GloVe is not deployed and BERT is coming soon.</p>
      <p>Classifiers: Logistic Regression, SVM, LightGBM, XGBoost, Naive Bayes. Random Forest is disabled (RAM) and MLP is coming soon.</p>
    </details>
  </div>
  <div class="strip" aria-hidden="true" />
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getHealth } from './api.js'
import PredictionView from './views/Prediction.vue'
import ResultsView from './views/Results.vue'
import RunView from './views/Run.vue'

const VIEWS = [
  { key: 'prediction', label: 'Prediction', component: PredictionView },
  { key: 'results', label: 'Results', component: ResultsView },
  { key: 'run', label: 'Runs', component: RunView },
]

const view = ref('prediction')
const current = computed(() => VIEWS.find(v => v.key === view.value).component)
const models = ref([])
const healthError = ref(null)

onMounted(async () => {
  try {
    models.value = (await getHealth()).models_loaded
  } catch (e) {
    healthError.value = e.message
  }
})
</script>

<style scoped>
.tab { background: none; border: none; border-bottom: 2px solid transparent; cursor: pointer; padding: 0 2px; margin-right: 14px; color: var(--soft); font: 500 16px var(--marquee); letter-spacing: .16em; text-transform: uppercase; }
.tab.active { color: var(--ink); border-bottom-color: var(--accent); }
</style>
