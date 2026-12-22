<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  Bookmark,
  Check,
  GripVertical,
  Loader2,
  RefreshCw,
  Plus,
  Search,
  Trash2,
  X,
} from 'lucide-vue-next'
import type { Board, CanvasItem } from '~/types'
import { useBoardStore } from '~/stores/boardStore'
import { useMobileNav } from '~/composables/useMobileNav'
import AppHeader from '~/components/ui/AppHeader.vue'
import InfiniteCanvas from '~/components/canvas/InfiniteCanvas.vue'
import AIInsightDrawer from '~/components/panel/AIInsightDrawer.vue'
import SearchFilterBar from '~/components/panel/SearchFilterBar.vue'
import PixivImportModal from '~/components/panel/PixivImportModal.vue'
import InstagramImportModal from '~/components/panel/InstagramImportModal.vue'
import CanvasSaveModal from '~/components/panel/CanvasSaveModal.vue'
import CanvasControls from '~/components/ui/CanvasControls.vue'
import AssetFileBrowser from '~/components/browser/AssetFileBrowser.vue'
import QuickLookModal from '~/components/browser/QuickLookModal.vue'
import { useAuthStore } from '~/stores/authStore'
import { useToast } from '~/composables/useToast'
import { useSeo } from '~/composables/useSeo'
import { useRequireAuth } from '~/composables/useRequireAuth'

const route = useRoute()
const router = useRouter()
const boardStore = useBoardStore()
const mobileNav = useMobileNav()
const auth = useAuthStore()
const toast = useToast()

const boardId = computed(() => route.params.id as string)
definePageMeta({ key: 'canvas-workspace' })

// ボードは個人の作業スペースなので検索インデックスには載せない（タイトルだけタブに反映）
useSeo(computed(() => {
  const name = boardStore.currentBoard?.id === boardId.value ? boardStore.currentBoard.title?.trim() : ''
  return {
    title: name ? `${name} | Canvas | RefLens.io` : 'Canvas | RefLens.io',
    description: 'ボードに配置した参照資料を無限キャンバスで閲覧できます。',
    path: `/board/${boardId.value}`,
    noindex: true,
  }
}))

const canvasRef = ref<InstanceType<typeof InfiniteCanvas> | null>(null)
const isInsightOpen = ref(false)
const isSearchModalOpen = ref(false)
const isPixivModalOpen = ref(false)
const isInstagramModalOpen = ref(false)
const isSaveModalOpen = ref(false)
const editableTitle = ref('')
const boardReady = ref(false)
const loadError = ref(false)
const boards = ref<Pick<Board, 'id' | 'title'>[]>([])
const tabListRef = ref<HTMLElement | null>(null)
const isCreateDialogOpen = ref(false)
const isCreatingBoard = ref(false)
const isSwitchingBoard = ref(false)
const newBoardTitle = ref('')
const boardPendingDelete = ref<Pick<Board, 'id' | 'title'> | null>(null)
const inactiveDeleteBoard = ref<Board | null>(null)
const deleteBoardLoadFailed = ref(false)
const isDeletingBoard = ref(false)
const draggingTabId = ref<string | null>(null)
const visitedBoards = new Set<string>()
const restoreViewport = ref(false)
const tabs = computed(() => {
  const current = boardStore.currentBoard
  if (!current || current.id !== boardId.value) return boards.value
  const entries = boards.value.map(board => board.id === current.id ? current : board)
  return entries.some(board => board.id === current.id) ? entries : [...entries, current]
})
const tabNavigationBusy = computed(() => isCreatingBoard.value || isSwitchingBoard.value || isDeletingBoard.value || boardStore.isLoading)

// -------------------------------------------------------------
// タブの並び順（アカウントごとにローカル保存）
// -------------------------------------------------------------
const tabOrderStorageKey = computed(() => `reflens-canvas-tab-order:${auth.user?.id || 'guest'}`)

function readTabOrder(): string[] {
  if (typeof window === 'undefined') return []
  try {
    const raw = window.localStorage.getItem(tabOrderStorageKey.value)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed.filter((id): id is string => typeof id === 'string') : []
  } catch {
    return []
  }
}

/** 保存済みの並び順を適用する。新しいボードはサーバー順のまま末尾へ。 */
function applyTabOrder<T extends Pick<Board, 'id'>>(list: T[]): T[] {
  const order = readTabOrder()
  if (!order.length) return list
  const rank = new Map(order.map((id, index) => [id, index]))
  return [...list].sort((a, b) => {
    const ra = rank.get(a.id) ?? Number.MAX_SAFE_INTEGER
    const rb = rank.get(b.id) ?? Number.MAX_SAFE_INTEGER
    return ra - rb
  })
}

