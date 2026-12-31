<script setup>
import BaseButton from './BaseButton.vue'
import BaseModal from './BaseModal.vue'

defineOptions({ name: 'DialogueConfirmation' })

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  message: { type: String, required: true },
  confirmLabel: { type: String, default: 'Confirmer' },
  cancelLabel: { type: String, default: 'Annuler' },
  destructive: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  loadingLabel: { type: String, default: 'Traitement…' },
})

const emit = defineEmits(['update:open', 'confirm', 'cancel'])

function annuler() {
  if (props.loading) return
  emit('update:open', false)
  emit('cancel')
}

function synchroniserOuverture(ouverte) {
  if (props.loading && !ouverte) return
  emit('update:open', ouverte)
  if (!ouverte) emit('cancel')
}
</script>

<template>
  <BaseModal :open="open" :title="title" size="sm" @update:open="synchroniserOuverture">
    <p class="confirmation-message">{{ message }}</p>
    <template #footer>
      <BaseButton variant="secondary" :disabled="loading" @click="annuler">{{ cancelLabel }}</BaseButton>
      <BaseButton
        :variant="destructive ? 'danger' : 'primary'"
        :loading="loading"
        :loading-label="loadingLabel"
        @click="emit('confirm')"
      >
        {{ loading ? loadingLabel : confirmLabel }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<style scoped>
.confirmation-message { margin: 0; color: var(--gf-color-muted); font-size: var(--gf-text-md); line-height: 1.6; }
</style>
