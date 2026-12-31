<script setup>
defineOptions({ name: 'PastilleBase' })

defineProps({
  variant: { type: String, default: 'neutral', validator: value => ['neutral', 'success', 'warning', 'danger', 'info'].includes(value) },
  dot: { type: Boolean, default: false },
  label: { type: String, default: '' },
})
</script>

<template>
  <span class="base-badge" :class="[`base-badge--${variant}`, { 'has-dot': dot }]" :aria-label="label || undefined">
    <span v-if="dot" class="badge-dot" aria-hidden="true"></span>
    <slot>{{ label }}</slot>
  </span>
</template>

<style scoped>
.base-badge { display: inline-flex; max-width: 100%; min-height: 1.5rem; align-items: center; gap: 0.35rem; padding: 0.2rem 0.55rem; border: 1px solid transparent; border-radius: 999px; font-size: var(--gf-text-xs); font-weight: 680; line-height: 1.2; overflow-wrap: anywhere; }
.base-badge--neutral { border-color: #e0e6e1; background: #f3f6f4; color: #46554b; }
.base-badge--success { background: #e8f4eb; color: #17663b; }
.base-badge--warning { background: #fff4df; color: #87520b; }
.base-badge--danger { background: #fcebea; color: #a1261d; }
.base-badge--info { background: #eaf1f7; color: #315f81; }
.badge-dot { width: 0.42rem; height: 0.42rem; flex: 0 0 auto; border-radius: 50%; background: currentColor; }
</style>
