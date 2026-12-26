<template>
  <section>
    <h2>How the models compare</h2>
    <div class="row">
      <span class="muted small">Rank by</span>
      <button v-for="m in METRICS" :key="m" :class="['btn', metric === m && 'active']" @click="metric = m">{{ m }}</button>
      <button class="btn" :disabled="loading" @click="loadRuns()">{{ loading ? 'Loading…' : 'Refresh' }}</button>
    </div>

    <p v-if="error" class="error">{{ error }}</p>

    <template v-if="sortedRuns.length">
      <p class="muted small how">Pick a model in the ranking or in the grid: its scores and ROC curve show in the detail panel.</p>
      <div class="overview">
      <div class="panel">
        <h3>Ranking</h3>
        <table>
          <thead><tr><th>model</th><th>{{ metric }}</th><th><span class="sr-only">details</span></th></tr></thead>
          <tbody>
            <tr v-for="(run, i) in sortedRuns" :key="run.name" :class="['clickable', selectedRun?.name === run.name && 'selected']" tabindex="0" :aria-selected="selectedRun?.name === run.name" @click="pick(run.name)" @keydown.enter="pick(run.name)">
              <td>{{ i + 1 }}. {{ run.name }}</td>
              <td>{{ run[metric]?.toFixed(4) ?? '—' }}</td>
              <td class="go">{{ selectedRun?.name === run.name ? 'shown ▶' : 'view' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div ref="detailEl" class="panel">
        <template v-if="selectedRun">
          <h3>{{ selectedRun.name }} in detail</h3>
          <dl class="scores">
            <div v-for="m in ALL_METRICS" :key="m.key"><dt>{{ m.label }}</dt><dd>{{ selectedRun[m.key]?.toFixed(m.digits) ?? '—' }}</dd></div>
          </dl>
          <div v-if="rocByName.has(selectedRun.name)" class="roc">
            <Line :key="theme" :data="selectedRocData" :options="rocChartOptions" />
          </div>
        </template>
      </div>
      </div>

      <h3>Embedding × classifier ({{ metric }})</h3>
      <div class="table-wrap">
        <table class="heatmap">
          <thead><tr><th></th><th v-for="clf in classifiers" :key="clf">{{ clf }}</th></tr></thead>
          <tbody>
            <tr v-for="emb in embeddings" :key="emb">
              <td>{{ emb }}</td>
              <td v-for="clf in classifiers" :key="clf" :style="cellStyle(emb, clf)" :class="selectedRun?.name === `${emb}_${clf}` && 'picked'">
                <button v-if="runMap.has(`${emb}_${clf}`)" class="cell" :aria-label="`Show ${emb}_${clf}`" @click="pick(`${emb}_${clf}`)">{{ getValue(emb, clf) }}</button>
                <template v-else>—</template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <h3>All models</h3>
      <div class="table-wrap">
        <div class="chart"><Bar :key="theme" :data="chartData" :options="chartOptions" /></div>
      </div>
    </template>

    <p v-else-if="!loading" class="muted">No runs found.</p>
  </section>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { theme } from '../theme.js'
import { Bar, Line } from 'vue-chartjs'
import {
  Chart as ChartJS, CategoryScale, LinearScale,
  BarElement, LineElement, PointElement,
  Title, Tooltip, Legend,
} from 'chart.js'
import { useRuns } from '../composables/useRuns.js'
import { getRoc } from '../api.js'

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, Title, Tooltip, Legend)
ChartJS.defaults.font.family = "'Libre Franklin', 'Helvetica Neue', Arial, sans-serif"

// Charts are drawn on a canvas, which cannot read CSS variables by itself.
const cssColor = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim()
function paintCharts() {
  ChartJS.defaults.color = cssColor('--soft')
  ChartJS.defaults.borderColor = cssColor('--chart-grid')
}
paintCharts()
// Runs before the charts are drawn again with their new key.
watch(theme, paintCharts)

const METRICS = ['accuracy', 'f1', 'roc_auc', 'precision', 'recall', 'mcc']
const ALL_METRICS = [
  { key: 'accuracy',  label: 'accuracy',  digits: 4 },
  { key: 'f1',        label: 'f1',        digits: 4 },
  { key: 'roc_auc',   label: 'roc_auc',   digits: 4 },
  { key: 'precision', label: 'precision', digits: 4 },
  { key: 'recall',    label: 'recall',    digits: 4 },
  { key: 'mcc',       label: 'mcc',       digits: 4 },
  { key: 'log_loss',  label: 'log_loss',  digits: 4, scale: 0.1 },
]

const metric = ref('accuracy')
const selectedName = ref(null)
const detailEl = ref(null)
// On a narrow screen the detail sits under the ranking: bring it into view.
function pick(name) {
  selectedName.value = name
  if (window.matchMedia('(max-width: 860px)').matches) detailEl.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

const { runs, loading, error, loadRuns } = useRuns()

const runMap = computed(() => new Map(runs.value.map(r => [r.name, r])))
const embeddings = computed(() => [...new Set(runs.value.map(r => r.name.split('_')[0]))].sort())
const classifiers = computed(() => [...new Set(runs.value.map(r => r.name.split('_').slice(1).join('_')))].sort())
const sortedRuns = computed(() => [...runs.value].sort((a, b) => (b[metric.value] ?? 0) - (a[metric.value] ?? 0)))
// The best model is shown until the visitor picks one, so the curve is never hidden.
const selectedRun = computed(() => runMap.value.get(selectedName.value) ?? sortedRuns.value[0])
const minVal = computed(() => Math.min(...runs.value.map(r => r[metric.value] ?? 1)))
const maxVal = computed(() => Math.max(...runs.value.map(r => r[metric.value] ?? 0)))

function getValue(emb, clf) {
  const run = runMap.value.get(`${emb}_${clf}`)
  return run?.[metric.value] != null ? run[metric.value].toFixed(4) : '—'
}

// One hue, light to dark, so it stays readable for colour-blind visitors.
function cellStyle(emb, clf) {
  const run = runMap.value.get(`${emb}_${clf}`)
  if (!run || run[metric.value] == null) return {}
  const t = (run[metric.value] - minVal.value) / (maxVal.value - minVal.value || 1)
  const light = theme.value === 'light' ? 96 - t * 36 : 14 + t * 22
  return { background: `hsl(135 40% ${light}%)`, color: 'var(--ink)' }
}

// Bar chart: compare all models on accuracy, f1, roc_auc
const CHART_METRICS = ['accuracy', 'f1', 'roc_auc', 'mcc']
const CHART_COLORS  = ['#0072b2', '#e69f00', '#009e73', '#cc79a7']

const chartData = computed(() => ({
  labels: sortedRuns.value.map(r => r.name),
  datasets: CHART_METRICS.map((m, i) => ({
    label: m,
    data: sortedRuns.value.map(r => r[m] ?? 0),
    backgroundColor: CHART_COLORS[i],
    borderColor: CHART_COLORS[i],
    borderWidth: 0,
  })),
}))

// ROC curves — loaded once at mount, displayed per selected model
const rocByName = ref(new Map())

onMounted(async () => {
  try {
    const curves = await getRoc()
    rocByName.value = new Map(curves.map(c => [c.name, c]))
  } catch {
    // roc_curves.json not yet generated — silently ignore
  }
})

const selectedRocData = computed(() => {
  if (!selectedRun.value) return { datasets: [] }
  const curve = rocByName.value.get(selectedRun.value.name)
  if (!curve) return { datasets: [] }
  return {
    datasets: [
      {
        label: 'random',
        data: [{ x: 0, y: 0 }, { x: 1, y: 1 }],
        borderColor: cssColor('--chart-line'),
        borderWidth: 1,
        borderDash: [4, 4],
        pointRadius: 0,
        tension: 0,
      },
      {
        label: `${curve.name}  AUC=${curve.auc}`,
        data: curve.fpr.map((x, j) => ({ x, y: curve.tpr[j] })),
        borderColor: theme.value === 'light' ? '#111111' : '#ece9e2',
        borderWidth: 2,
        pointRadius: 0,
        tension: 0,
      },
    ],
  }
})

const rocChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  parsing: false,
  plugins: {
    legend: { labels: { boxWidth: 12 } },
    tooltip: {
      callbacks: {
        label: ctx => `${ctx.dataset.label}  FPR=${ctx.parsed.x.toFixed(3)} TPR=${ctx.parsed.y.toFixed(3)}`,
      },
    },
  },
  scales: {
    x: {
      type: 'linear',
      min: 0, max: 1,
      title: { display: true, text: 'False Positive Rate',  },
    },
    y: {
      type: 'linear',
      min: 0, max: 1,
      title: { display: true, text: 'True Positive Rate',  },
    },
  },
}

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {},
    tooltip: { callbacks: { label: ctx => `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(4)}` } },
  },
  scales: {
    x: {
      ticks: { maxRotation: 45 },
    },
    y: {
      min: 0, max: 1,
    },
  },
}
</script>

