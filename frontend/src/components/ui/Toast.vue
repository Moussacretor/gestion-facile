<script setup>
import { onBeforeUnmount, watch } from 'vue'
import Icon from './Icon.vue'

defineOptions({ name: 'NotificationToast' })

const props = defineProps({
  show: { type: Boolean, default: false },
  message: { type: String, default: '' },
  title: { type: String, default: '' },
  variant: { type: String, default: 'success', validator: value => ['success', 'error', 'warning', 'info'].includes(value) },
  duration: { type: Number, default: 4500 },
  dismissLabel: { type: String, default: 'Fermer la notification' },
})

const emit = defineEmits(['dismiss'])
let timeoutId
let tempsRestant = props.duration
let debutMinuteur = 0

function arreterMinuteur(conserverTemps = false) {
  if (timeoutId) {
    window.clearTimeout(timeoutId)
    if (conserverTemps) tempsRestant = Math.max(0, tempsRestant - (Date.now() - debutMinuteur))
  }
  timeoutId = undefined
}

function lancerMinuteur() {
  if (!props.show || props.duration <= 0 || timeoutId) return
  debutMinuteur = Date.now()
  timeoutId = window.setTimeout(() => emit('dismiss'), tempsRestant)
}

function mettreEnPause() {
  arreterMinuteur(true)
}

function reprendre() {
  lancerMinuteur()
}

function reprendreApresFocus(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) reprendre()
}

watch(() => [props.show, props.duration], ([visible, duration]) => {
  arreterMinuteur()
  tempsRestant = duration
  if (visible) lancerMinuteur()
}, { immediate: true })

onBeforeUnmount(arreterMinuteur)

const iconeToast = { success: 'check', error: 'warning', warning: 'warning', info: 'info' }
</script>

<template>
  <Transition name="toast">
    <aside
      v-if="show"
      class="toast"
      :class="`toast--${variant}`"
      :role="variant === 'error' ? 'alert' : 'status'"
      :aria-live="variant === 'error' ? 'assertive' : 'polite'"
      aria-atomic="true"
      @mouseenter="mettreEnPause"
      @mouseleave="reprendre"
      @focusin="mettreEnPause"
      @focusout="reprendreApresFocus"
    >
      <span class="toast-icon" aria-hidden="true"><Icon :name="iconeToast[variant]" size="md" /></span>
      <div class="toast-copy">
        <strong v-if="title">{{ title }}</strong>
        <p>{{ message }}</p>
      </div>
      <button class="toast-dismiss" type="button" :aria-label="dismissLabel" @click="emit('dismiss')">
        <Icon name="close" size="sm" />
      </button>
    </aside>
  </Transition>
</template>

<style scoped>
.toast { position: fixed; z-index: 1100; right: max(1rem, env(safe-area-inset-right)); bottom: max(5.5rem, calc(env(safe-area-inset-bottom) + 5rem)); display: flex; width: min(26rem, calc(100vw - 2rem)); align-items: flex-start; gap: var(--gf-space-3); padding: var(--gf-space-4); border: 1px solid var(--gf-color-border); border-left: 4px solid var(--gf-color-success); border-radius: var(--gf-radius-md); background: var(--gf-color-surface); box-shadow: 0 12px 36px rgb(15 29 20 / 16%); }
.toast--error { border-left-color: var(--gf-color-danger); }
.toast--warning { border-left-color: var(--gf-color-warning); }
.toast--info { border-left-color: #315f81; }
.toast-icon { display: grid; width: 2rem; height: 2rem; flex: 0 0 auto; place-items: center; border-radius: 50%; background: var(--gf-color-brand-100); color: var(--gf-color-success); }
.toast--error .toast-icon { background: #fcebea; color: var(--gf-color-danger); }
.toast--warning .toast-icon { background: #fff4df; color: var(--gf-color-warning); }
.toast--info .toast-icon { background: #eaf1f7; color: #315f81; }
.toast-copy { min-width: 0; flex: 1; }
.toast-copy strong { display: block; margin-bottom: 0.15rem; color: var(--gf-color-ink); font-size: var(--gf-text-sm); }
.toast-copy p { margin: 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); overflow-wrap: anywhere; }
.toast-dismiss { display: grid; width: 2.25rem; height: 2.25rem; flex: 0 0 auto; place-items: center; border: 0; border-radius: var(--gf-radius-sm); background: transparent; color: var(--gf-color-muted); cursor: pointer; }
.toast-dismiss:hover { background: #f1f5f2; color: var(--gf-color-ink); }
.toast-enter-active, .toast-leave-active { transition: opacity 160ms ease, transform 160ms ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(0.5rem); }
@media (min-width: 48rem) { .toast { bottom: max(1.5rem, env(safe-area-inset-bottom)); } }
@media (max-width: 24rem) { .toast { right: 0.5rem; bottom: calc(5.25rem + env(safe-area-inset-bottom)); width: calc(100vw - 1rem); } }
@media (prefers-reduced-motion: reduce) { .toast-enter-active, .toast-leave-active { transition: none; } }
</style>
