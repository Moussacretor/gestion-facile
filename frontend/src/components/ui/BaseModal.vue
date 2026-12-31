<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'

defineOptions({ name: 'FenetreModaleBase' })

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  description: { type: String, default: '' },
  size: { type: String, default: 'md', validator: value => ['sm', 'md', 'lg', 'xl'].includes(value) },
  closeOnBackdrop: { type: Boolean, default: true },
  closeOnEscape: { type: Boolean, default: true },
  closeLabel: { type: String, default: 'Fermer la fenêtre' },
})

const emit = defineEmits(['update:open', 'close'])
const modalElement = ref(null)
const idUnique = useId()
const titleId = `titre-fenetre-${idUnique}`
const descriptionId = `description-fenetre-${idUnique}`
let elementAvantOuverture = null
let overflowAvantOuverture = ''

function restaurerPageEtFocus() {
  if (typeof document !== 'undefined') document.body.style.overflow = overflowAvantOuverture
  if (elementAvantOuverture instanceof HTMLElement && elementAvantOuverture.isConnected) {
    elementAvantOuverture.focus({ preventScroll: true })
  }
  elementAvantOuverture = null
}

async function preparerOuverture() {
  if (typeof document === 'undefined') return
  elementAvantOuverture = document.activeElement
  overflowAvantOuverture = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  await nextTick()
  const cible = modalElement.value?.querySelector('[data-autofocus]')
    || modalElement.value?.querySelector('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex="0"]')
  ;(cible || modalElement.value)?.focus()
}

function demanderFermeture() {
  emit('update:open', false)
  emit('close')
}

function gererEchap(event) {
  if (event.key === 'Escape' && props.closeOnEscape) {
    event.preventDefault()
    demanderFermeture()
  }
}

function garderFocusDansLaFenetre(event) {
  if (event.key !== 'Tab' || !modalElement.value) return
  const elements = [...modalElement.value.querySelectorAll(
    'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
  )].filter(element => !element.hidden && element.getAttribute('aria-hidden') !== 'true')
  if (!elements.length) {
    event.preventDefault()
    modalElement.value.focus()
    return
  }
  const premier = elements[0]
  const dernier = elements[elements.length - 1]
  // Le focus clavier boucle dans la modale jusqu'à sa fermeture.
  if (event.shiftKey && (document.activeElement === premier || document.activeElement === modalElement.value)) {
    event.preventDefault()
    dernier.focus()
  } else if (!event.shiftKey && document.activeElement === dernier) {
    event.preventDefault()
    premier.focus()
  }
}

watch(() => props.open, (ouverte, precedente) => {
  if (ouverte && !precedente) preparerOuverture()
  if (!ouverte && precedente) restaurerPageEtFocus()
})

onMounted(() => {
  if (props.open) preparerOuverture()
})

onBeforeUnmount(restaurerPageEtFocus)
</script>

<template>
  <Teleport to="body">
    <Transition name="base-modal">
      <div v-if="open" class="modal-backdrop" @click.self="closeOnBackdrop && demanderFermeture()">
        <section
          ref="modalElement"
          class="base-modal"
          :class="`base-modal--${size}`"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          :aria-describedby="description ? descriptionId : undefined"
          tabindex="-1"
          @keydown="garderFocusDansLaFenetre"
          @keydown.esc="gererEchap"
        >
          <header class="modal-header">
            <div class="modal-heading">
              <h2 :id="titleId">{{ title }}</h2>
              <p v-if="description" :id="descriptionId">{{ description }}</p>
            </div>
            <button class="modal-close" type="button" :aria-label="closeLabel" @click="demanderFermeture">
              <Icon name="close" size="md" />
            </button>
          </header>
          <div class="modal-body"><slot /></div>
          <footer v-if="$slots.footer" class="modal-footer"><slot name="footer" /></footer>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-backdrop { position: fixed; z-index: 1000; inset: 0; display: grid; place-items: center; overflow-y: auto; padding: max(1rem, env(safe-area-inset-top)) 1rem max(1rem, env(safe-area-inset-bottom)); background: rgb(15 29 20 / 46%); overscroll-behavior: contain; }
.base-modal { width: 100%; max-height: calc(100dvh - env(safe-area-inset-top) - env(safe-area-inset-bottom) - 2rem); overflow: auto; border: 1px solid var(--gf-color-border); border-radius: var(--gf-radius-lg); background: var(--gf-color-surface); box-shadow: 0 24px 64px rgb(15 29 20 / 20%); }
.base-modal--sm { max-width: 26rem; }
.base-modal--md { max-width: 34rem; }
.base-modal--lg { max-width: 48rem; }
.base-modal--xl { max-width: 64rem; }
.modal-header { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--gf-space-4); padding: var(--gf-space-5) var(--gf-space-6); border-bottom: 1px solid var(--gf-color-border); }
.modal-heading { min-width: 0; }
.modal-header h2 { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-xl); line-height: 1.25; overflow-wrap: anywhere; }
.modal-header p { margin: var(--gf-space-2) 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.modal-close { display: grid; width: 2.75rem; height: 2.75rem; flex: 0 0 auto; place-items: center; border: 1px solid transparent; border-radius: var(--gf-radius-sm); background: transparent; color: var(--gf-color-muted); cursor: pointer; }
.modal-close:hover { border-color: var(--gf-color-border); background: #f5f8f6; color: var(--gf-color-ink); }
.modal-body { min-width: 0; padding: var(--gf-space-6); }
.modal-footer { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--gf-space-2); padding: var(--gf-space-4) var(--gf-space-6); border-top: 1px solid var(--gf-color-border); }
.base-modal:focus { outline: none; }
.base-modal:focus-visible { outline: 3px solid var(--gf-color-focus); outline-offset: -4px; }
.base-modal-enter-active, .base-modal-leave-active { transition: opacity 140ms ease, transform 140ms ease; }
.base-modal-enter-from, .base-modal-leave-to { opacity: 0; transform: translateY(0.35rem) scale(0.99); }
@media (max-width: 47.999rem) { .modal-backdrop { align-items: end; padding: 0; } .base-modal { max-height: calc(100dvh - env(safe-area-inset-top)); border-radius: 1rem 1rem 0 0; } .modal-header { padding: var(--gf-space-4); } .modal-body { padding: var(--gf-space-4); } .modal-footer { padding: var(--gf-space-3) var(--gf-space-4) calc(var(--gf-space-4) + env(safe-area-inset-bottom)); } }
@media (prefers-reduced-motion: reduce) { .base-modal-enter-active, .base-modal-leave-active { transition: none; } }
</style>
