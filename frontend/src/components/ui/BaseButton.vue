<script setup>
import Icon from './Icon.vue'

defineOptions({ name: 'BoutonBase' })

defineProps({
  variant: { type: String, default: 'primary', validator: value => ['primary', 'secondary', 'ghost', 'danger'].includes(value) },
  size: { type: String, default: 'md', validator: value => ['sm', 'md', 'lg'].includes(value) },
  type: { type: String, default: 'button', validator: value => ['button', 'submit', 'reset'].includes(value) },
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  loadingLabel: { type: String, default: 'Chargement…' },
  icon: { type: String, default: '' },
})
</script>

<template>
  <button
    class="base-button"
    :class="[`base-button--${variant}`, `base-button--${size}`, { 'is-loading': loading }]"
    :type="type"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
  >
    <span v-if="loading" class="button-spinner" aria-hidden="true"></span>
    <Icon v-else-if="icon" :name="icon" size="sm" />
    <span><slot>{{ loading ? loadingLabel : '' }}</slot></span>
  </button>
</template>

<style scoped>
.base-button { display: inline-flex; min-width: 0; align-items: center; justify-content: center; gap: var(--gf-space-2); border: 1px solid transparent; border-radius: var(--gf-radius-sm); font-weight: 650; line-height: 1.2; text-decoration: none; cursor: pointer; transition: background-color 140ms ease, border-color 140ms ease, color 140ms ease, box-shadow 140ms ease; }
.base-button--sm { min-height: 2.25rem; padding: 0.45rem 0.7rem; font-size: var(--gf-text-xs); }
.base-button--md { min-height: 2.75rem; padding: 0.65rem 0.9rem; font-size: var(--gf-text-sm); }
.base-button--lg { min-height: 3rem; padding: 0.75rem 1.1rem; font-size: var(--gf-text-md); }
.base-button--primary { border-color: var(--gf-color-brand-700); background: var(--gf-color-brand-700); color: white; }
.base-button--primary:hover:not(:disabled) { border-color: var(--gf-color-brand-800); background: var(--gf-color-brand-800); }
.base-button--secondary { border-color: var(--gf-color-border); background: var(--gf-color-surface); color: var(--gf-color-ink); }
.base-button--secondary:hover:not(:disabled) { border-color: #c5d3c9; background: #f7faf8; }
.base-button--ghost { background: transparent; color: var(--gf-color-brand-800); }
.base-button--ghost:hover:not(:disabled) { background: var(--gf-color-brand-100); }
.base-button--danger { border-color: var(--gf-color-danger); background: var(--gf-color-danger); color: white; }
.base-button--danger:hover:not(:disabled) { border-color: #8f1c13; background: #8f1c13; }
.base-button:disabled { opacity: 0.58; cursor: not-allowed; }
.base-button:focus-visible { outline-offset: 2px; box-shadow: 0 0 0 3px rgb(48 134 90 / 18%); }
.button-spinner { width: 1rem; height: 1rem; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: tourner 700ms linear infinite; }
.is-loading { cursor: progress; }
@keyframes tourner { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .base-button, .button-spinner { transition: none; animation-duration: 1.5s; } }
</style>
