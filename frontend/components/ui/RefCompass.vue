<script setup lang="ts">
const logoUrl = useRuntimeConfig().app.baseURL + 'favicon.svg?v=10'
</script>

<template>
  <img :src="logoUrl" width="128" height="128" alt="" class="shrink-0 h-auto" />
</template>
