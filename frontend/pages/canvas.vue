<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useBoardStore } from '~/stores/boardStore'
import { useSeo } from '~/composables/useSeo'

useSeo({
  title: 'Canvas（無限キャンバス） | RefLens.io',
  description: '参照資料を自由に並べ、拡大縮小・回転・AI解析ができる無限キャンバス。',
  path: '/canvas',
  noindex: true,
})

const boardStore = useBoardStore()
const router = useRouter()
const error = ref('')
const loading = ref(false)

async function openCanvas() {
  const entryRoute = router.currentRoute.value
  loading.value = true
  error.value = ''

  try {
    // ボードの詳細は遷移先で読み込む。ここでは現在のセッションの遷移先だけを取得する。
    const [target] = await boardStore.fetchBoardTabs()
    if (router.currentRoute.value !== entryRoute) return
    if (target?.id) {
      await router.replace(`/board/${target.id}`)
      return
    }
  } catch (cause) {
    console.error('Failed to open canvas:', cause)
  } finally {
    loading.value = false
  }

  if (router.currentRoute.value === entryRoute) {
    error.value = 'キャンバスを読み込めませんでした。APIサーバーの接続を確認して再試行してください。'
  }
}

onMounted(openCanvas)
</script>

<template>
  <div class="min-h-screen bg-canvas-bg flex flex-col items-center justify-center gap-4 text-ink-subtle text-sm px-5 text-center">
    <h1 class="sr-only">キャンバスを開いています</h1>
    <p>{{ error || 'キャンバスを開いています...' }}</p>
    <button v-if="error" type="button" class="rounded-lg bg-brand px-4 py-2 text-brand-fg font-semibold disabled:opacity-50" :disabled="loading" @click="openCanvas">
      再試行
    </button>
  </div>
</template>
