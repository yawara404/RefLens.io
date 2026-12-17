<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { Bookmark, Check, ChevronDown, Layers, Loader2 } from 'lucide-vue-next'
import type { Board } from '~/types'

const props = withDefaults(defineProps<{
  mode: 'library' | 'canvas'
  boards?: Pick<Board, 'id' | 'title'>[]
  currentBoardId?: string
  disabled?: boolean
  busy?: boolean
  label?: string
}>(), {
  boards: () => [],
  currentBoardId: undefined,
  disabled: false,
  busy: false,
  label: '',
})

const emit = defineEmits<{
  open: []
  library: []
  canvas: [boardId: string]
}>()

const rootRef = ref<HTMLElement | null>(null)
const isOpen = ref(false)
const menuAlign = ref<'left' | 'right'>('right')

const isCanvasMode = computed(() => props.mode === 'canvas')
const triggerLabel = computed(() => props.label || (isCanvasMode.value ? 'キャンバスへ' : 'ライブラリへ'))

function toggle() {
  if (props.disabled || props.busy) return
  if (!isOpen.value) {
    // 画面の左寄りで開く場合はメニューを右方向へ広げ、画面外へはみ出さないようにする
    const trigger = rootRef.value?.querySelector('button')
    const rect = trigger?.getBoundingClientRect()
    menuAlign.value = rect && rect.left + rect.width / 2 < window.innerWidth / 2 ? 'left' : 'right'
  }
  isOpen.value = !isOpen.value
  if (isOpen.value) emit('open')
}

function close() {
  isOpen.value = false
}

function chooseLibrary() {
  if (isCanvasMode.value) return
  close()
  emit('library')
}

function chooseCanvas(boardId: string) {
  if (!isCanvasMode.value) return
  close()
  emit('canvas', boardId)
}

function onDocumentPointerDown(event: PointerEvent) {
  if (!isOpen.value) return
  const target = event.target as Node | null
  if (rootRef.value && target && rootRef.value.contains(target)) return
  close()
}

function onDocumentKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape' && isOpen.value) {
    event.preventDefault()
    close()
  }
}

onMounted(() => {
  document.addEventListener('pointerdown', onDocumentPointerDown)
  document.addEventListener('keydown', onDocumentKeyDown)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onDocumentPointerDown)
  document.removeEventListener('keydown', onDocumentKeyDown)
})
</script>

<template>
  <div ref="rootRef" class="relative shrink-0">
    <button
      type="button"
      class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg px-2 py-1.5 text-[11px] font-semibold shadow-sm transition-colors disabled:opacity-50 sm:gap-1.5 sm:px-3"
      :class="isCanvasMode
        ? 'bg-brand text-brand-fg hover:bg-brand-hover'
        : 'bg-pixiv text-white hover:bg-pixiv-hover'"
      :disabled="disabled || busy"
      aria-haspopup="menu"
      :aria-expanded="isOpen"
      :aria-label="`${triggerLabel}（保存先を選ぶ）`"
      @click.stop="toggle"
    >
      <Loader2 v-if="busy" class="h-3 w-3 shrink-0 animate-spin" aria-hidden="true" />
      <Layers v-else-if="isCanvasMode" class="h-3 w-3 shrink-0" aria-hidden="true" />
      <Bookmark v-else class="h-3 w-3 shrink-0" aria-hidden="true" />
      <span class="truncate">{{ busy ? (isCanvasMode ? '配置中...' : '保存中...') : triggerLabel }}</span>
      <ChevronDown
        class="h-3 w-3 shrink-0 transition-transform"
        :class="isOpen ? 'rotate-180' : ''"
        aria-hidden="true"
      />
    </button>

    <div
      v-if="isOpen"
      class="absolute bottom-full z-[95] mb-1.5 max-h-72 w-64 max-w-[calc(100vw-1rem)] overflow-y-auto rounded-2xl border border-canvas-border-strong bg-canvas-panel p-1.5 shadow-pop animate-scale-in"
      :class="menuAlign === 'left' ? 'left-0' : 'right-0'"
      role="menu"
      aria-label="pixiv作品の保存先"
    >
      <template v-if="!isCanvasMode">
        <button
          type="button"
          role="menuitem"
          class="flex w-full items-center gap-2 rounded-xl px-2 py-2 text-left text-xs font-semibold text-ink transition-colors hover:bg-canvas-hover"
          @click.stop="chooseLibrary"
        >
          <span class="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-pixiv/10 text-pixiv">
            <Bookmark class="h-3.5 w-3.5" aria-hidden="true" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block truncate">ライブラリへ保存</span>
            <span class="block text-[10px] font-normal text-ink-subtle">フォルダに保存します</span>
          </span>
        </button>
      </template>

      <template v-else>
        <p class="px-2 pb-1 text-[10px] font-bold uppercase tracking-wider text-ink-subtle">
          追加するキャンバス
        </p>
        <button
          v-for="board in boards"
          :key="board.id"
          type="button"
          role="menuitem"
          class="flex w-full items-center gap-2 rounded-xl px-2 py-2 text-left text-xs font-semibold text-ink transition-colors hover:bg-canvas-hover"
          @click.stop="chooseCanvas(board.id)"
        >
          <span class="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-brand-soft text-brand">
            <Layers class="h-3.5 w-3.5" aria-hidden="true" />
          </span>
          <span class="min-w-0 flex-1 truncate" :title="board.title">{{ board.title }}</span>
          <Check
            v-if="board.id === currentBoardId"
            class="h-3.5 w-3.5 shrink-0 text-brand"
            aria-label="現在のキャンバス"
          />
        </button>
        <p v-if="!boards.length" class="px-2 py-2 text-[11px] text-ink-subtle">
          キャンバスがありません
        </p>
      </template>
    </div>
  </div>
</template>
