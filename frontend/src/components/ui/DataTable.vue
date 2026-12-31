<script setup>
import StatePanel from './StatePanel.vue'

defineOptions({ name: 'TableauDonnees' })

defineProps({
  columns: { type: Array, required: true },
  rows: { type: Array, default: () => [] },
  rowKey: { type: String, default: 'id' },
  caption: { type: String, required: true },
  loading: { type: Boolean, default: false },
  emptyTitle: { type: String, default: 'Aucun résultat' },
  emptyMessage: { type: String, default: 'Aucune donnée à afficher.' },
})
</script>

<template>
  <div class="data-table-container">
    <StatePanel v-if="loading" state="loading" message="Chargement des données…" />
    <StatePanel v-else-if="!rows.length" state="empty" :title="emptyTitle" :message="emptyMessage">
      <template v-if="$slots.emptyActions" #actions><slot name="emptyActions" /></template>
    </StatePanel>
    <!-- Le tableau reste sémantique; ses cellules se présentent en fiches sur petit écran. -->
    <div v-else class="data-table-scroll" role="region" :aria-label="caption" tabindex="0">
      <table class="data-table">
        <caption>{{ caption }}</caption>
        <thead>
          <tr>
            <th v-for="column in columns" :key="column.key" scope="col" :class="column.align ? `align-${column.align}` : ''">
              {{ column.label }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, rowIndex) in rows" :key="row[rowKey] ?? rowIndex">
            <td v-for="column in columns" :key="column.key" :data-label="column.label" :class="column.align ? `align-${column.align}` : ''">
              <slot :name="`cell-${column.key}`" :row="row" :value="row[column.key]" :index="rowIndex">
                {{ row[column.key] ?? '—' }}
              </slot>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.data-table-container { min-width: 0; }
.data-table-scroll { max-width: 100%; overflow-x: auto; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); }
.data-table-scroll:focus-visible { outline-offset: 3px; }
.data-table { width: 100%; border-collapse: separate; border-spacing: 0; color: var(--gf-color-ink); font-size: var(--gf-text-sm); text-align: left; }
.data-table caption { padding: 0.75rem 1rem; color: var(--gf-color-muted); font-size: var(--gf-text-xs); text-align: left; }
.data-table th { padding: 0.75rem 1rem; border-top: 1px solid var(--gf-color-border); border-bottom: 1px solid var(--gf-color-border); background: #f7f9f7; color: #526057; font-size: var(--gf-text-xs); font-weight: 700; white-space: nowrap; }
.data-table td { padding: 0.8rem 1rem; border-bottom: 1px solid #edf1ee; vertical-align: middle; }
.data-table tbody tr:last-child td { border-bottom: 0; }
.data-table tbody tr:hover { background: #f9fbf9; }
.align-center { text-align: center !important; }
.align-right { text-align: right !important; }
@media (max-width: 47.999rem) {
  .data-table-scroll { overflow: visible; border: 0; background: transparent; }
  .data-table { display: block; }
  .data-table caption { display: block; padding-inline: 0; }
  .data-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
  .data-table tbody { display: grid; gap: var(--gf-space-3); }
  .data-table tbody tr { display: grid; gap: 0; padding: 0.35rem 0.9rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
  .data-table td { display: flex; min-width: 0; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-3); padding: 0.58rem 0; border-bottom: 1px solid #edf1ee; text-align: right !important; overflow-wrap: anywhere; }
  .data-table td::before { flex: 0 0 42%; color: var(--gf-color-muted); content: attr(data-label); font-size: var(--gf-text-xs); font-weight: 650; text-align: left; }
  .data-table td:last-child { border-bottom: 0; }
}
</style>
