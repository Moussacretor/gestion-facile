<script setup>
import { computed } from 'vue'

defineOptions({ name: 'IconeInterface' })

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 'md' },
  title: { type: String, default: '' },
  strokeWidth: { type: [Number, String], default: 1.8 },
})

const icones = {
  home: ['M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z'],
  sales: ['M4 19V5m0 14h16M7 15l4-4 3 2 5-6'],
  purchase: ['M3 7h18l-2 13H5L3 7Zm4 0a5 5 0 0 1 10 0'],
  box: ['m12 3 9 4.5-9 4.5-9-4.5L12 3Zm-9 9 9 4.5 9-4.5M3 16.5 12 21l9-4.5M12 12v9'],
  wallet: ['M3 6.5A2.5 2.5 0 0 1 5.5 4H20v16H5.5A2.5 2.5 0 0 1 3 17.5zM3 8h17m-5 5h2'],
  search: ['m20 20-4.3-4.3M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Z'],
  close: ['m18 6-12 12M6 6l12 12'],
  check: ['m5 12 4 4L19 6'],
  warning: ['M12 3 2.8 20h18.4L12 3Zm0 6v5m0 3h.01'],
  info: ['M12 11v5m0-9h.01M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z'],
  more: ['M5 12h.01M12 12h.01M19 12h.01'],
  chevronRight: ['m9 18 6-6-6-6'],
  chevronDown: ['m6 9 6 6 6-6'],
  user: ['M20 21a8 8 0 0 0-16 0m8-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z'],
  building: ['M3 21h18M5 21V5l7-3 7 3v16M9 8h.01M15 8h.01M9 12h.01M15 12h.01M9 16h.01M15 16h.01'],
  refresh: ['M20 7v5h-5M4 17v-5h5m-3.1-3A7 7 0 0 1 18 7l2 5M4 12l2 5a7 7 0 0 0 12.1-1'],
  plus: ['M12 5v14m-7-7h14'],
  trash: ['M4 7h16m-10 4v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3'],
  edit: ['m14 5 5 5M4 20l4-.8L19 8a2.1 2.1 0 0 0-3-3L5 16l-1 4Z'],
  calendar: ['M7 3v4m10-4v4M4 9h16M5 5h14a1 1 0 0 1 1 1v14H4V6a1 1 0 0 1 1-1Z'],
  filter: ['M4 6h16M7 12h10m-7 6h4'],
  menu: ['M4 6h16M4 12h16M4 18h16'],
  arrowLeft: ['m15 18-6-6 6-6M9 12h11'],
  arrowRight: ['m9 18 6-6-6-6M4 12h11'],
}

const paths = computed(() => icones[props.name] || icones.info)
const pixelSize = computed(() => {
  if (typeof props.size === 'number') return `${props.size}px`
  return ({ xs: '0.875rem', sm: '1rem', md: '1.25rem', lg: '1.5rem', xl: '2rem' })[props.size] || props.size
})
</script>

<template>
  <svg
    :width="pixelSize"
    :height="pixelSize"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-linecap="round"
    stroke-linejoin="round"
    :stroke-width="strokeWidth"
    :role="title ? 'img' : undefined"
    :aria-hidden="title ? undefined : 'true'"
    :aria-label="title || undefined"
    focusable="false"
  >
    <path v-for="path in paths" :key="path" :d="path" />
  </svg>
</template>
