<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { fullName } from '../lib/family'
import type { TreeNode } from '../lib/treeLayout'
import { focus } from '../stores/focus'

const props = defineProps<{ node: TreeNode }>()
defineEmits<{ open: [] }>()

const label = computed(() => {
  const { id, relation, weak } = props.node
  return [fullName(id), relation, weak && t.tr_unc[weak]].filter(Boolean).join(', ')
})
</script>

<template>
  <g
    class="n"
    :class="{ me: node.id === focus, sb: node.small }"
    :style="{ '--c': node.colour }"
    :transform="`translate(${node.x} ${node.y})`"
    tabindex="0"
    role="button"
    aria-haspopup="dialog"
    :aria-label="label"
    @click="$emit('open')"
    @keydown.enter.space.prevent="$emit('open')"
  >
    <rect x="-60" y="-56" width="120" :height="node.height" fill="transparent" />
    <circle class="ov" :r="node.radius" />
    <circle v-if="node.weak === 'fm'" class="ht" :r="node.radius" />
    <circle v-if="node.weak" class="dr" :r="node.radius + 8" />
    <text :y="node.small ? 10 : 16" class="mono">{{ node.initial }}</text>
    <text v-for="(line, i) in node.lines" :key="i" :class="line.style" :y="line.y" :font-size="line.size">
      {{ line.text }}
    </text>
  </g>
</template>