function persistTabOrder() {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(tabOrderStorageKey.value, JSON.stringify(boards.value.map(board => board.id)))
  } catch {
    /* localStorage が使えない環境では表示中の順序のみ */
  }
}

function moveTab(from: number, to: number) {
  if (from === to || from < 0 || to < 0 || from >= boards.value.length || to >= boards.value.length) return
  const next = [...boards.value]
  const [moved] = next.splice(from, 1)
  next.splice(to, 0, moved)
  boards.value = next
  persistTabOrder()
}

function moveTabBy(tab: Pick<Board, 'id'>, delta: number) {
  const from = boards.value.findIndex(board => board.id === tab.id)
  if (from === -1) return
  moveTab(from, from + delta)
}

type TabDragState = { id: string; pointerId: number; startX: number; moved: boolean }
let tabDrag: TabDragState | null = null

function startTabDrag(event: PointerEvent, tab: Pick<Board, 'id'>) {
  if (event.button !== 0 || tabNavigationBusy.value || tabs.value.length < 2) return
  tabDrag = { id: tab.id, pointerId: event.pointerId, startX: event.clientX, moved: false }
  try {
    (event.currentTarget as HTMLElement | null)?.setPointerCapture(event.pointerId)
  } catch {
    /* キャプチャ非対応時は pointermove で継続 */
  }
}

function onTabDragMove(event: PointerEvent) {
  if (!tabDrag || tabDrag.pointerId !== event.pointerId) return
  if (!tabDrag.moved) {
    if (Math.abs(event.clientX - tabDrag.startX) < 6) return
    tabDrag.moved = true
    draggingTabId.value = tabDrag.id
  }
  event.preventDefault()

  const list = tabListRef.value
  if (!list) return
  const listRect = list.getBoundingClientRect()
  if (event.clientX < listRect.left + 24) list.scrollLeft = Math.max(0, list.scrollLeft - 12)
  else if (event.clientX > listRect.right - 24) list.scrollLeft += 12

  const tabEls = [...list.querySelectorAll<HTMLElement>('[data-tab-id]')]
  if (!tabEls.length) return
  let target = tabEls.findIndex((el) => {
    const rect = el.getBoundingClientRect()
    return event.clientX >= rect.left && event.clientX <= rect.right
  })
  if (target === -1) {
    const first = tabEls[0].getBoundingClientRect()
    const last = tabEls[tabEls.length - 1].getBoundingClientRect()
    target = event.clientX < first.left ? 0 : event.clientX > last.right ? tabEls.length - 1 : -1
  }
  if (target === -1) return

  const targetId = tabEls[target]?.dataset.tabId
  if (!targetId || targetId === tabDrag.id) return
  const from = boards.value.findIndex(board => board.id === tabDrag!.id)
  const to = boards.value.findIndex(board => board.id === targetId)
  if (from === -1 || to === -1 || from === to) return
  moveTab(from, to)
}

function endTabDrag(event?: PointerEvent) {
  if (!tabDrag) return
  if (event && event.pointerId !== tabDrag.pointerId) return
  const moved = tabDrag.moved
  const current = event?.currentTarget as HTMLElement | null
  try {
    if (current && tabDrag && current.hasPointerCapture(tabDrag.pointerId)) {
      current.releasePointerCapture(tabDrag.pointerId)
    }
  } catch {
    /* ignore */
  }
  tabDrag = null
  draggingTabId.value = null
  if (moved) persistTabOrder()
}

// -------------------------------------------------------------
// タブの削除
// -------------------------------------------------------------
const isDeleteBoardDialogOpen = computed(() => !!boardPendingDelete.value && !isSaveModalOpen.value)
const { dialogRef: deleteBoardDialogRef } = useDialogA11y(isDeleteBoardDialogOpen, closeDeleteBoardDialog)
const deleteBoardItemCount = computed(() => {
  const target = boardPendingDelete.value
  if (!target) return null
  if (target.id === boardStore.currentBoard?.id) return boardStore.items.length
  return inactiveDeleteBoard.value ? (inactiveDeleteBoard.value.items?.length ?? 0) : null
})

