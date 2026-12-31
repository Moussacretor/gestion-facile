<script setup>
import Icon from './Icon.vue'

defineOptions({ name: 'PanneauEtat' })

defineProps({
  state: { type: String, default: 'empty', validator: value => ['loading', 'error', 'empty', 'success'].includes(value) },
  title: { type: String, default: '' },
  message: { type: String, default: '' },
  retryLabel: { type: String, default: 'Réessayer' },
  busy: { type: Boolean, default: false },
})

const emit = defineEmits(['retry'])
const iconeEtat = { loading: 'refresh', error: 'warning', empty: 'info', success: 'check' }
</script>

<template>
  <section
    class="state-panel"
    :class="`state-panel--${state}`"
    :role="state === 'error' ? 'alert' : 'status'"
    :aria-live="state === 'error' ? 'assertive' : 'polite'"
    :aria-busy="busy || state === 'loading' || undefined"
  >
    <span class="state-icon" :class="{ spinning: state === 'loading' }" aria-hidden="true">
      <Icon :name="iconeEtat[state]" size="lg" />
    </span>
    <h2 v-if="title">{{ title }}</h2>
    <p v-if="message">{{ message }}</p>
    <p v-if="state === 'loading' && !message">Chargement en cours…</p>
    <button v-if="state === 'error' && $slots.actions === undefined" class="retry-button" type="button" @click="emit('retry')">
      {{ retryLabel }}
    </button>
    <div v-if="$slots.actions" class="state-actions"><slot name="actions" /></div>
    <slot />
  </section>
</template>

<style scoped>
.state-panel { display: flex; min-width: 0; min-height: 8rem; flex-direction: column; align-items: center; justify-content: center; gap: var(--gf-space-2); padding: var(--gf-space-6); border: 1px dashed var(--gf-color-border); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); color: var(--gf-color-muted); text-align: center; }
.state-icon { display: grid; width: 2.75rem; height: 2.75rem; place-items: center; border-radius: 50%; background: var(--gf-color-brand-100); color: var(--gf-color-brand-700); }
.state-panel h2 { margin: var(--gf-space-1) 0 0; color: var(--gf-color-ink); font-size: var(--gf-text-lg); }
.state-panel p { max-width: 55ch; margin: 0; font-size: var(--gf-text-sm); }
.state-panel--error .state-icon { background: #fcebea; color: var(--gf-color-danger); }
.state-panel--success .state-icon { background: var(--gf-color-brand-100); color: var(--gf-color-success); }
.retry-button { min-height: 2.5rem; margin-top: var(--gf-space-2); padding: 0.55rem 0.9rem; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-sm); background: white; color: var(--gf-color-brand-800); font-weight: 650; cursor: pointer; }
.retry-button:hover { background: var(--gf-color-brand-100); }
.state-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--gf-space-2); margin-top: var(--gf-space-2); }
.spinning { animation: tourner 1.4s linear infinite; }
@keyframes tourner { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spinning { animation-duration: 3s; } }
@media (max-width: 47.999rem) { .state-panel { min-height: 7rem; padding: var(--gf-space-5) var(--gf-space-4); } }
</style>
