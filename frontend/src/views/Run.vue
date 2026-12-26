<template>
  <section>
    <h2>Cost of each run</h2>
    <div class="row">
      <span class="muted small">Sort by</span>
      <button v-for="m in SORT_OPTS" :key="m.key" :class="['btn', sortBy === m.key && 'active']" @click="sortBy = m.key">{{ m.label }}</button>
      <button class="btn" :disabled="loading" @click="loadRuns()">{{ loading ? 'Loading…' : 'Refresh' }}</button>
    </div>

    <p v-if="error" class="error">{{ error }}</p>

    <p v-if="sortedRuns.length" class="muted small how">Pick a run to see how well that model performs.</p>

    <template v-if="selected">
      <h3 class="first">Performance of {{ selected.name }}</h3>
      <p>
        <span v-for="m in PERF_METRICS" :key="m" class="perf">{{ m }} <strong>{{ selected[m]?.toFixed(4) ?? '—' }}</strong></span>
      </p>
    </template>

    <div v-if="sortedRuns.length" class="table-wrap">
      <table>
        <thead>
          <tr><th>run</th><th>train (s)</th><th>inference (ms)</th><th>CPU</th><th>RAM</th></tr>
        </thead>
        <tbody>
          <tr v-for="run in sortedRuns" :key="run.name" :class="['clickable', selected?.name === run.name && 'selected']" tabindex="0" @click="selectedName = run.name" @keydown.enter="selectedName = run.name">
            <td>{{ run.name }}</td>
            <td>{{ run.train_duration_sec ?? '—' }}</td>
            <td>{{ run.inference_ms ?? '—' }}</td>
            <td>{{ run.cpu_percent != null ? run.cpu_percent + '%' : '—' }}</td>
            <td>{{ run.ram_used_gb != null ? run.ram_used_gb + ' GB' : '—' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else-if="!loading" class="muted">No runs found.</p>
  </section>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRuns } from '../composables/useRuns.js'

const SORT_OPTS = [
  { key: 'train_duration_sec', label: 'train time' },
  { key: 'inference_ms', label: 'inference' },
  { key: 'cpu_percent', label: 'CPU' },
  { key: 'ram_used_gb', label: 'RAM' },
]
const PERF_METRICS = ['accuracy', 'f1', 'roc_auc', 'mcc']

const sortBy = ref('train_duration_sec')
const selectedName = ref(null)
const { runs, loading, error, loadRuns } = useRuns()

const sortedRuns = computed(() =>
  [...runs.value].sort((a, b) => (a[sortBy.value] ?? Infinity) - (b[sortBy.value] ?? Infinity))
)
const selected = computed(() => runs.value.find(r => r.name === selectedName.value) ?? sortedRuns.value[0])
</script>

<style scoped>
.table-wrap { margin-top: 18px; }
.how { margin-top: 16px; }
h3.first { margin-top: 16px; }
.perf { margin-right: 28px; display: inline-block; }
</style>