async function loadDeleteBoard() {
  const target = boardPendingDelete.value
  if (!target || target.id === boardStore.currentBoard?.id) return
  deleteBoardLoadFailed.value = false
  try {
    const board = await boardStore.fetchBoard(target.id)
    if (boardPendingDelete.value === target) inactiveDeleteBoard.value = board
  } catch {
    if (boardPendingDelete.value === target) deleteBoardLoadFailed.value = true
  }
}

function requestDeleteBoard(tab: Pick<Board, 'id' | 'title'>) {
  if (tabNavigationBusy.value) return
  if (tabs.value.length <= 1) {
    toast.error('最後のキャンバスは削除できません')
    return
  }
  inactiveDeleteBoard.value = null
  deleteBoardLoadFailed.value = false
  boardPendingDelete.value = { id: tab.id, title: tab.title }
  void loadDeleteBoard()
}

function closeDeleteBoardDialog() {
  if (!isDeletingBoard.value) boardPendingDelete.value = null
}

/** 削除確認から一括セーブを開き、閉じたら削除確認へ戻す */
function openBulkSaveFromDelete() {
  if (!isDeleteBoardDialogOpen.value || !deleteBoardItemCount.value || isDeletingBoard.value) return
  if (!requireAuth('キャンバスの一括フォルダ保存')) return
  isSaveModalOpen.value = true
}

async function confirmDeleteBoard() {
  const target = boardPendingDelete.value
  if (!target || !isDeleteBoardDialogOpen.value || isDeletingBoard.value) return
  const wasCurrent = target.id === boardId.value
  const index = boards.value.findIndex(board => board.id === target.id)
  isDeletingBoard.value = true
  try {
    if (wasCurrent && !await flushBoardEdits()) {
      toast.error('保存できなかったため削除を中止しました')
      return
    }
    if (!await boardStore.deleteBoard(target.id)) return

    boards.value = boards.value.filter(board => board.id !== target.id)
    persistTabOrder()
    visitedBoards.delete(target.id)
    boardPendingDelete.value = null

    if (wasCurrent) {
      const next = boards.value[Math.min(Math.max(index, 0), boards.value.length - 1)]
      isSwitchingBoard.value = true
      try {
        await router.replace(next ? `/board/${next.id}` : '/canvas')
      } finally {
        isSwitchingBoard.value = false
      }
    }
  } finally {
    isDeletingBoard.value = false
  }
}

/** ログイン専用アクションのガード（通知とダイアログ起動は共通 composable） */
const requireAuth = useRequireAuth()

function handleOpenSaveModal() {
  if (!requireAuth('キャンバスの一括フォルダ保存')) return
  isSaveModalOpen.value = true
}

async function init() {
  const requestedId = boardId.value
  boardReady.value = false
  loadError.value = false
  restoreViewport.value = visitedBoards.has(requestedId)
  isInsightOpen.value = false
  isSearchModalOpen.value = false
  boardStore.searchQuery = ''
  boardStore.searchPredictedTags = []

  const board = await boardStore.loadBoard(requestedId)
  if (boardId.value !== requestedId) return
  boardReady.value = !!board && board.id === requestedId
  loadError.value = !boardReady.value
  if (board) {
    editableTitle.value = board.title
    visitedBoards.add(board.id)
  }
}

async function loadTabs() {
  try {
    const saved = await boardStore.fetchBoardTabs()
    const known = new Map(boards.value.map(board => [board.id, board]))
    const savedIds = new Set(saved.map(board => board.id))
    boards.value = applyTabOrder([
      ...saved.map(board => known.get(board.id) || board),
      ...boards.value.filter(board => !savedIds.has(board.id)),
    ])
  } catch {
    toast.error('キャンバスの一覧を読み込めませんでした')
  }
}

function keepActiveTabVisible() {
  if (draggingTabId.value) return
  const list = tabListRef.value
  const tab = list?.querySelector<HTMLElement>('[aria-current="page"]')
  if (!list || !tab) return
  const listRect = list.getBoundingClientRect()
  const tabRect = tab.getBoundingClientRect()
  if (tabRect.right > listRect.right) list.scrollLeft += tabRect.right - listRect.right
  else if (tabRect.left < listRect.left) list.scrollLeft += tabRect.left - listRect.left
}

watch([boardId, tabs], keepActiveTabVisible, { flush: 'post' })

async function switchBoard(id: string) {
  if (id === boardId.value || tabNavigationBusy.value) return
  isSwitchingBoard.value = true
  try {
    await router.push(`/board/${id}`)
  } finally {
    isSwitchingBoard.value = false
  }
}

function openCreateDialog() {
  newBoardTitle.value = ''
  isCreateDialogOpen.value = true
}

