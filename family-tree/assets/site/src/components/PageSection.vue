<script setup lang="ts">
/** A page with its name as heading. */
defineProps<{ title: string }>()
</script>

<template>
  <section class="view wrap">
    <div class="sec-head">
      <h1>{{ title }}</h1>
      <slot name="beside" />
    </div>
    <slot />
  </section>
</template>