<style scoped>
/* Both panels stretch to the same height, so their tops and bottoms line up. */
.overview { display: grid; grid-template-columns: 400px minmax(0, 1fr); gap: 36px; margin-top: 16px; }
.panel { display: flex; flex-direction: column; border-top: 1px solid var(--ink); padding-top: 14px; min-width: 0; }
.panel h3 { margin: 0 0 12px; }
.scores { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; background: var(--rule); border: 1px solid var(--rule); }
.scores > div { background: var(--paper); padding: 6px 10px; }
.scores > div:last-child { grid-column: span 2; }
.scores dt { font-size: 12px; color: var(--soft); }
.scores dd { font: 400 21px var(--serif); font-variant-numeric: tabular-nums; }
@media (max-width: 860px) {
  .overview { grid-template-columns: minmax(0, 1fr); }
  .scores { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.roc { position: relative; flex: 1; min-height: 260px; margin-top: 14px; }
.how { margin-top: 16px; }
.go { width: 76px; color: var(--soft); text-decoration: underline; text-underline-offset: 3px; }
tr.selected .go { color: var(--ink); font-weight: 600; text-decoration: none; }
tr.clickable:hover .go { color: var(--ink); }
.cell { width: 100%; background: none; border: none; color: inherit; font: inherit; text-align: right; cursor: pointer; text-decoration: underline dotted; text-underline-offset: 4px; }
.picked { outline: 3px solid var(--ink); outline-offset: -3px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.heatmap td { border: 2px solid var(--paper); }
.chart { height: 280px; min-width: 620px; }
</style>