function closeCreateDialog() {
  if (!isCreatingBoard.value) isCreateDialogOpen.value = false
}

async function createBoard() {
  if (isCreatingBoard.value) return
  isCreatingBoard.value = true
  const startedFrom = boardId.value
  const account = auth.user?.id
  try {
    const board = await boardStore.createBoard(newBoardTitle.value.trim() || '新しいキャンバス')
    if (auth.user?.id !== account || boardId.value !== startedFrom) return
    boards.value = applyTabOrder([...boards.value.filter(tab => tab.id !== board.id), board])
    persistTabOrder()
    isCreateDialogOpen.value = false
    await router.push(`/board/${board.id}`)
  } catch (error: any) {
    toast.error('キャンバスを作成できませんでした', error?.data?.detail || error?.message)
  } finally {
    isCreatingBoard.value = false
  }
}

function handleOpenInsight(item?: CanvasItem | null) {
  if (item) boardStore.selectItem(item.id)
  if (typeof window !== 'undefined' && window.matchMedia('(max-width: 767px)').matches) {
    boardStore.isBrowserOpen = false
    mobileNav.close()
  }
  isInsightOpen.value = true
}

function toggleBookmarkBrowser() {
  boardStore.toggleBrowser()
  if (boardStore.isBrowserOpen) {
    mobileNav.close()
    if (typeof window !== 'undefined' && window.matchMedia('(max-width: 767px)').matches) {
      isInsightOpen.value = false
    }
  }
}

function handleTagFilter(tag: string) {
  boardStore.searchQuery = boardStore.searchQuery === tag ? '' : tag
}

async function saveTitle() {
  const title = editableTitle.value.trim()
  const id = boardId.value
  if (title && title !== boardStore.currentBoard?.title && await boardStore.updateBoardTitle(title)) {
    boards.value = boards.value.map(tab => tab.id === id ? { id, title } : tab)
  }
}

function handleFitView() {
  canvasRef.value?.fitView()
}

const { dialogRef: searchDialogRef } = useDialogA11y(isSearchModalOpen, () => { isSearchModalOpen.value = false })
const { dialogRef: createDialogRef } = useDialogA11y(isCreateDialogOpen, closeCreateDialog)

async function flushBoardEdits() {
  // 自動保存の待ち時間中にページ移動しても編集を失わない。
  const deletion = boardStore.waitForItemDeletion()
  if (deletion) await deletion
  return await canvasRef.value?.flushAutoSave() !== false
}

onBeforeRouteLeave(flushBoardEdits)
onBeforeRouteUpdate((to, from) => to.params.id === from.params.id || flushBoardEdits())
watch(boardId, () => {
  boardPendingDelete.value = null
  inactiveDeleteBoard.value = null
  isSaveModalOpen.value = false
  void init()
})
onMounted(() => {
  void init()
  void loadTabs()
  if (!boardStore.hasLoadedBookmarks) void boardStore.fetchBookmarks()
  if (!boardStore.folders.length) void boardStore.fetchFolders()
})
</script>

