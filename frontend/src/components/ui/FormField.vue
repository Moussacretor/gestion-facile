<script setup>
import { computed, useId } from 'vue'

defineOptions({ name: 'ChampFormulaire' })

const props = defineProps({
  label: { type: String, required: true },
  id: { type: String, default: '' },
  help: { type: String, default: '' },
  error: { type: String, default: '' },
  required: { type: Boolean, default: false },
})

const generatedId = useId()
const inputId = computed(() => props.id || `champ-${generatedId}`)
const helpId = computed(() => `${inputId.value}-aide`)
const errorId = computed(() => `${inputId.value}-erreur`)
const describedBy = computed(() => [props.help && helpId.value, props.error && errorId.value].filter(Boolean).join(' ') || undefined)
</script>

<template>
  <div class="form-field" :class="{ 'has-error': error }">
    <label class="form-field-label" :for="inputId">
      {{ label }}<span v-if="required" class="required-mark" aria-hidden="true"> *</span>
      <span v-if="required" class="sr-only"> (obligatoire)</span>
    </label>
    <div class="form-field-control">
      <slot :id="inputId" :described-by="describedBy" :invalid="Boolean(error)" :required="required" />
    </div>
    <p v-if="help" :id="helpId" class="form-field-help">{{ help }}</p>
    <p v-if="error" :id="errorId" class="form-field-error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.form-field { display: grid; min-width: 0; gap: var(--gf-space-2); }
.form-field-label { color: #33443a; font-size: var(--gf-text-sm); font-weight: 650; }
.form-field-control :deep(input), .form-field-control :deep(select), .form-field-control :deep(textarea) { width: 100%; min-width: 0; min-height: 2.75rem; padding: 0.65rem 0.75rem; border: 1px solid #cdd9d0; border-radius: var(--gf-radius-sm); background: var(--gf-color-surface); color: var(--gf-color-ink); }
.form-field-control :deep(textarea) { min-height: 6rem; resize: vertical; }
.form-field-control :deep(input:hover), .form-field-control :deep(select:hover), .form-field-control :deep(textarea:hover) { border-color: #9aaca0; }
.form-field-control :deep(input:focus-visible), .form-field-control :deep(select:focus-visible), .form-field-control :deep(textarea:focus-visible) { border-color: var(--gf-color-focus); outline: 3px solid rgb(48 134 90 / 15%); outline-offset: 1px; }
.form-field-control :deep([aria-invalid="true"]) { border-color: var(--gf-color-danger); }
.form-field-help, .form-field-error { margin: 0; font-size: var(--gf-text-xs); }
.form-field-help { color: var(--gf-color-muted); }
.form-field-error { color: var(--gf-color-danger); }
.required-mark { color: var(--gf-color-danger); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
</style>
