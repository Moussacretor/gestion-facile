<script setup>
import Icon from './Icon.vue'

defineOptions({ name: 'CarteStatistique' })

defineProps({
  title: { type: String, required: true },
  value: { type: [String, Number], default: '' },
  description: { type: String, default: '' },
  icon: { type: String, default: '' },
  tone: { type: String, default: 'neutral', validator: value => ['neutral', 'positive', 'warning', 'danger'].includes(value) },
  loading: { type: Boolean, default: false },
})
</script>

<template>
  <article class="stat-card" :class="`stat-card--${tone}`" :aria-busy="loading || undefined">
    <div class="stat-card-heading">
      <h2>{{ title }}</h2>
      <span v-if="icon" class="stat-card-icon"><Icon :name="icon" size="md" /></span>
    </div>
    <p v-if="loading" class="stat-card-value placeholder" role="status">Chargement…</p>
    <p v-else class="stat-card-value"><slot>{{ value }}</slot></p>
    <p v-if="description" class="stat-card-description">{{ description }}</p>
  </article>
</template>

<style scoped>
.stat-card { min-width: 0; padding: var(--gf-space-5); border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: var(--gf-shadow-sm); }
.stat-card-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-3); }
.stat-card-heading h2 { margin: 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); font-weight: 620; }
.stat-card-icon { display: grid; width: 2.25rem; height: 2.25rem; flex: 0 0 auto; place-items: center; border-radius: var(--gf-radius-sm); background: var(--gf-color-brand-100); color: var(--gf-color-brand-700); }
.stat-card-value { margin: var(--gf-space-3) 0 0; color: var(--gf-color-ink); font-size: clamp(1.45rem, 2.5vw, 2rem); font-weight: 740; letter-spacing: -0.035em; line-height: 1.15; overflow-wrap: anywhere; }
.stat-card-description { margin: var(--gf-space-2) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-xs); }
.stat-card--positive .stat-card-value { color: var(--gf-color-success); }
.stat-card--warning .stat-card-value { color: var(--gf-color-warning); }
.stat-card--danger .stat-card-value { color: var(--gf-color-danger); }
.placeholder { color: #8a9890; font-size: var(--gf-text-sm); font-weight: 500; letter-spacing: 0; }
@media (max-width: 47.999rem) { .stat-card { padding: var(--gf-space-4); } }
</style>