<template>
  <div class="relative w-full h-app-screen overflow-hidden bg-canvas-bg text-ink flex flex-col select-none antialiased">
    <!-- サイト全体で統一された共通ヘッダー（Manager / View / Canvas で完全共通） -->
    <AppHeader />
    <h1 class="sr-only">{{ boardStore.currentBoard?.title || 'キャンバス' }}</h1>

    <nav aria-label="キャンバスタブ" class="z-20 flex shrink-0 items-center gap-2 border-b border-canvas-border bg-canvas-panel px-2.5 sm:px-4">
      <span class="studio-kicker hidden lg:inline-flex shrink-0 pr-1.5 border-r border-canvas-border py-1" aria-hidden="true">Boards</span>
      <div ref="tabListRef" class="flex min-w-0 items-center gap-1 overflow-x-auto overscroll-x-contain no-scrollbar py-1">
        <div
          v-for="tab in tabs"
          :key="tab.id"
          :data-tab-id="tab.id"
          class="group flex h-10 w-44 shrink-0 items-center rounded-lg border transition-all sm:h-8.5 sm:w-56"
          :class="[
            tab.id === boardId
              ? 'border-brand bg-brand-soft text-brand shadow-2xs'
              : 'border-transparent text-ink-muted hover:bg-canvas-hover hover:text-ink',
            draggingTabId === tab.id ? 'opacity-60 ring-2 ring-brand/40' : '',
          ]"
        >
          <button
            type="button"
            class="flex h-full min-w-0 flex-1 items-center pl-2.5 pr-1 text-left text-xs font-bold disabled:opacity-60"
            :aria-current="tab.id === boardId ? 'page' : undefined"
            :disabled="tabNavigationBusy"
            :title="tab.title"
            @click="switchBoard(tab.id)"
          >
            <span class="truncate">{{ tab.title }}</span>
          </button>
          <button
            type="button"
            class="grid h-9 w-7 shrink-0 cursor-grab touch-none place-items-center rounded-md text-ink-subtle opacity-60 transition-opacity hover:text-ink hover:opacity-100 focus-visible:opacity-100 disabled:opacity-30 active:cursor-grabbing group-hover:opacity-100 sm:h-8 sm:w-6"
            :disabled="tabNavigationBusy || tabs.length < 2"
            :aria-label="`${tab.title}を並び替え`"
            title="ドラッグまたは左右キーで並び替え"
            @pointerdown.stop="startTabDrag($event, tab)"
            @pointermove="onTabDragMove"
            @pointerup="endTabDrag"
            @pointercancel="endTabDrag"
            @keydown.left.prevent="moveTabBy(tab, -1)"
            @keydown.right.prevent="moveTabBy(tab, 1)"
          >
            <GripVertical class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="mr-1 grid h-9 w-7 shrink-0 place-items-center rounded-md text-ink-subtle opacity-70 transition-colors hover:bg-danger-soft hover:text-danger hover:opacity-100 focus-visible:opacity-100 disabled:opacity-30 group-hover:opacity-100 sm:h-8 sm:w-6"
            :disabled="tabNavigationBusy || tabs.length <= 1"
            :aria-label="`${tab.title}を削除`"
            :title="tabs.length <= 1 ? '最後のキャンバスは削除できません' : 'タブを削除'"
            @click.stop="requestDeleteBoard(tab)"
          >
            <X class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>
      <button
        type="button"
        class="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-brand hover:bg-brand-soft disabled:opacity-50 sm:h-9 sm:w-9"
        aria-label="新規キャンバス"
        title="新規キャンバス"
        :disabled="tabNavigationBusy"
        @click="openCreateDialog"
      >
        <Plus class="h-5 w-5" aria-hidden="true" />
      </button>
    </nav>

    <!-- ワークスペース -->
    <main id="main-content" tabindex="-1" class="relative flex-1 w-full h-full min-h-0 overflow-hidden flex focus:outline-none">
      <!-- モバイル用ドロワー背景オーバーレイ -->
      <div
        v-if="boardReady && (boardStore.isBrowserOpen || isInsightOpen)"
        class="md:hidden absolute inset-0 bg-canvas-bg/60 z-30"
        @click="boardStore.isBrowserOpen = false; isInsightOpen = false"
      />

      <!-- ブックマークブラウザ -->
      <AssetFileBrowser
        v-if="boardReady && boardStore.isBrowserOpen"
        :board-id="boardId"
        :insight-open="isInsightOpen"
        @placed="canvasRef?.fitView($event)"
      />

      <div data-canvas-pane class="relative flex-1 min-w-0 h-full overflow-hidden" style="container-type: inline-size; container-name: canvas-pane" @pointerdown.capture="boardStore.setSelectionTarget('canvas')" @focusin.capture="boardStore.setSelectionTarget('canvas')">
        <InfiniteCanvas
          v-if="boardReady"
          :key="boardId"
          ref="canvasRef"
          :board-id="boardId"
          :restore-viewport="restoreViewport"
          @open-insight="handleOpenInsight"
          @open-pixiv="isPixivModalOpen = true"
        />

        <div v-if="!boardReady" class="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center" role="status" aria-live="polite">
          <Loader2 v-if="!loadError" class="w-6 h-6 text-brand animate-spin" aria-hidden="true" />
          <p class="text-sm font-semibold">{{ loadError ? 'キャンバスを読み込めませんでした' : 'キャンバスを読み込んでいます…' }}</p>
          <p v-if="loadError" class="text-xs text-ink-muted">接続と、このボードへのアクセス権を確認してください。</p>
          <button v-if="loadError" type="button" class="inline-flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-xs font-bold text-brand-fg hover:bg-brand-hover" @click="init">
            <RefreshCw class="w-3.5 h-3.5" aria-hidden="true" />再試行
          </button>
          <NuxtLink v-if="loadError" :to="auth.isAuthenticated ? '/' : '/?demo=1'" class="text-xs text-brand underline underline-offset-4">資料ライブラリに戻る</NuxtLink>
        </div>
        <div v-if="boardReady && auth.isAuthenticated" class="absolute bottom-32 right-3 z-20 floating-bar rounded-xl px-2.5 py-1.5 text-[11px] text-ink-muted flex items-center gap-1.5" role="status" aria-live="polite" aria-atomic="true">
          <Loader2 v-if="boardStore.isSaving" class="w-3.5 h-3.5 animate-spin" aria-hidden="true" />
          <Check v-else-if="!boardStore.hasUnsavedChanges" class="w-3.5 h-3.5 text-ok" aria-hidden="true" />
          <span>{{ boardStore.isSaving ? '保存中…' : boardStore.hasUnsavedChanges ? '未保存の変更' : '保存済み' }}</span>
          <button v-if="boardStore.hasUnsavedChanges && !boardStore.isSaving" type="button" class="text-brand font-semibold underline underline-offset-2" @click="canvasRef?.flushAutoSave()">保存</button>
        </div>

        <!-- キャンバス左上: ブックマーク開閉 + ボード情報・キャンバス内検索バー -->
        <div v-if="boardReady" class="absolute top-3 left-3 z-20 flex items-center gap-1.5 pointer-events-none max-w-[calc(100%-9rem)] sm:max-w-[calc(100%-12rem)] whitespace-nowrap">
          <!-- ブックマークブラウザが閉じているとき、左上からも1クリックで開けるボタン -->
          <button
            v-if="!boardStore.isBrowserOpen"
            type="button"
            class="pointer-events-auto floating-bar px-3 py-1.5 rounded-xl flex items-center gap-1.5 text-xs font-bold text-ink hover:text-brand transition-colors shrink-0 shadow-sm whitespace-nowrap"
            aria-label="ブックマークブラウザを開く"
            title="ブックマークブラウザを開く [B]"
            @click="toggleBookmarkBrowser"
          >
            <Bookmark class="w-3.5 h-3.5 text-brand shrink-0" />
            <span class="hidden min-[375px]:inline">ブックマーク</span>
            <span class="px-1.5 py-0.2 rounded-full bg-canvas-bg border border-canvas-border text-[10px] font-mono text-ink-muted shrink-0">
              {{ boardStore.bookmarks.length }}
            </span>
          </button>

          <!-- ボード名・キャンバス検索モーダル起動ピル -->
          <button
            type="button"
            class="pointer-events-auto floating-bar px-3 py-1.5 rounded-xl flex items-center gap-2 text-xs font-bold text-ink hover:border-brand transition-colors min-w-0 shadow-sm whitespace-nowrap"
            title="キャンバス内検索・ボード名の変更"
            aria-label="キャンバス内検索・ボード名の変更"
            @click="isSearchModalOpen = true"
          >
            <Search class="w-3.5 h-3.5 text-brand shrink-0" />
            <span class="hidden sm:inline truncate max-w-[180px]">{{ boardStore.searchQuery || 'キャンバス設定' }}</span>
            <span class="hidden shrink-0 rounded-full border border-canvas-border bg-canvas-bg px-1.5 font-mono text-[10px] text-ink-muted sm:inline">{{ boardStore.items.length }}枚</span>
          </button>

          <!-- 検索フィルタ解除ボタン -->
          <button
            v-if="boardStore.searchQuery"
            type="button"
            class="pointer-events-auto floating-bar px-2.5 py-1.5 rounded-xl text-[11px] font-bold text-danger flex items-center gap-1 shrink-0 whitespace-nowrap"
            title="検索絞り込みを解除"
            @click="boardStore.searchQuery = ''"
          >
            <X class="w-3.5 h-3.5 shrink-0" />
            <span class="hidden sm:inline">解除</span>
          </button>

          <!-- デモ表示バッジ (未ログイン時) -->
          <div
            v-if="!auth.isAuthenticated"
            class="hidden sm:flex pointer-events-auto floating-bar px-2.5 py-1.5 rounded-xl items-center gap-1.5 text-[11px] font-mono font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30 shrink-0 shadow-sm"
          >
            <span>DEMO MODE</span>
          </div>
        </div>

        <!-- 下部メインドック（w-max を指定してボタン文字の縦折り返しを完全防止） -->
        <div v-if="boardReady" class="absolute bottom-3 sm:bottom-6 left-1/2 -translate-x-1/2 w-max max-w-[calc(100%-1rem)] sm:max-w-[calc(100%-2rem)] z-20 pointer-events-auto pb-safe">
          <CanvasControls
            :board-id="boardId"
            @fit-view="handleFitView"
            @reset-view="canvasRef?.resetView()"
            @open-pixiv="isPixivModalOpen = true"
            @open-instagram="isInstagramModalOpen = true"
            @open-insight="handleOpenInsight(boardStore.activeItem)"
            @open-save-modal="handleOpenSaveModal"
          />
        </div>
      </div>

      <Teleport to="body">
        <div v-if="isCreateDialogOpen" class="fixed inset-0 z-[75] flex items-end justify-center p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] scrim sm:items-center" @click.self="closeCreateDialog">
          <form
            ref="createDialogRef"
            class="w-full max-w-sm space-y-4 rounded-2xl border border-canvas-border bg-canvas-panel p-4 shadow-pop"
            role="dialog"
            aria-modal="true"
            aria-labelledby="new-canvas-title"
            @submit.prevent="createBoard"
          >
            <h2 id="new-canvas-title" class="text-sm font-bold">新規キャンバス</h2>
            <label class="block space-y-1.5 text-xs font-semibold">
              <span>キャンバス名</span>
              <input
                v-model="newBoardTitle"
                type="text"
                maxlength="255"
                placeholder="新しいキャンバス"
                class="w-full min-h-11 rounded-xl border border-canvas-border-strong bg-canvas-bg px-3 text-base focus:border-brand focus:outline-none sm:text-sm"
                autofocus
                :readonly="isCreatingBoard"
              >
            </label>
            <div class="flex justify-end gap-2">
              <button type="button" class="min-h-11 rounded-xl px-3 text-sm font-semibold text-ink-muted hover:bg-canvas-hover" :disabled="isCreatingBoard" @click="closeCreateDialog">キャンセル</button>
              <button type="submit" class="min-h-11 rounded-xl bg-brand px-4 text-sm font-bold text-brand-fg hover:bg-brand-hover disabled:opacity-50" :disabled="isCreatingBoard">
                {{ isCreatingBoard ? '作成中…' : '作成' }}
              </button>
            </div>
          </form>
        </div>
      </Teleport>

      <!-- キャンバスタブの削除確認 -->
      <Teleport to="body">
        <div
          v-if="isDeleteBoardDialogOpen && boardPendingDelete"
          class="fixed inset-0 z-[76] flex items-end justify-center p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] scrim animate-fade-in sm:items-center"
          @click.self="closeDeleteBoardDialog"
        >
          <section
            ref="deleteBoardDialogRef"
            class="w-full max-w-sm space-y-4 rounded-2xl border border-canvas-border bg-canvas-panel p-4 shadow-pop"
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-canvas-title"
            aria-describedby="delete-canvas-description"
          >
            <div class="flex items-start gap-3">
              <div class="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-danger-soft text-danger">
                <Trash2 class="h-4 w-4" aria-hidden="true" />
              </div>
              <div class="min-w-0 space-y-1">
                <h2 id="delete-canvas-title" class="text-sm font-bold text-ink">キャンバスを削除</h2>
                <p id="delete-canvas-description" class="text-xs leading-relaxed text-ink-muted">
                  「{{ boardPendingDelete.title }}」を削除しますか？キャンバス上の資料の配置も削除されます。この操作は取り消せません。
                </p>
              </div>
            </div>

            <div class="space-y-1.5 rounded-xl border border-brand/30 bg-brand-soft/50 p-3">
              <p class="flex items-center gap-1.5 text-[11px] font-bold text-ink">
                <Bookmark class="h-3.5 w-3.5 text-brand" aria-hidden="true" />
                削除前の一括セーブ
              </p>
              <p class="text-[11px] leading-relaxed text-ink-muted" role="status">
                <template v-if="deleteBoardLoadFailed">保存できる資料を確認できませんでした。</template>
                <template v-else-if="deleteBoardItemCount === null">資料を確認中…</template>
                <template v-else-if="deleteBoardItemCount === 0">このキャンバスに保存する資料はありません。</template>
                <template v-else>このキャンバスの{{ deleteBoardItemCount }}件の資料を、ライブラリのフォルダへまとめて保存できます。</template>
              </p>
              <button
                v-if="deleteBoardItemCount || deleteBoardLoadFailed"
                type="button"
                class="inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-brand-soft px-2.5 text-[11px] font-bold text-brand transition-colors hover:bg-brand hover:text-brand-fg disabled:opacity-50"
                :disabled="isDeletingBoard"
                @click="deleteBoardLoadFailed ? loadDeleteBoard() : openBulkSaveFromDelete()"
              >
                {{ deleteBoardLoadFailed ? '資料を再確認' : '一括セーブを開く' }}
              </button>
            </div>

            <div class="flex justify-end gap-2">
              <button
                type="button"
                class="min-h-11 rounded-xl px-3 text-sm font-semibold text-ink-muted hover:bg-canvas-hover disabled:opacity-50"
                :disabled="isDeletingBoard"
                @click="closeDeleteBoardDialog"
              >
                キャンセル
              </button>
              <button
                type="button"
                class="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-danger px-4 text-sm font-bold text-white hover:opacity-90 disabled:opacity-50"
                :disabled="isDeletingBoard"
                @click="confirmDeleteBoard"
              >
                <Loader2 v-if="isDeletingBoard" class="h-4 w-4 animate-spin" aria-hidden="true" />
                <Trash2 v-else class="h-4 w-4" aria-hidden="true" />
                {{ isDeletingBoard ? '削除中…' : '削除する' }}
              </button>
            </div>
          </section>
        </div>
      </Teleport>

      <!-- キャンバス内検索・タグ絞り込み・ボード名変更モーダル -->
      <Teleport to="body">
        <div
          v-if="isSearchModalOpen"
          class="fixed inset-0 z-[75] flex items-end sm:items-center justify-center p-2 sm:p-4 scrim animate-fade-in"
          @click.self="isSearchModalOpen = false"
        >
          <div
            class="w-full max-w-md rounded-2xl border border-canvas-border bg-canvas-panel shadow-pop overflow-hidden animate-scale-in"
            ref="searchDialogRef" role="dialog"
            aria-modal="true"
            aria-label="キャンバス検索・ボード設定"
          >
            <div class="px-4 py-3 border-b border-canvas-border flex items-center justify-between">
              <h2 class="text-sm font-bold text-ink flex items-center gap-2">
                <Search class="w-4 h-4 text-brand" />
                <span>キャンバス内検索・ボード設定</span>
              </h2>
              <button
                type="button"
                class="p-1.5 rounded-lg text-ink-muted hover:text-ink hover:bg-canvas-hover transition-colors"
                aria-label="閉じる"
                @click="isSearchModalOpen = false"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <div class="p-4 space-y-4 max-h-[82dvh] overflow-y-auto">
              <!-- キャンバス内検索・タグフィルター -->
              <div class="space-y-2">
                <p class="text-xs font-bold text-ink">キャンバス上の資料を絞り込み</p>
                <SearchFilterBar />
              </div>

              <!-- ボードタイトル変更 -->
              <div class="pt-3 border-t border-canvas-border space-y-2">
                <p class="text-xs font-bold text-ink">ボード名の変更</p>
                <form
                  class="flex items-center gap-2"
                  @submit.prevent="saveTitle(); isSearchModalOpen = false"
                >
                  <input
                    v-model="editableTitle"
                    type="text"
                    placeholder="ボード名を入力..."
                    class="flex-1 bg-canvas-bg border border-canvas-border-strong rounded-xl px-3 py-2 text-xs font-medium text-ink focus:outline-none focus:border-brand"
                    aria-label="ボード名"
                  >
                  <button
                    type="submit"
                    class="px-3.5 py-2 rounded-xl bg-brand text-brand-fg hover:bg-brand-hover text-xs font-bold transition-colors shrink-0 whitespace-nowrap"
                  >
                    保存
                  </button>
                </form>
              </div>
            </div>
          </div>
        </div>
      </Teleport>

      <AIInsightDrawer
        :item="boardStore.activeItem"
        :is-open="isInsightOpen"
        @close="isInsightOpen = false"
        @select-tag="handleTagFilter"
      />

      <PixivImportModal
        :is-open="isPixivModalOpen"
        :board-id="boardId"
        @close="isPixivModalOpen = false"
        @imported="handleFitView"
      />

      <InstagramImportModal
        :is-open="isInstagramModalOpen"
        :board-id="boardId"
        @close="isInstagramModalOpen = false"
        @imported="handleFitView"
      />

      <CanvasSaveModal
        :is-open="isSaveModalOpen"
        :board-id="boardPendingDelete?.id ?? boardId"
        :board="boardPendingDelete ? inactiveDeleteBoard : null"
        :before-board-delete="!!boardPendingDelete"
        @close="isSaveModalOpen = false"
      />

      <QuickLookModal />
    </main>
  </div>
</template>
