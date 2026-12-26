<template>
  <div class="page">
    <header class="masthead">
      <span class="brand">mlens</span>
      <nav class="row">
        <button v-for="v in VIEWS" :key="v.key" :class="['tab', view === v.key && 'active']" @click="view = v.key">{{ v.label }}</button>
      </nav>
      <button class="mode" @click="toggleTheme">{{ theme === 'dark' ? 'Light mode' : 'Dark mode' }}</button>
    </header>

    <p class="lede">Write a movie review: ten models, trained on 50,000 IMDB reviews, each say whether it is positive or negative.</p>

    <p v-if="healthError" class="error">The model list could not be loaded: {{ healthError }}</p>

    <KeepAlive>
      <component :is="current" v-bind="view === 'prediction' ? { models } : {}" />
    </KeepAlive>

    <footer class="foot">
      <details class="about">
        <summary>About this project</summary>
        <p>mlens benchmarks embedding × classifier combinations on 50,000 IMDB reviews, tracks experiments with MLflow and serves predictions and LIME explanations through a FastAPI backend.</p>
        <p>Embeddings: TF-IDF, Bag of Words. GloVe is not deployed and BERT is coming soon.</p>
        <p>Classifiers: Logistic Regression, SVM, LightGBM, XGBoost, Naive Bayes. Random Forest is disabled (RAM) and MLP is coming soon.</p>
      </details>
      <a class="other" href="https://fsight.fr">My other project: FSight, questions on annual reports →</a>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getHealth } from './api.js'
import { theme, toggleTheme } from './theme.js'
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
.tab { background: none; border: none; border-bottom: 2px solid transparent; cursor: pointer; padding: 0 2px; margin-right: 14px; color: var(--soft); font-weight: 600; font-size: 15px; }
.tab.active { color: var(--ink); border-bottom-color: var(--ink); }
.mode { margin-left: auto; align-self: center; }
.foot { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 0 32px; margin-top: 56px; border-top: 1px solid var(--rule); padding-top: 14px; }
.foot .about { flex: 1 1 320px; margin: 0; border: 0; padding: 0; }
.other { font-size: 14px; line-height: 1.55; color: var(--soft); text-underline-offset: 3px; }
.other:hover { color: var(--ink); }
</style>
