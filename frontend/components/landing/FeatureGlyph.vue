<script setup lang="ts">
defineProps<{ name: 'collect' | 'search' | 'canvas' }>()
</script>

<template>
  <svg viewBox="0 0 100 94" aria-hidden="true" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" fill="var(--surface-panel)">
    <g v-if="name === 'collect'">
      <path d="M10 23 63 9V68L10 82Z" fill="currentColor" />
      <path d="M21 26 74 12V71L21 85Z" />
      <path d="M32 29 85 15V74L32 88Z" />
      <path d="M38 68 51 48 62 56 70 43 79 57V69L38 80Z" fill="currentColor" />
      <circle cx="46" cy="40" r="4" fill="currentColor" />
    </g>
    <g v-else-if="name === 'search'">
      <path d="M7 19H35L43 27H82V75H7Z" fill="currentColor" />
      <path d="M13 31H76V66H13Z" />
      <path d="M7 75 18 38H92L81 75Z" fill="var(--accent-soft)" />
      <path d="M68 67 88 87" stroke-width="8" />
      <circle cx="57" cy="56" r="19" stroke-width="4" />
      <path d="M47 56A10 10 0 0 1 57 46" />
    </g>
    <g v-else>
      <path d="M5 61 49 37 94 61 50 85Z" fill="currentColor" />
      <path d="M5 49 49 25 94 49 50 73Z" fill="var(--accent-soft)" />
      <path d="M5 37 49 13 94 37 50 61Z" />
      <path d="M27 37 49 25 72 37 50 49Z" fill="currentColor" />
      <path d="M1 19H18M9.5 10.5V27.5M81 74H96M88.5 66.5V81.5" />
    </g>
  </svg>
</template>
