<script setup>
defineOptions({ name: 'EntetePage' })

defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  eyebrow: { type: String, default: '' },
})
</script>

<template>
  <header class="page-header">
    <div class="page-header-copy">
      <p v-if="eyebrow" class="page-header-eyebrow">{{ eyebrow }}</p>
      <h1>{{ title }}</h1>
      <p v-if="description" class="page-header-description">{{ description }}</p>
    </div>
    <div v-if="$slots.actions" class="page-header-actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<style scoped>
.page-header { display: flex; min-width: 0; align-items: flex-end; justify-content: space-between; gap: var(--gf-space-5); margin-bottom: var(--gf-space-6); }
.page-header-copy { min-width: 0; }
.page-header h1 { margin: 0; color: var(--gf-color-ink); font-size: clamp(1.5rem, 2.3vw, 2rem); font-weight: 740; letter-spacing: -0.035em; line-height: 1.15; overflow-wrap: anywhere; }
.page-header-eyebrow { margin: 0 0 var(--gf-space-2); color: var(--gf-color-brand-700); font-size: var(--gf-text-xs); font-weight: 750; letter-spacing: 0.11em; text-transform: uppercase; }
.page-header-description { max-width: 65ch; margin: var(--gf-space-2) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.page-header-actions { display: flex; flex: 0 0 auto; flex-wrap: wrap; align-items: center; gap: var(--gf-space-2); }
@media (max-width: 47.999rem) { .page-header { align-items: stretch; flex-direction: column; gap: var(--gf-space-4); } .page-header-actions { width: 100%; } }
</style>
