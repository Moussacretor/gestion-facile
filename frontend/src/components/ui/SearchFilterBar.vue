<script setup>
import Icon from './Icon.vue'
import BaseButton from './BaseButton.vue'

defineOptions({ name: 'BarreRechercheFiltres' })

defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: 'Rechercher…' },
  label: { type: String, default: 'Rechercher dans les résultats' },
  clearLabel: { type: String, default: 'Réinitialiser les filtres' },
  showClear: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'clear', 'submit'])
</script>

<template>
  <form class="search-filter-bar" role="search" @submit.prevent="emit('submit')">
    <label class="search-control">
      <span class="sr-only">{{ label }}</span>
      <Icon name="search" size="sm" />
      <input
        :value="modelValue"
        type="search"
        :placeholder="placeholder"
        :aria-label="label"
        :disabled="loading"
        @input="emit('update:modelValue', $event.target.value)"
      >
    </label>
    <div v-if="$slots.filters" class="filter-controls"><slot name="filters" :disabled="loading" /></div>
    <div v-if="$slots.actions || showClear" class="filter-actions">
      <slot name="actions" :disabled="loading" />
      <BaseButton v-if="showClear" variant="ghost" size="sm" :disabled="loading" @click="emit('clear')">
        {{ clearLabel }}
      </BaseButton>
    </div>
  </form>
</template>

<style scoped>
.search-filter-bar { display: flex; min-width: 0; flex-wrap: wrap; align-items: center; gap: var(--gf-space-3); }
.search-control { display: flex; min-width: min(100%, 15rem); min-height: 2.75rem; flex: 1 1 15rem; align-items: center; gap: var(--gf-space-2); padding: 0 0.75rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: var(--gf-color-surface); color: var(--gf-color-muted); }
.search-control:focus-within { border-color: var(--gf-color-focus); outline: 3px solid rgb(48 134 90 / 15%); outline-offset: 1px; }
.search-control input { width: 100%; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--gf-color-ink); font-size: var(--gf-text-sm); }
.search-control input:focus-visible { outline: 0; }
.filter-controls, .filter-actions { display: flex; min-width: 0; flex-wrap: wrap; align-items: center; gap: var(--gf-space-2); }
.filter-controls { flex: 1 1 auto; }
.filter-controls :deep(select), .filter-controls :deep(input) { min-height: 2.75rem; max-width: 100%; padding: 0.55rem 0.7rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: var(--gf-color-surface); color: var(--gf-color-ink); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
@media (max-width: 47.999rem) { .search-filter-bar, .filter-controls { align-items: stretch; flex-direction: column; } .search-control { flex-basis: auto; } .filter-controls, .filter-actions, .filter-actions :deep(button) { width: 100%; } }
</style>
