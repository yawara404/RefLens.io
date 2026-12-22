<script setup lang="ts">
import { setReferenceDragPreview } from '~/utils/dragPreview'
import { ref, onMounted, computed, watch, onBeforeUnmount, nextTick } from 'vue'
import {
  Home,
  Plus,
  Instagram,
  Compass,
  Layers,
  Bookmark,
  Check,
  Search,
  LayoutGrid,
  List,
  ExternalLink,
  Globe,
  Upload,
  ArrowUpDown,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  FolderOpen,
  ScanEye,
  Tags,
  Hash,
  Palette,
  RotateCcw,
  X,
  Loader2,
  Tag,
  Trash2,
  FolderInput,
  CheckSquare2,
} from 'lucide-vue-next'
import AppHeader from '~/components/ui/AppHeader.vue'
import MobileNavLinks from '~/components/ui/MobileNavLinks.vue'
import QuickLookModal from '~/components/browser/QuickLookModal.vue'
import BookmarkActionsMenu from '~/components/ui/BookmarkActionsMenu.vue'
import FolderActionsMenu from '~/components/ui/FolderActionsMenu.vue'
import FolderSelectDropdown from '~/components/ui/FolderSelectDropdown.vue'
import LandingHero from '~/components/landing/LandingHero.vue'
import type { BookmarkItem, FolderItem } from '~/types'
import { useSearchSuggest } from '~/composables/useSearchSuggest'
import { useBoardStore } from '~/stores/boardStore'
import { useAuthStore } from '~/stores/authStore'
import { useMediaUrl } from '~/composables/useMediaUrl'
import { useToast } from '~/composables/useToast'
import { useImageProcessor } from '~/composables/useImageProcessor'
import { useMobileNav } from '~/composables/useMobileNav'
import { useRequireAuth } from '~/composables/useRequireAuth'
import { useSeo } from '~/composables/useSeo'
import {
  BOOKMARK_SORT_OPTIONS as SORT_OPTIONS,
  bookmarkMinColorDistance,
  buildBookmarkCorpus,
  sortBookmarks,
  topAiTags,
  type BookmarkSortOrder as SortOrder,
} from '~/utils/bookmarks'
import { HOME_DESCRIPTION, HOME_TITLE, publicSiteUrl, SITE_NAME, SITE_NAME_JA, SITE_URL } from '~/utils/siteSeo'
import { folderColorByName, formatFolderLabel } from '~/utils/folders'

useSeo({
  title: HOME_TITLE,
  description: HOME_DESCRIPTION,
  path: '/',
})

useHead({
  script: [{
    type: 'application/ld+json',
    innerHTML: JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'WebApplication',
      name: SITE_NAME,
      alternateName: SITE_NAME_JA,
      url: SITE_URL,
      description: HOME_DESCRIPTION,
      applicationCategory: 'DesignApplication',
      operatingSystem: 'Web',
      inLanguage: 'ja',
      isAccessibleForFree: true,
      image: publicSiteUrl('card-v3.png'),
      offers: {
        '@type': 'Offer',
        price: '0',
        priceCurrency: 'JPY',
      },
    }),
  }],
})

const boardStore = useBoardStore()
const auth = useAuthStore()
const toast = useToast()
const { resolveMediaUrl } = useMediaUrl()
const { copyToClipboard, extractImagesFromDataTransfer } = useImageProcessor()
const { isOpen: isMobileSidebarOpen } = useMobileNav()
const route = useRoute()

// ログイン状態とデモ表示はマウント後に反映して、SSRの初回描画と揃える。
const isMounted = ref(false)
const isAuthenticated = computed(() => isMounted.value && auth.isAuthenticated)
const isDemoMode = computed(() => isMounted.value && (route.query.demo === '1' || route.query.demo === 'true'))
const showLandingHero = computed(() => route.query.top === '1' || (!isAuthenticated.value && !isDemoMode.value))

onMounted(() => {
  isMounted.value = true
})

async function openManager() {
  isMobileSidebarOpen.value = false
  if (showLandingHero.value) {
    await navigateTo({ path: '/', query: { ...route.query, top: undefined, demo: isAuthenticated.value ? undefined : '1' } })
  }
  cardViewRef.value?.scrollTo({ top: 0 })
}

async function openLibrary() {
  selectedFolder.value = null
  await switchSection('library')
  await nextTick()
  const target = isAuthenticated.value ? cardViewRef.value : document.getElementById('manager-demo-title')
  target?.focus({ preventScroll: true })
}

async function exitDemoMode() {
  isMobileSidebarOpen.value = false
  await navigateTo({ path: '/', query: { ...route.query, demo: undefined } }, { replace: true })
  await nextTick()
  cardViewRef.value?.scrollTo({ top: 0 })
  document.getElementById('landing-demo-button')?.focus({ preventScroll: true })
}

function triggerAuthDialog() {
  window.dispatchEvent(new Event('reflens:auth-switch'))
}

/** ログイン専用アクションのガード（通知とダイアログ起動は共通 composable） */
const requireAuth = useRequireAuth()

/**
 * Manager の 3 構成ナビゲーション:
 * - home: ホーム（ブックマークフォルダダッシュボード）
 * - search: 検索（スマート総合検索）
 * - library: ライブラリ（ブックマーク一覧）
 */
type ManagerSection = 'home' | 'search' | 'library'
const activeSection = ref<ManagerSection>('home')

const inputDropUrl = ref('')
const stashTargetFolder = ref<string>('All References')
const dragOverFolderTarget = ref<string | null>(null)
const isDropping = ref(false)
const isDraggingFiles = ref(false)
const fileInputRef = ref<HTMLInputElement | null>(null)
const cardViewRef = ref<HTMLElement | null>(null)
const smartSearchInputRef = ref<HTMLInputElement | null>(null)
const searchContainerRef = ref<HTMLElement | null>(null)
const isSuggestOpen = ref(false)

const searchQuery = ref('')
const {
  isPredicting,
  suggestions: predictedSuggestions,
  libraryTags: predictedLibraryTags,
  ollamaAIMatches,
  ollamaAIMatchedIds,
  ollamaAIIntent,
  predictionSource,
  queueQuery: queueSearchSuggest,
  clearSuggestions: clearSearchSuggest,
} = useSearchSuggest()

const isSemanticExpansionEnabled = ref(true)

const SUGGEST_RECOMMENDED_KEYWORDS = [
  { label: '女の子', code: '01', hint: '人物・キャラクター' },
  { label: '水着', code: '02', hint: '衣装・サマー' },
  { label: '漫画', code: '03', hint: 'コマ割り・モノクロ' },
  { label: 'サイバーパンク', code: '04', hint: 'ネオン・SF構図' },
  { label: '風景', code: '05', hint: '背景・空・環境光' },
  { label: '猫', code: '06', hint: '動物・モチーフ' },
  { label: '設定画', code: '07', hint: '三面図・デザイン画' },
  { label: '初音ミク', code: '08', hint: 'キャラクター作品' },
]

function selectSuggestItem(val: string) {
  searchQuery.value = val
  isSuggestOpen.value = false
}

function handleSearchInputFocus() {
  isSuggestOpen.value = true
}

function handleSearchInput(e: Event) {
  isSuggestOpen.value = true
}

function closeSearchSuggest() {
  isSuggestOpen.value = false
}

watch(searchQuery, (newVal) => {
  if (activeSection.value === 'search') {
    queueSearchSuggest(newVal)
  } else {
    clearSearchSuggest()
  }
})
const selectedSource = ref<'all' | 'pixiv' | 'instagram' | 'web_bookmark' | 'local_upload'>('all')
const selectedFolder = ref<string | null>(null)
/** グリッド / リスト表示は再読み込みしても保つ（毎回グリッドに戻るストレスを無くす） */
const VIEW_MODE_KEY = 'reflens-library-view-mode'

function restoreViewMode(): 'grid' | 'list' {
  if (typeof window === 'undefined') return 'grid'
  try {
    return window.localStorage.getItem(VIEW_MODE_KEY) === 'list' ? 'list' : 'grid'
  } catch {
    return 'grid'
  }
}

const viewMode = ref<'grid' | 'list'>(restoreViewMode())

/** ライブラリの複数選択（チェックボックス / Ctrl・⌘クリック / Shift+クリック） */
const selectedBookmarkIds = ref<Set<string>>(new Set())
const selectionAnchorId = ref<string | null>(null)
const isSelectionMode = ref(false)
const isBulkBusy = ref(false)
const isBulkDeleteConfirming = ref(false)
const bulkMoveTarget = ref('')

const selectedBookmarkCount = computed(() => selectedBookmarkIds.value.size)
const selectedBookmarkIdList = computed(() => [...selectedBookmarkIds.value])
const allVisibleSelected = computed(
  () =>
    visibleBookmarks.value.length > 0 &&
    visibleBookmarks.value.every(b => selectedBookmarkIds.value.has(b.id)),
)

const showNewFolder = ref(false)
const newFolderName = ref('')
const newFolderColor = ref('#6366f1')
const folderQuery = ref('')
const libraryFolderQuery = ref('')
const libraryFolderScrollRef = ref<HTMLElement | null>(null)
const isFolderPickerOpen = ref(false)
const folderPickerSearchInputRef = ref<HTMLInputElement | null>(null)
const libraryFolderMenuRef = ref<HTMLElement | null>(null)
const selectedFolderColorFilter = ref<string | null>(null)

function toggleFolderPicker() {
  isFolderPickerOpen.value = !isFolderPickerOpen.value
  if (isFolderPickerOpen.value) {
    libraryFolderQuery.value = ''
    nextTick(() => {
      folderPickerSearchInputRef.value?.focus()
    })
  }
}

function handleFolderPickerClickOutside(e: MouseEvent) {
  if (libraryFolderMenuRef.value && !libraryFolderMenuRef.value.contains(e.target as Node)) {
    isFolderPickerOpen.value = false
  }
}

watch(isFolderPickerOpen, (open) => {
  if (open) {
    document.addEventListener('click', handleFolderPickerClickOutside)
  } else {
    document.removeEventListener('click', handleFolderPickerClickOutside)
  }
})

onBeforeUnmount(() => {
  document.removeEventListener('click', handleFolderPickerClickOutside)
})

const FOLDER_COLORS = [
  { hex: '#6366f1', label: 'インディゴ' },
  { hex: '#3b82f6', label: 'ブルー' },
  { hex: '#06b6d4', label: 'シアン' },
  { hex: '#10b981', label: 'エメラルド' },
  { hex: '#84cc16', label: 'ライム' },
  { hex: '#f59e0b', label: 'アンバー' },
  { hex: '#f97316', label: 'オレンジ' },
  { hex: '#ef4444', label: 'レッド' },
  { hex: '#ec4899', label: 'ピンク' },
  { hex: '#a855f7', label: 'パープル' },
] as const

const COLOR_SEARCH_PRESETS = [
  { hex: '#ef4444', label: 'レッド' },
  { hex: '#f97316', label: 'オレンジ' },
  { hex: '#eab308', label: 'イエロー' },
  { hex: '#10b981', label: 'グリーン' },
  { hex: '#06b6d4', label: 'シアン' },
  { hex: '#3b82f6', label: 'ブルー' },
  { hex: '#6366f1', label: 'インディゴ' },
  { hex: '#a855f7', label: 'パープル' },
  { hex: '#ec4899', label: 'ピンク' },
  { hex: '#f8fafc', label: 'ホワイト・明色' },
  { hex: '#1e293b', label: 'ダーク・暗色' },
] as const

const selectedColor = ref<string | null>(null)
const colorMode = ref<'sort' | 'filter'>('sort')
const COLOR_FILTER_THRESHOLD = 145

const sortOrder = ref<SortOrder>('newest')

type FolderSortOrder =
  | 'custom'
  | 'name_asc'
  | 'name_desc'
  | 'count_desc'
  | 'count_asc'
  | 'newest'
  | 'color'

const FOLDER_SORT_OPTIONS: { id: FolderSortOrder; label: string }[] = [
  { id: 'custom', label: 'カスタム順' },
  { id: 'name_asc', label: '名前順 (昇順)' },
  { id: 'name_desc', label: '名前順 (降順)' },
  { id: 'count_desc', label: '資料が多い順' },
  { id: 'count_asc', label: '資料が少ない順' },
  { id: 'newest', label: '最近追加順' },
  { id: 'color', label: 'カラー順' },
]

const FOLDER_SORT_KEY = 'reflens-folder-sort-order'
const folderSortOrder = ref<FolderSortOrder>('custom')

const FOLDER_ORDER_KEY = 'reflens-folder-order'
const folderOrder = ref<string[]>([])

const draggingFolder = ref<string | null>(null)
const dragOverFolder = ref<string | null>(null)

const SOURCE_VIEWS = [
  { id: 'all', label: 'すべて', icon: Layers },
  { id: 'pixiv', label: 'pixiv', icon: Compass },
  { id: 'instagram', label: 'Instagram', icon: Instagram },
  { id: 'web_bookmark', label: 'Web', icon: Globe },
  { id: 'local_upload', label: 'ローカル', icon: Upload },
] as const

/** 全ブックマークから頻出AIタグを抽出（スマート総合検索用） */
const popularAiTags = computed(() => topAiTags(boardStore.bookmarks, 14))

/** 検索クエリに合致するライブラリ内AIタグ（サジェスト用） */
const matchingPopularTags = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return popularAiTags.value
  return popularAiTags.value.filter(item => item.tag.toLowerCase().includes(q))
})

const filteredBookmarks = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()

  return boardStore.bookmarks.filter(b => {
    if (selectedSource.value !== 'all' && b.source_type !== selectedSource.value) return false
    if (selectedFolder.value && b.folder_name !== selectedFolder.value) return false

    // 検索タブでカラー絞り込みモード（filter）が有効な場合は近似色のみ抽出
    if (activeSection.value === 'search' && selectedColor.value && colorMode.value === 'filter') {
      if (bookmarkMinColorDistance(b, selectedColor.value, boardStore.folders) > COLOR_FILTER_THRESHOLD) {
        return false
      }
    }

    // ライブラリ表示時は検索クエリを適用しない（検索タブと役割を明確に分離）
    if (activeSection.value !== 'search' || !q) return true

    const corpus = buildBookmarkCorpus(b)

    // 入力キーワードの直接マッチ
    if (corpus.includes(q)) return true

    // Ollama AI 視覚画像認識マッチ（タグの有無に関係なく被写体・画像特徴から自動抽出）
    if (ollamaAIMatchedIds.value.includes(b.id)) return true

    // AI予測タグによる展開マッチ（「女の子」検索で「1girl」「girl」「少女」等もヒットさせる）
    if (isSemanticExpansionEnabled.value && predictedSuggestions.value.length > 0) {
      for (const sug of predictedSuggestions.value) {
        const sLower = sug.toLowerCase()
        if (sLower && corpus.includes(sLower)) {
          return true
        }
      }
    }

    return false
  })
})

function getOllamaAIMatch(bookmarkId: string) {
  return ollamaAIMatches.value.find(m => m.id === bookmarkId)
}

function resolveThumbnail(path?: string) {
  return resolveMediaUrl(path)
}

const visibleBookmarks = computed(() =>
  sortBookmarks(filteredBookmarks.value, sortOrder.value, {
    folders: boardStore.folders,
    // 検索画面でターゲットカラーが選択されている場合は、指定色に近い順を最優先
    targetColor: activeSection.value === 'search' ? selectedColor.value : null,
  }),
)

/** ホーム下部に出す最近追加した資料（最新6件） */
const recentBookmarks = computed(() => {
  const addedAt = (b: BookmarkItem) => (b.created_at ? Date.parse(b.created_at) : 0)
  return [...boardStore.bookmarks].sort((a, b) => addedAt(b) - addedAt(a)).slice(0, 6)
})

function sortFolderList(list: FolderItem[], sortMode: FolderSortOrder): FolderItem[] {
  const fixed = list.filter(f => !f.id)
  const custom = list.filter(f => !!f.id)

  const rank = (name: string) => {
    const index = folderOrder.value.indexOf(name)
    return index === -1 ? Number.MAX_SAFE_INTEGER : index
  }

  const latestBookmarkTime = (folder: FolderItem) => {
    const bms = getFolderBookmarks(folder)
    if (!bms.length) return 0
    return Math.max(...bms.map(b => (b.created_at ? Date.parse(b.created_at) : 0)))
  }

  custom.sort((a, b) => {
    if (sortMode === 'custom') {
      return rank(a.name) - rank(b.name) || a.name.localeCompare(b.name, 'ja')
    }
    if (sortMode === 'name_asc') {
      return a.name.localeCompare(b.name, 'ja')
    }
    if (sortMode === 'name_desc') {
      return b.name.localeCompare(a.name, 'ja')
    }
    if (sortMode === 'count_desc') {
      const diff = getFolderBookmarks(b).length - getFolderBookmarks(a).length
      return diff !== 0 ? diff : a.name.localeCompare(b.name, 'ja')
    }
    if (sortMode === 'count_asc') {
      const diff = getFolderBookmarks(a).length - getFolderBookmarks(b).length
      return diff !== 0 ? diff : a.name.localeCompare(b.name, 'ja')
    }
    if (sortMode === 'newest') {
      const diff = latestBookmarkTime(b) - latestBookmarkTime(a)
      return diff !== 0 ? diff : a.name.localeCompare(b.name, 'ja')
    }
    if (sortMode === 'color') {
      const colA = (a.color || '#6366f1').toLowerCase()
      const colB = (b.color || '#6366f1').toLowerCase()
      if (colA !== colB) return colA.localeCompare(colB)
      return a.name.localeCompare(b.name, 'ja')
    }
    return 0
  })

  return [...fixed, ...custom]
}

const visibleFolders = computed<FolderItem[]>(() => {
  const q = folderQuery.value.toLowerCase().trim()
  const list = boardStore.folders.filter(f => {
    // 0件の組み込み英語フォルダ（!f.id）はノイズになるため除外（All References とカスタムフォルダは常に表示）
    if (!f.id && f.name !== 'All References' && getFolderBookmarks(f).length === 0 && selectedFolder.value !== f.name) {
      return false
    }
    if (
      activeSection.value === 'home' &&
      selectedFolderColorFilter.value &&
      f.name !== 'All References' &&
      (f.color || '#6366f1').toLowerCase() !== selectedFolderColorFilter.value.toLowerCase()
    ) {
      return false
    }
    if (!q) return true
    const label = f.name === 'All References' ? 'すべての資料 all references' : f.name
    return label.toLowerCase().includes(q)
  })

  return sortFolderList(list, folderSortOrder.value)
})

/** ライブラリ用のフォルダ一覧（libraryFolderQuery でリアルタイム絞り込み） */
const libraryVisibleFolders = computed<FolderItem[]>(() => {
  const q = libraryFolderQuery.value.toLowerCase().trim()
  const list = boardStore.folders.filter(f => {
    // 0件の組み込み英語フォルダ（!f.id）はノイズになるため除外（All References とカスタムフォルダは常に表示）
    if (!f.id && f.name !== 'All References' && getFolderBookmarks(f).length === 0 && selectedFolder.value !== f.name) {
      return false
    }
    if (!q) return true
    const label = f.name === 'All References' ? 'すべての資料 all references' : f.name
    return label.toLowerCase().includes(q)
  })

  return sortFolderList(list, folderSortOrder.value)
})

function selectFirstMatchingLibraryFolder() {
  const matches = libraryVisibleFolders.value
  if (!matches.length) return
  const first = matches.find(f => f.name !== 'All References') || matches[0]
  if (first.name === 'All References') {
    selectedFolder.value = null
  } else {
    selectedFolder.value = first.name
  }
  isFolderPickerOpen.value = false
}

function scrollLibraryFolders(delta: number) {
  if (libraryFolderScrollRef.value) {
    libraryFolderScrollRef.value.scrollBy({ left: delta, behavior: 'smooth' })
  }
}

/** 現在フォルダに設定されているカラー一覧（ホームのカラーフィルタ用） */
const activeFolderColors = computed(() => {
  const map = new Map<string, number>()
  for (const f of boardStore.folders) {
    if (f.name === 'All References') continue
    if (!f.id && getFolderBookmarks(f).length === 0) continue
    const c = (f.color || '#6366f1').toLowerCase()
    map.set(c, (map.get(c) || 0) + 1)
  }
  return [...map.entries()].map(([color, count]) => ({ color, count }))
})

/** 各フォルダに属するブックマーク一覧（ダッシュボードのサムネイル・件数表示用） */
function getFolderBookmarks(folder: FolderItem): BookmarkItem[] {
  if (folder.name === 'All References') return boardStore.bookmarks
  return boardStore.bookmarks.filter(b => b.folder_name === folder.name)
}

function getFolderPreviewThumbs(folder: FolderItem): string[] {
  return getFolderBookmarks(folder)
    .slice(0, 4)
    .map(b => resolveThumbnail(b.file_path))
    .filter(Boolean)
}

function isCustomFolder(folder: FolderItem) {
  return !!folder.id
}

/** サイドナビの 3 セクション切り替え */
async function switchSection(section: ManagerSection) {
  activeSection.value = section
  if (section === 'library') {
    selectedSource.value = 'all'
  }
  await openManager()
  if (section === 'search') {
    await nextTick()
    smartSearchInputRef.value?.focus()
  }
}

/** フォルダを選択してライブラリ（ブックマーク一覧）を開く */
function selectFolder(folder: FolderItem) {
  selectedFolder.value = folder.name === 'All References' ? null : folder.name
  selectedSource.value = 'all'
  activeSection.value = 'library'
  openManager()
}

function resetFilters() {
  selectedFolder.value = null
  selectedSource.value = 'all'
  searchQuery.value = ''
  selectedColor.value = null
  sortOrder.value = 'newest'
  clearSearchSuggest()
  cardViewRef.value?.scrollTo({ top: 0 })
}

function toggleTagSearch(tag: string) {
  searchQuery.value = searchQuery.value.trim() === tag ? '' : tag
}

function toggleColorSearch(hex: string) {
  if (selectedColor.value?.toLowerCase() === hex.toLowerCase()) {
    selectedColor.value = null
  } else {
    selectedColor.value = hex
  }
}

const hasActiveSearchFilters = computed(
  () =>
    selectedFolder.value !== null ||
    selectedSource.value !== 'all' ||
    !!searchQuery.value.trim() ||
    selectedColor.value !== null ||
    sortOrder.value !== 'newest'
)

function chipStyle(color?: string) {
  const hex = (color || '').replace('#', '')
  if (!/^[0-9a-f]{6}$/i.test(hex)) return { backgroundColor: 'var(--surface-hover)' }

  const r = parseInt(hex.slice(0, 2), 16)
  const g = parseInt(hex.slice(2, 4), 16)
  const b = parseInt(hex.slice(4, 6), 16)
  return { backgroundColor: `rgba(${r}, ${g}, ${b}, 0.16)` }
}

function persistFolderOrder() {
  try {
    window.localStorage.setItem(FOLDER_ORDER_KEY, JSON.stringify(folderOrder.value))
  } catch {
    /* localStorage が使えない環境ではその場の並びだけ反映する */
  }
}

function restoreFolderOrder() {
  try {
    const raw = window.localStorage.getItem(FOLDER_ORDER_KEY)
    const parsed = raw ? JSON.parse(raw) : null
    if (Array.isArray(parsed)) {
      folderOrder.value = parsed.filter((name): name is string => typeof name === 'string')
    }
  } catch {
    /* 壊れた値は無視して既定順のまま表示する */
  }
}

function persistFolderSortOrder() {
  try {
    window.localStorage.setItem(FOLDER_SORT_KEY, folderSortOrder.value)
  } catch {
    /* localStorage が使えない環境ではその場の並びだけ反映する */
  }
}

function restoreFolderSortOrder() {
  try {
    const raw = window.localStorage.getItem(FOLDER_SORT_KEY) as FolderSortOrder | null
    if (raw && FOLDER_SORT_OPTIONS.some(o => o.id === raw)) {
      folderSortOrder.value = raw
    }
  } catch {
    /* 壊れた値は無視して既定（custom）のまま表示する */
  }
}

watch(folderSortOrder, () => {
  persistFolderSortOrder()
})

watch(viewMode, (mode) => {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(VIEW_MODE_KEY, mode)
  } catch {
    /* localStorage が使えない環境ではその場の表示だけ切り替える */
  }
})

function resetFolderDrag() {
  draggingFolder.value = null
  dragOverFolder.value = null
}

function onFolderDragStart(folder: FolderItem, event: DragEvent) {
  if (!isCustomFolder(folder)) {
    event.preventDefault()
    return
  }

  draggingFolder.value = folder.name
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', folder.name)
  }
}

function onFolderDragOver(folder: FolderItem, event: DragEvent) {
  if (!draggingFolder.value || !isCustomFolder(folder) || draggingFolder.value === folder.name) return
  event.preventDefault()
  dragOverFolder.value = folder.name
}

function onFolderDragLeave(folder: FolderItem) {
  if (dragOverFolder.value === folder.name) dragOverFolder.value = null
}

function onFolderDrop(target: FolderItem) {
  const source = draggingFolder.value
  resetFolderDrag()
  if (!source || source === target.name || !isCustomFolder(target)) return

  // 手動で並び替えたときは、カスタム順に切り替えて反映する
  if (folderSortOrder.value !== 'custom') {
    folderSortOrder.value = 'custom'
  }

  // カスタムコレクションの現在の並び（保存済み順 → 未保存分は名前順）を作り、
  // ドラッグ元をドロップ先の位置へ差し込む。
  const names = boardStore.folders.filter(f => !!f.id).map(f => f.name)
  const order = [
    ...folderOrder.value.filter(name => names.includes(name)),
    ...names.filter(name => !folderOrder.value.includes(name)),
  ]

  const from = order.indexOf(source)
  const to = order.indexOf(target.name)
  if (from === -1 || to === -1) return

  order.splice(to, 0, ...order.splice(from, 1))
  folderOrder.value = order
  persistFolderOrder()
}

function moveFolderByKey(folder: FolderItem, delta: -1 | 1) {
  if (!isCustomFolder(folder)) return
  if (folderSortOrder.value !== 'custom') {
    folderSortOrder.value = 'custom'
  }
  const names = boardStore.folders.filter(f => !!f.id).map(f => f.name)
  const order = [
    ...folderOrder.value.filter(name => names.includes(name)),
    ...names.filter(name => !folderOrder.value.includes(name)),
  ]
  const from = order.indexOf(folder.name)
  const to = from + delta
  if (from === -1 || to < 0 || to >= order.length) return
  order.splice(to, 0, ...order.splice(from, 1))
  folderOrder.value = order
  persistFolderOrder()
}

async function handleRenameFolder(folder: FolderItem, name: string) {
  if (!requireAuth('フォルダ名の変更')) return
  if (!folder.id) return
  await boardStore.renameFolder(folder.id, name)
}

async function handleUpdateFolderColor(folder: FolderItem, color: string) {
  if (!requireAuth('フォルダカラーの変更')) return
  if (!folder.id) return
  await boardStore.updateFolderColor(folder.id, color)
}

async function handleDeleteFolder(folder: FolderItem) {
  if (!requireAuth('フォルダの削除')) return
  if (!folder.id) return
  await boardStore.deleteFolder(folder.id)
}

function onBookmarkDragStart(e: DragEvent, b: BookmarkItem) {
  if (!e.dataTransfer) return
  e.dataTransfer.effectAllowed = 'copyMove'
  e.dataTransfer.setData('application/reflens-bookmark-id', b.id)
  e.dataTransfer.setData('text/plain', b.title)
  if (b.file_path) {
    e.dataTransfer.setData('text/uri-list', resolveThumbnail(b.file_path))
  }
  setReferenceDragPreview(e)
}

function onFolderBookmarkDragOver(folder: FolderItem, event: DragEvent) {
  if (draggingFolder.value) {
    onFolderDragOver(folder, event)
    return
  }
  event.preventDefault()
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
  dragOverFolderTarget.value = folder.name
}

function onFolderBookmarkDragLeave(folder: FolderItem) {
  if (dragOverFolderTarget.value === folder.name) {
    dragOverFolderTarget.value = null
  }
}

async function onFolderBookmarkDrop(folder: FolderItem, event: DragEvent) {
  if (draggingFolder.value) {
    onFolderDrop(folder)
    return
  }
  event.preventDefault()
  dragOverFolderTarget.value = null
  const bookmarkId = event.dataTransfer?.getData('application/reflens-bookmark-id')
  if (!bookmarkId) return

  const ids = (selectedBookmarkIds.value.has(bookmarkId) && selectedBookmarkIds.value.size > 1)
    ? selectedBookmarkIdList.value
    : [bookmarkId]

  const success = await boardStore.moveBookmarksFolder(ids, folder.name)
  if (success) {
    toast.success(`${ids.length} 件を「${formatFolderLabel(folder.name)}」に移動しました`)
    if (selectedBookmarkIds.value.has(bookmarkId)) {
      clearSelection()
    }
  }
}

async function handleDropUrl() {
  if (!requireAuth('資料の保存')) return
  const url = inputDropUrl.value.trim()
  if (!url || isDropping.value) return

  isDropping.value = true
  inputDropUrl.value = ''

  try {
    const target = stashTargetFolder.value || selectedFolder.value || 'All References'
    const res = await boardStore.addBookmark(url, target, false)
    if (res) toast.success('ライブラリに保存しました', url)
  } finally {
    isDropping.value = false
  }
}

async function handleUploadFiles(files: File[]) {
  if (!requireAuth('画像のアップロード')) return
  if (!files.length) return
  const target = stashTargetFolder.value || selectedFolder.value || undefined
  await boardStore.uploadImages(files, 150, 150, target)
}

async function onFileInputChange(e: Event) {
  const target = e.target as HTMLInputElement
  if (target.files?.length) {
    await handleUploadFiles(Array.from(target.files))
    target.value = ''
  }
}

async function onStashDrop(e: DragEvent) {
  isDraggingFiles.value = false
  if (!e.dataTransfer) return
  const files = extractImagesFromDataTransfer(e.dataTransfer)
  if (files.length) {
    await handleUploadFiles(files)
    return
  }
  const urlData = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain')
  if (urlData && /^https?:\/\//.test(urlData.trim())) {
    inputDropUrl.value = urlData.trim()
    await handleDropUrl()
  }
}

async function copyHex(hex: string) {
  if (await copyToClipboard(hex)) {
    toast.success(`カラーコード ${hex} をコピーしました`)
  } else {
    toast.error('クリップボードにコピーできませんでした')
  }
}

async function handleClickPaletteDot(hex: string) {
  if (activeSection.value === 'search') {
    toggleColorSearch(hex)
    return
  }
  await copyHex(hex)
}

async function handlePlaceOnBoard(item: BookmarkItem) {
  if (!boardStore.currentBoard) {
    const board = await boardStore.loadFirstBoard()
    if (!board) {
      toast.error('キャンバスボードがありません')
      return
    }
  }
  await boardStore.placeBookmarkOnBoard(item.id, 150, 150)
  await navigateTo(`/board/${boardStore.currentBoard!.id}`)
}

async function handleCreateFolder() {
  if (!requireAuth('フォルダの新規作成')) return
  if (!newFolderName.value.trim()) return
  const name = newFolderName.value.trim()
  const color = newFolderColor.value || '#6366f1'
  newFolderName.value = ''
  showNewFolder.value = false
  await boardStore.createFolder(name, color)
  selectedFolder.value = name
}

async function handleMoveBookmark(item: BookmarkItem, folderName: string) {
  if (!requireAuth('資料の移動')) return
  const moved = await boardStore.moveBookmarkFolder(item.id, folderName)
  if (moved) toast.success('フォルダを変更しました', folderName)
}

async function handleDeleteBookmark(item: BookmarkItem) {
  if (!requireAuth('資料の削除')) return
  const deleted = await boardStore.deleteBookmark(item.id)
  if (deleted) toast.success('ライブラリから削除しました', item.title)
}

/* ------------------------------------------------------------------ *
 * ライブラリの複数選択
 * ------------------------------------------------------------------ */

function isBookmarkSelected(id: string) {
  return selectedBookmarkIds.value.has(id)
}

function commitSelection(ids: Iterable<string>) {
  selectedBookmarkIds.value = new Set(ids)
  if (!selectedBookmarkIds.value.size) {
    selectionAnchorId.value = null
    isSelectionMode.value = false
    isBulkDeleteConfirming.value = false
  }
}

function clearSelection() {
  commitSelection([])
  bulkMoveTarget.value = ''
}

function toggleSelectionMode() {
  if (isSelectionMode.value) {
    clearSelection()
    return
  }
  isSelectionMode.value = true
}

function toggleBookmarkSelection(item: BookmarkItem) {
  const next = new Set(selectedBookmarkIds.value)
  if (next.has(item.id)) {
    next.delete(item.id)
    if (selectionAnchorId.value === item.id) selectionAnchorId.value = null
  } else {
    next.add(item.id)
    selectionAnchorId.value = item.id
    isSelectionMode.value = true
  }
  isBulkDeleteConfirming.value = false
  commitSelection(next)
}

function selectBookmarkRange(targetId: string) {
  const ids = visibleBookmarks.value.map(b => b.id)
  const from = ids.indexOf(selectionAnchorId.value || targetId)
  const to = ids.indexOf(targetId)
  if (from === -1 || to === -1) {
    const item = visibleBookmarks.value.find(b => b.id === targetId)
    if (item) toggleBookmarkSelection(item)
    return
  }

  const next = new Set(selectedBookmarkIds.value)
  const start = Math.min(from, to)
  const end = Math.max(from, to)
  for (let i = start; i <= end; i++) next.add(ids[i])
  if (!selectionAnchorId.value) selectionAnchorId.value = targetId
  isSelectionMode.value = true
  isBulkDeleteConfirming.value = false
  commitSelection(next)
}

/** カードの通常クリック（選択モード中は選択、修飾キー付きなら複数選択） */
function handleBookmarkActivate(item: BookmarkItem, event: MouseEvent | KeyboardEvent) {
  if (activeSection.value !== 'library') {
    boardStore.openQuickLook(item)
    return
  }

  const isAdditive = event.shiftKey || event.metaKey || event.ctrlKey
  if (isSelectionMode.value || isAdditive) {
    if (event.shiftKey) selectBookmarkRange(item.id)
    else toggleBookmarkSelection(item)
    return
  }

  boardStore.openQuickLook(item)
}

function selectAllVisibleBookmarks() {
  if (allVisibleSelected.value) {
    clearSelection()
    return
  }
  selectedBookmarkIds.value = new Set(visibleBookmarks.value.map(b => b.id))
  selectionAnchorId.value = visibleBookmarks.value[0]?.id ?? null
  isSelectionMode.value = true
  isBulkDeleteConfirming.value = false
}

async function handleBulkMove() {
  const folderName = bulkMoveTarget.value
  if (!folderName) return
  if (!requireAuth('資料の移動')) return

  const ids = selectedBookmarkIdList.value
  if (!ids.length) return
  isBulkBusy.value = true
  try {
    const moved = await boardStore.moveBookmarksFolder(ids, folderName)
    if (moved) {
      toast.success(`${ids.length} 件のフォルダを変更しました`, formatFolderLabel(folderName))
      clearSelection()
    }
  } finally {
    isBulkBusy.value = false
    bulkMoveTarget.value = ''
  }
}

async function handleBulkPlaceOnBoard() {
  if (!requireAuth('キャンバスへの配置')) return

  const ids = selectedBookmarkIdList.value
  if (!ids.length) return
  isBulkBusy.value = true
  try {
    if (!boardStore.currentBoard) {
      const board = await boardStore.loadFirstBoard()
      if (!board) {
        toast.error('キャンバスボードがありません')
        return
      }
    }
    const boardId = boardStore.currentBoard?.id
    for (const id of ids) {
      await boardStore.placeBookmarkOnBoard(id)
    }
    if (boardId) {
      toast.success(`${ids.length} 件をキャンバスに配置しました`)
      await navigateTo(`/board/${boardId}`)
    }
  } finally {
    isBulkBusy.value = false
  }
}

async function handleBulkDelete() {
  if (!requireAuth('資料の削除')) return

  const ids = selectedBookmarkIdList.value
  if (!ids.length) return
  isBulkBusy.value = true
  try {
    const deleted = await boardStore.deleteBookmarks(ids)
    if (deleted) {
      toast.success(`${ids.length} 件の資料を削除しました`)
      clearSelection()
    }
  } finally {
    isBulkBusy.value = false
    isBulkDeleteConfirming.value = false
  }
}

/** 選択中の資料がフィルタで非表示になったら選択から外す */
watch(visibleBookmarks, (list) => {
  if (!selectedBookmarkIds.value.size) return
  const visibleIds = new Set(list.map(b => b.id))
  const next = [...selectedBookmarkIds.value].filter(id => visibleIds.has(id))
  if (next.length !== selectedBookmarkIds.value.size) commitSelection(next)
})

watch(activeSection, (section) => {
  if (section !== 'library') clearSelection()
})

const refreshingLibrary = ref(false)

async function refreshLibrary() {
  if (refreshingLibrary.value) return
  refreshingLibrary.value = true
  try {
    await Promise.all([boardStore.fetchBookmarks(), boardStore.fetchFolders()])
  } finally {
    refreshingLibrary.value = false
  }
}

function onDocumentClickForSuggest(e: MouseEvent) {
  if (searchContainerRef.value && !searchContainerRef.value.contains(e.target as Node)) {
    isSuggestOpen.value = false
  }
}

function onGlobalKeyDown(e: KeyboardEvent) {
  if (showLandingHero.value) return
  const isInput = (e.target as HTMLElement)?.matches('input, textarea, select, [contenteditable="true"]')
  if (e.key === 'Escape' && selectedBookmarkIds.value.size > 0) {
    clearSelection()
    return
  }
  if (!isInput && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'a' && activeSection.value === 'library') {
    e.preventDefault()
    selectAllVisibleBookmarks()
  }
}

onMounted(() => {
  document.addEventListener('click', onDocumentClickForSuggest)
  document.addEventListener('keydown', onGlobalKeyDown)
  restoreFolderOrder()
  restoreFolderSortOrder()
  void refreshLibrary()
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClickForSuggest)
  document.removeEventListener('keydown', onGlobalKeyDown)
})
</script>

<template>
  <div class="h-app-screen overflow-hidden bg-canvas-bg text-ink flex flex-col antialiased">
    <AppHeader />

    <div class="flex-1 min-h-0 flex w-full mx-auto overflow-hidden" :class="{ 'max-w-[1680px]': !showLandingHero }">
      <!-- サイドナビゲーションバー: ホーム / 検索 / ライブラリ の 3 構成 + フォルダ一覧 -->
      <aside
        v-if="!showLandingHero || isMobileSidebarOpen"
        id="manager-sidebar"
        aria-label="Manager ナビゲーション"
        class="studio-sidebar shrink-0 flex-col gap-3"
        :class="[showLandingHero && 'md:!hidden', isMobileSidebarOpen
          ? 'fixed inset-x-0 top-14 bottom-0 z-40 flex w-full h-[calc(100dvh-3.5rem)] overflow-y-auto overscroll-contain bg-canvas-panel border-t border-canvas-border shadow-pop p-4 pb-safe-drawer md:static md:w-64 md:h-full md:border-t-0 md:border-r md:border-canvas-border md:bg-canvas-panel md:shadow-none md:p-3 md:overflow-hidden'
          : 'hidden md:flex md:w-64 md:h-full md:border-r md:border-canvas-border md:bg-canvas-panel md:p-3 md:overflow-hidden']"
      >
        <div class="shrink-0 space-y-2.5">
          <!-- モバイル時: ページ間ナビゲーション + サイト情報モーダル起動 -->
          <div class="md:hidden pb-3 border-b border-canvas-border">
            <MobileNavLinks :show-site-links="true" />
          </div>

          <!-- 3 構成メインメニュー: ホーム / 検索 / ライブラリ -->
          <nav class="workspace-menu space-y-0.5" aria-label="Manager メインメニュー">
            <p class="workspace-label">Manager</p>
            <button
              type="button"
              class="sidebar-nav-item"
              :class="{ 'is-active': activeSection === 'home' }"
              :aria-current="activeSection === 'home' ? 'page' : undefined"
              @click="switchSection('home')"
            >
              <span class="flex items-center gap-2.5 min-w-0">
                <Home class="w-4 h-4 shrink-0" :class="activeSection === 'home' ? 'text-brand' : 'text-ink-subtle'" />
                <span class="truncate">ホーム</span>
              </span>
            </button>

            <button
              type="button"
              class="sidebar-nav-item"
              :class="{ 'is-active': activeSection === 'search' }"
              :aria-current="activeSection === 'search' ? 'page' : undefined"
              @click="switchSection('search')"
            >
              <span class="flex items-center gap-2.5 min-w-0">
                <Search class="w-4 h-4 shrink-0" :class="activeSection === 'search' ? 'text-brand' : 'text-ink-subtle'" />
                <span class="truncate">検索</span>
              </span>
            </button>

            <button
              type="button"
              class="sidebar-nav-item"
              :class="{ 'is-active': activeSection === 'library' && selectedFolder === null }"
              :aria-current="activeSection === 'library' && selectedFolder === null ? 'page' : undefined"
              @click="selectedFolder = null; switchSection('library')"
            >
              <span class="flex items-center gap-2.5 min-w-0">
                <Bookmark class="w-4 h-4 shrink-0" :class="activeSection === 'library' && selectedFolder === null ? 'text-brand' : 'text-ink-subtle'" />
                <span class="truncate">ライブラリ</span>
              </span>
              <span
                class="text-[11px] font-mono tabular-nums px-1.5 py-0.5 rounded-md shrink-0"
                :class="activeSection === 'library' && selectedFolder === null ? 'bg-brand/10 text-brand font-bold' : 'text-ink-subtle bg-canvas-bg'"
              >
                {{ boardStore.bookmarks.length }}
              </span>
            </button>
          </nav>
        </div>

        <!-- ブックマークフォルダ一覧（クリックでそのフォルダのライブラリを開く） -->
        <div class="md:flex-1 md:min-h-0 flex flex-col pt-3 border-t border-canvas-border gap-2">
          <div class="shrink-0 flex items-center justify-between px-1.5">
            <span class="text-[11px] font-mono font-semibold uppercase tracking-[0.08em] text-ink-subtle flex items-center gap-1.5">
              <span>Folders</span>
              <span class="tabular-nums text-[10px] px-1.5 py-0.5 rounded bg-canvas-bg text-ink-muted">{{ visibleFolders.length }}</span>
            </span>
            <button
              type="button"
              class="px-2 py-1 rounded-md text-[11px] font-bold text-brand hover:bg-brand-soft transition-colors flex items-center gap-1"
              @click="requireAuth('フォルダの新規作成') && (showNewFolder = !showNewFolder)"
            >
              <Plus class="w-3.5 h-3.5" />
              <span>新規</span>
            </button>
          </div>

          <!-- フォルダ並び替えドロップダウン -->
          <div class="shrink-0 px-1">
            <div class="relative flex items-center">
              <ArrowUpDown class="absolute left-2.5 w-3 h-3 text-ink-subtle pointer-events-none" />
              <select
                v-model="folderSortOrder"
                class="w-full appearance-none bg-canvas-bg hover:bg-canvas-hover border border-canvas-border rounded-lg pl-7 pr-6 py-1.5 text-[11px] font-medium text-ink-muted hover:text-ink focus:outline-none focus:border-brand cursor-pointer transition-colors"
                aria-label="フォルダの並び順"
              >
                <option v-for="opt in FOLDER_SORT_OPTIONS" :key="opt.id" :value="opt.id">
                  {{ opt.label }}
                </option>
              </select>
              <ChevronDown class="absolute right-2 w-3 h-3 text-ink-subtle pointer-events-none" />
            </div>
          </div>

          <!-- 新規フォルダ作成フォーム -->
          <form
            v-if="showNewFolder"
            class="shrink-0 p-2.5 rounded-xl bg-canvas-bg border border-brand space-y-2.5"
            @submit.prevent="handleCreateFolder"
          >
            <input
              v-model="newFolderName"
              type="text"
              placeholder="新しいフォルダ名"
              class="w-full bg-canvas-panel border border-canvas-border-strong rounded-lg px-2.5 py-1.5 text-xs text-ink placeholder:text-ink-muted focus:outline-none focus:border-brand"
              autofocus
            >
            <div class="space-y-1.5">
              <div class="flex items-center justify-between">
                <span class="text-[10px] font-bold text-ink-muted flex items-center gap-1">
                  <Palette class="w-3 h-3 text-brand" />
                  <span>フォルダカラー</span>
                </span>
                <label class="flex items-center gap-1 text-[10px] font-mono text-ink-muted hover:text-ink cursor-pointer">
                  <input
                    v-model="newFolderColor"
                    type="color"
                    class="w-3.5 h-3.5 rounded border-0 bg-transparent p-0 cursor-pointer"
                    aria-label="カスタムフォルダカラー"
                  >
                  <span class="uppercase">{{ newFolderColor }}</span>
                </label>
              </div>
              <div class="flex flex-wrap items-center gap-1.5">
                <button
                  v-for="c in FOLDER_COLORS"
                  :key="c.hex"
                  type="button"
                  class="w-4 h-4 rounded-[4px] border transition-transform hover:scale-110"
                  :class="newFolderColor.toLowerCase() === c.hex.toLowerCase()
                    ? 'border-ink ring-2 ring-brand/40 scale-110'
                    : 'border-canvas-border'"
                  :style="{ backgroundColor: c.hex }"
                  :title="c.label"
                  :aria-label="`${c.label} を選択`"
                  @click="newFolderColor = c.hex"
                />
              </div>
            </div>
            <div class="flex justify-end gap-2">
              <button
                type="button"
                class="text-[11px] font-medium text-ink-muted hover:text-ink px-2 py-0.5"
                @click="showNewFolder = false"
              >
                キャンセル
              </button>
              <button
                type="submit"
                class="text-[11px] rounded-md bg-brand text-brand-fg font-bold px-2.5 py-1"
              >
                作成
              </button>
            </div>
          </form>

          <!-- フォルダ一覧スクロール枠 -->
          <div class="md:flex-1 md:min-h-0 md:overflow-y-auto space-y-0.5 pr-0.5">
            <div
              v-for="folder in visibleFolders"
              :key="folder.name"
              class="sidebar-folder-item group"
              :class="[
                activeSection === 'library' && ((folder.name === 'All References' && selectedFolder === null) || selectedFolder === folder.name)
                  ? 'is-active'
                  : '',
                dragOverFolder === folder.name || dragOverFolderTarget === folder.name ? 'ring-2 ring-brand bg-brand-soft' : '',
                draggingFolder === folder.name ? 'opacity-50' : '',
                isCustomFolder(folder) ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer',
              ]"
              role="button"
              tabindex="0"
              :draggable="isCustomFolder(folder)"
              :title="isCustomFolder(folder) ? (folderSortOrder === 'custom' ? `${folder.name}（ドラッグまたは Alt+↑↓ で並び替え）` : `${folder.name}（ドラッグでカスタム順へ並び替え）`) : formatFolderLabel(folder.name)"
              @click="selectFolder(folder)"
              @keydown.enter.prevent="selectFolder(folder)"
              @keydown.space.prevent="selectFolder(folder)"
              @keydown.alt.up.prevent="moveFolderByKey(folder, -1)"
              @keydown.alt.down.prevent="moveFolderByKey(folder, 1)"
              @dragstart="onFolderDragStart(folder, $event)"
              @dragover="onFolderBookmarkDragOver(folder, $event)"
              @dragleave="onFolderBookmarkDragLeave(folder)"
              @drop.prevent="onFolderBookmarkDrop(folder, $event)"
              @dragend="resetFolderDrag"
            >
              <Layers
                v-if="!isCustomFolder(folder)"
                class="w-3.5 h-3.5 shrink-0"
                :class="activeSection === 'library' && selectedFolder === null ? 'text-brand' : 'text-ink-subtle group-hover:text-ink'"
              />
              <span
                v-else
                class="w-2.5 h-2.5 rounded-[3px] shrink-0 ring-1 ring-inset ring-black/10 dark:ring-white/15"
                :style="{ backgroundColor: folder.color || '#6366f1' }"
              />

              <span
                class="flex-1 truncate text-[12.5px]"
                :class="activeSection === 'library' && ((folder.name === 'All References' && selectedFolder === null) || selectedFolder === folder.name)
                  ? 'text-brand font-bold'
                  : 'text-ink-muted group-hover:text-ink font-semibold'"
              >
                {{ formatFolderLabel(folder.name) }}
              </span>

              <span
                class="shrink-0 px-1.5 py-0.5 text-[11px] font-mono tabular-nums rounded"
                :class="activeSection === 'library' && ((folder.name === 'All References' && selectedFolder === null) || selectedFolder === folder.name)
                  ? 'text-brand font-bold'
                  : 'text-ink-subtle group-hover:text-ink-muted font-medium'"
              >
                {{ getFolderBookmarks(folder).length }}
              </span>

              <FolderActionsMenu
                v-if="isCustomFolder(folder)"
                :folder="folder"
                @rename="handleRenameFolder(folder, $event)"
                @color-change="handleUpdateFolderColor(folder, $event)"
                @delete="handleDeleteFolder(folder)"
              />
            </div>
          </div>
        </div>
      </aside>

      <!-- メインコンテンツ領域 -->
      <main
        id="main-content"
        ref="cardViewRef"
        tabindex="-1"
        class="flex-1 min-w-0 min-h-0 overflow-y-auto focus:outline-none"
        :class="!showLandingHero && 'px-3 sm:px-4 md:px-6 pt-2.5 sm:pt-4 pb-safe-main space-y-4'"
      >
        <!-- 未ログイン初期ビュー -->
        <template v-if="showLandingHero">
          <LandingHero
            :authenticated="isAuthenticated"
            @open-library="openLibrary"
            @open-auth="triggerAuthDialog"
          />
        </template>

        <!-- B. ログイン済み または 未ログインデモ体験モード -->
        <template v-else>
          <!-- デモ体験モード案内バナー (未ログイン時のみ) -->
          <section
            v-if="!isAuthenticated"
            aria-labelledby="manager-demo-title"
            class="demo-banner flex items-center gap-3 bg-brand-soft px-3 py-2 sm:px-4"
          >
            <div class="flex-1">
              <h2 id="manager-demo-title" tabindex="-1" class="font-bold text-sm text-brand">デモライブラリ</h2>
              <p class="mt-1 text-xs text-ink-muted">保存にはログインが必要です。</p>
            </div>
            <button
              type="button"
              class="shrink-0 min-h-11 text-xs font-bold text-brand hover:underline sm:mr-2"
              @click="exitDemoMode"
            >
              トップに戻る
            </button>
          </section>

          <div
            v-if="boardStore.bookmarkLoadFailed || boardStore.folderLoadFailed"
            role="alert"
            class="flex items-center justify-between gap-3 rounded-xl border border-canvas-border bg-canvas-panel px-4 py-2 text-sm"
          >
            <span>{{ boardStore.bookmarkLoadFailed ? '資料' : 'フォルダ' }}を読み込めませんでした。</span>
            <button type="button" class="shrink-0 py-2 font-bold text-brand hover:underline" :disabled="refreshingLibrary" @click="refreshLibrary">
              {{ refreshingLibrary ? '読み込み中…' : '再試行' }}
            </button>
          </div>
          <p v-else-if="!boardStore.hasLoadedBookmarks" role="status" class="py-2 text-sm text-ink-muted">資料を読み込んでいます…</p>

          <!-- モバイル用 3 構成クイック切替タブ（ハンバーガーを開かなくても1タップでホーム/検索/ライブラリを移動可能） -->
          <div role="group" aria-label="ライブラリの表示切り替え" class="md:hidden grid grid-cols-3 gap-1 p-1 rounded-xl bg-canvas-panel border border-canvas-border">
          <button
            type="button"
            class="flex min-h-11 items-center justify-center gap-1.5 rounded-lg text-xs font-bold transition-colors"
            :class="activeSection === 'home' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
            :aria-pressed="activeSection === 'home'"
            @click="switchSection('home')"
          >
            <Home class="w-3.5 h-3.5 shrink-0" />
            <span>ホーム</span>
          </button>
          <button
            type="button"
            class="flex min-h-11 items-center justify-center gap-1.5 rounded-lg text-xs font-bold transition-colors"
            :class="activeSection === 'search' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
            :aria-pressed="activeSection === 'search'"
            @click="switchSection('search')"
          >
            <Search class="w-3.5 h-3.5 shrink-0" />
            <span>検索</span>
          </button>
          <button
            type="button"
            class="flex min-h-11 items-center justify-center gap-1.5 rounded-lg text-xs font-bold transition-colors"
            :class="activeSection === 'library' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
            :aria-pressed="activeSection === 'library'"
            @click="switchSection('library')"
          >
            <Bookmark class="w-3.5 h-3.5 shrink-0" />
            <span>ライブラリ</span>
          </button>
        </div>

        <!-- 共通クイック保存バー（ホーム・ライブラリ表示時） -->
        <section
          v-if="activeSection !== 'search'"
          class="studio-frame p-2.5 sm:p-3.5 rounded-2xl bg-canvas-panel border transition-colors space-y-2 sm:space-y-2.5"
          :class="isDraggingFiles ? 'border-brand ring-2 ring-brand/30 bg-brand-soft/30' : 'border-canvas-border'"
          aria-label="資料の追加"
          @dragover.prevent="isDraggingFiles = true"
          @dragleave="isDraggingFiles = false"
          @drop.prevent="onStashDrop"
        >
          <input
            ref="fileInputRef"
            type="file"
            accept="image/*"
            multiple
            class="hidden"
            @change="onFileInputChange"
          >
          <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 relative z-10">
            <div class="min-w-0">
              <span class="studio-kicker mb-1">Quick Capture</span>
              <h2 class="text-xs sm:text-sm font-bold text-ink flex items-center gap-1.5 sm:gap-2">
                <span class="truncate">資料を追加</span>
              </h2>
              <p class="text-[11px] text-ink-muted mt-0.5">
                pixiv・Instagram・Webに対応<span class="hidden sm:inline">。画像のドロップもできます。</span>
              </p>
            </div>

            <div class="flex items-center gap-1.5 sm:gap-2 w-full sm:w-auto shrink-0">
              <button
                type="button"
                class="flex-1 sm:flex-initial min-w-0 min-h-10 sm:min-h-9 px-2 sm:px-3 py-1.5 rounded-xl text-xs font-bold bg-canvas-bg hover:bg-canvas-hover text-ink border border-canvas-border-strong hover:border-brand transition-colors flex items-center justify-center gap-1 whitespace-nowrap"
                title="ローカルの画像ファイルを追加"
                @click="requireAuth('画像のアップロード') && fileInputRef?.click()"
              >
                <Upload class="w-3.5 h-3.5 text-ink-muted shrink-0" />
                <span class="sm:hidden">追加</span>
                <span class="hidden sm:inline">画像追加</span>
              </button>

              <NuxtLink
                to="/view"
                class="flex-1 sm:flex-initial min-w-0 min-h-10 sm:min-h-9 px-2 sm:px-3 py-1.5 rounded-xl text-xs font-bold bg-pixiv-soft text-pixiv border border-pixiv/40 hover:border-pixiv transition-colors flex items-center justify-center gap-1 whitespace-nowrap"
              >
                <Compass class="w-3.5 h-3.5 shrink-0" />
                <span class="sm:hidden">pixiv</span>
                <span class="hidden sm:inline">pixivで探す</span>
              </NuxtLink>

              <NuxtLink
                :to="boardStore.currentBoard ? `/board/${boardStore.currentBoard.id}` : '/canvas'"
                class="flex-1 sm:flex-initial min-w-0 min-h-10 sm:min-h-9 px-2 sm:px-3 py-1.5 rounded-xl text-xs font-bold bg-brand text-brand-fg hover:bg-brand-hover transition-colors flex items-center justify-center gap-1 whitespace-nowrap"
              >
                <Layers class="w-3.5 h-3.5 shrink-0" />
                <span class="sm:hidden">キャンバス</span>
                <span class="hidden sm:inline">キャンバスで開く</span>
              </NuxtLink>
            </div>
          </div>

          <div class="flex flex-col lg:flex-row items-stretch lg:items-center gap-2">
            <div class="relative flex-1 flex items-center min-w-0">
              <Globe class="absolute left-3 w-3.5 h-3.5 sm:w-4 sm:h-4 text-ink-subtle pointer-events-none" />
              <input
                v-model="inputDropUrl"
                type="url"
                placeholder="作品や画像のURLを貼り付け"
                class="w-full min-h-10 sm:min-h-9 bg-canvas-card border border-canvas-border rounded-xl pl-9 sm:pl-10 pr-4 py-1.5 sm:py-2 text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-pixiv font-mono transition-colors"
                aria-label="URLをライブラリへ保存"
                @keydown.enter="handleDropUrl"
              >
            </div>
            <div class="flex items-center gap-1.5 shrink-0">
              <FolderSelectDropdown
                class="min-w-0 flex-1 sm:w-44 sm:flex-none"
                v-model="stashTargetFolder"
                placeholder="保存先フォルダ"
                button-class="text-xs h-10 sm:h-9 w-full"
              />
              <button
                type="button"
                class="px-2.5 py-1.5 sm:py-2 rounded-xl text-xs font-semibold border transition-all flex items-center gap-1 shrink-0 h-10 sm:h-9"
                :class="auth.autoTagging
                  ? 'bg-brand-soft text-brand border-brand/40 font-bold'
                  : 'bg-canvas-card text-ink-muted border-canvas-border hover:text-ink'"
                :title="auth.autoTagging ? '自動タグ付け: ON（クリックでOFFに切替）' : '自動タグ付け: OFF（クリックでONに切替）'"
                @click="auth.setAutoTagging(!auth.autoTagging)"
              >
                <Tags class="w-3.5 h-3.5" :class="auth.autoTagging ? 'text-brand' : 'opacity-40'" />
                <span class="text-[11px] hidden sm:inline">自動タグ</span>
                <span class="text-[10px] font-mono px-1 py-0.2 rounded" :class="auth.autoTagging ? 'bg-brand/15 text-brand' : 'bg-canvas-panel text-ink-subtle'">
                  {{ auth.autoTagging ? 'ON' : 'OFF' }}
                </span>
              </button>
              <button
                type="button"
                class="px-3 sm:px-4 py-1.5 sm:py-2 bg-brand text-brand-fg hover:bg-brand-hover rounded-xl text-xs font-bold transition-colors disabled:opacity-50 flex items-center gap-1.5 shrink-0 h-10 sm:h-9"
                :disabled="!inputDropUrl.trim() || isDropping"
                @click="handleDropUrl"
              >
                <Check class="w-3.5 h-3.5" />
                <span>{{ isDropping ? '保存中...' : '保存' }}</span>
              </button>
            </div>
          </div>
        </section>

        <!-- =========================================================
             1. ホーム（ブックマークフォルダダッシュボード）
             ========================================================= -->
        <div v-if="activeSection === 'home'" class="space-y-6 pb-6">
          <!-- フォルダダッシュボード -->
          <section class="space-y-3" aria-label="ブックマークフォルダダッシュボード">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2.5">
                <span class="studio-kicker hidden sm:inline-flex" aria-hidden="true">Collections</span>
                <FolderOpen class="w-4 h-4 text-brand shrink-0 sm:hidden" />
                <h1 class="text-sm sm:text-base font-bold text-ink">ブックマークフォルダ</h1>
                <span class="text-xs font-mono text-ink-muted">({{ visibleFolders.length }})</span>
              </div>

              <div class="flex items-center gap-2">
                <div class="relative flex items-center">
                  <Search class="absolute left-2.5 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
                  <input
                    v-model="folderQuery"
                    type="search"
                    placeholder="フォルダを検索..."
                    class="w-36 sm:w-48 bg-canvas-panel border border-canvas-border rounded-xl pl-8 pr-2.5 py-1.5 text-xs text-ink placeholder:text-ink-subtle focus:outline-none focus:border-brand"
                    aria-label="フォルダを検索"
                  >
                </div>

                <button
                  type="button"
                  class="px-3 py-1.5 rounded-xl bg-brand text-brand-fg hover:bg-brand-hover text-xs font-bold transition-colors flex items-center gap-1 shrink-0"
                  @click="requireAuth('フォルダの新規作成') && (showNewFolder = !showNewFolder)"
                >
                  <Plus class="w-3.5 h-3.5" />
                  <span>新規フォルダ</span>
                </button>
              </div>
            </div>

            <!-- ホーム内: 新規フォルダ作成フォーム（カラー選択付き） -->
            <form
              v-if="showNewFolder"
              class="p-3.5 rounded-2xl bg-canvas-panel border border-brand space-y-3 shadow-panel"
              @submit.prevent="handleCreateFolder"
            >
              <div class="flex flex-col sm:flex-row sm:items-center gap-2.5">
                <div class="flex items-center gap-2 flex-1">
                  <span
                    class="w-4 h-4 rounded-full shrink-0 border border-canvas-border"
                    :style="{ backgroundColor: newFolderColor }"
                  />
                  <input
                    v-model="newFolderName"
                    type="text"
                    placeholder="新しいフォルダ名を入力..."
                    class="flex-1 bg-canvas-bg border border-canvas-border-strong rounded-xl px-3 py-2 text-xs font-medium text-ink placeholder:text-ink-muted focus:outline-none focus:border-brand"
                    autofocus
                  >
                </div>
                <div class="flex items-center justify-end gap-2 shrink-0">
                  <button
                    type="button"
                    class="px-3 py-1.5 rounded-xl text-xs font-semibold text-ink-muted hover:text-ink bg-canvas-bg border border-canvas-border transition-colors"
                    @click="showNewFolder = false"
                  >
                    キャンセル
                  </button>
                  <button
                    type="submit"
                    class="px-3.5 py-1.5 rounded-xl bg-brand text-brand-fg hover:bg-brand-hover text-xs font-bold transition-colors disabled:opacity-50"
                    :disabled="!newFolderName.trim()"
                  >
                    フォルダを作成
                  </button>
                </div>
              </div>

              <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-canvas-border">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="text-xs font-bold text-ink-muted flex items-center gap-1 mr-1">
                    <Palette class="w-3.5 h-3.5 text-brand" />
                    <span>カラー:</span>
                  </span>
                  <button
                    v-for="c in FOLDER_COLORS"
                    :key="c.hex"
                    type="button"
                    class="w-5 h-5 rounded-full border transition-transform hover:scale-110"
                    :class="newFolderColor.toLowerCase() === c.hex.toLowerCase()
                      ? 'border-ink ring-2 ring-brand/40 scale-110'
                      : 'border-canvas-border'"
                    :style="{ backgroundColor: c.hex }"
                    :title="c.label"
                    :aria-label="`${c.label} を選択`"
                    @click="newFolderColor = c.hex"
                  />
                </div>
                <label class="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-canvas-bg border border-canvas-border-strong hover:border-brand text-[11px] font-semibold text-ink cursor-pointer transition-colors">
                  <input
                    v-model="newFolderColor"
                    type="color"
                    class="w-3.5 h-3.5 rounded border-0 bg-transparent p-0 cursor-pointer"
                    aria-label="カスタムカラーを選択"
                  >
                  <span class="font-mono uppercase">{{ newFolderColor }}</span>
                </label>
              </div>
            </form>

            <!-- フォルダカラーによるクイック絞り込みバー -->
            <div
              v-if="activeFolderColors.length > 1"
              class="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5"
              role="group"
              aria-label="フォルダカラーで絞り込み"
            >
              <span class="text-[11px] font-bold text-ink-muted flex items-center gap-1 mr-1 shrink-0">
                <Palette class="w-3.5 h-3.5 text-brand" />
                <span>カラー別:</span>
              </span>
              <button
                type="button"
                class="px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-colors shrink-0"
                :class="selectedFolderColorFilter === null
                  ? 'bg-brand text-brand-fg border-brand font-bold'
                  : 'bg-canvas-panel text-ink border-canvas-border-strong hover:bg-canvas-hover'"
                @click="selectedFolderColorFilter = null"
              >
                すべて
              </button>
              <button
                v-for="item in activeFolderColors"
                :key="item.color"
                type="button"
                class="px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-colors flex items-center gap-1.5 shrink-0"
                :class="selectedFolderColorFilter === item.color
                  ? 'bg-brand text-brand-fg border-brand font-bold'
                  : 'bg-canvas-panel text-ink border-canvas-border-strong hover:bg-canvas-hover'"
                @click="selectedFolderColorFilter = selectedFolderColorFilter === item.color ? null : item.color"
              >
                <span class="w-2.5 h-2.5 rounded-full shrink-0 border border-black/15" :style="{ backgroundColor: item.color }" />
                <span class="font-mono text-[10px]">{{ item.count }}</span>
              </button>
            </div>

            <div v-if="!boardStore.folderLoadFailed && !refreshingLibrary && !visibleFolders.length && (folderQuery || selectedFolderColorFilter)" role="status" class="rounded-xl border border-canvas-border bg-canvas-panel p-5 text-center text-sm">
              <p>条件に一致するフォルダがありません。</p>
              <button type="button" class="mt-2 py-2 font-bold text-brand hover:underline" @click="folderQuery = ''; selectedFolderColorFilter = null">
                絞り込みをリセット
              </button>
            </div>

            <!-- フォルダカードグリッド -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3.5">
              <div
                v-for="folder in visibleFolders"
                :key="folder.name"
                tabindex="0"
                role="button"
                :aria-label="`${folder.name} フォルダを開く（${getFolderBookmarks(folder).length}件）`"
                class="group relative flex flex-col rounded-2xl bg-canvas-panel border transition-all overflow-hidden cursor-pointer shadow-panel"
                :class="[
                  dragOverFolderTarget === folder.name
                    ? 'ring-2 ring-brand border-brand bg-brand-soft/40 scale-[1.02]'
                    : 'border-canvas-border hover:border-brand focus-visible:border-brand',
                ]"
                @dragover="onFolderBookmarkDragOver(folder, $event)"
                @dragleave="onFolderBookmarkDragLeave(folder)"
                @drop.prevent="onFolderBookmarkDrop(folder, $event)"
                @click="selectFolder(folder)"
                @keydown.enter.self.prevent="selectFolder(folder)"
                @keydown.space.self.prevent="selectFolder(folder)"
              >
                <!-- フォルダカラーアクセントバー -->
                <div
                  class="h-1.5 w-full shrink-0"
                  :style="{ backgroundColor: folder.color || '#6366f1' }"
                />

                <!-- サムネイルコラージュプレビュー -->
                <div class="relative aspect-[16/9] bg-canvas-sunken overflow-hidden">
                  <div
                    v-if="getFolderPreviewThumbs(folder).length >= 3"
                    class="w-full h-full grid grid-cols-3 grid-rows-2 gap-0.5"
                  >
                    <img
                      :src="getFolderPreviewThumbs(folder)[0]"
                      :alt="folder.name"
                      class="col-span-2 row-span-2 w-full h-full object-cover"
                      loading="lazy"
                    >
                    <img
                      :src="getFolderPreviewThumbs(folder)[1]"
                      :alt="folder.name"
                      class="w-full h-full object-cover"
                      loading="lazy"
                    >
                    <img
                      :src="getFolderPreviewThumbs(folder)[2]"
                      :alt="folder.name"
                      class="w-full h-full object-cover"
                      loading="lazy"
                    >
                  </div>

                  <div
                    v-else-if="getFolderPreviewThumbs(folder).length === 2"
                    class="w-full h-full grid grid-cols-2 gap-0.5"
                  >
                    <img
                      v-for="(thumb, idx) in getFolderPreviewThumbs(folder)"
                      :key="idx"
                      :src="thumb"
                      :alt="folder.name"
                      class="w-full h-full object-cover"
                      loading="lazy"
                    >
                  </div>

                  <img
                    v-else-if="getFolderPreviewThumbs(folder).length === 1"
                    :src="getFolderPreviewThumbs(folder)[0]"
                    :alt="folder.name"
                    class="w-full h-full object-cover"
                    loading="lazy"
                  >

                  <div
                    v-else
                    class="w-full h-full flex flex-col items-center justify-center gap-1.5 text-ink-subtle"
                  >
                    <FolderOpen class="w-7 h-7 opacity-50" :style="{ color: folder.color || '#6366f1' }" />
                    <span class="text-[11px]">資料なし</span>
                  </div>
                </div>

                <!-- フォルダ情報フッター -->
                <div class="p-3 flex items-center justify-between gap-2 bg-canvas-panel">
                  <div class="flex items-center gap-2 min-w-0">
                    <span
                      class="w-3 h-3 rounded-full shrink-0"
                      :style="{ backgroundColor: folder.color || '#6366f1' }"
                    />
                    <span class="text-xs sm:text-sm font-bold text-ink truncate group-hover:text-brand transition-colors">
                      {{ formatFolderLabel(folder.name) }}
                    </span>
                  </div>

                  <div class="flex items-center gap-1.5 shrink-0">
                    <span
                      class="rounded-full px-2 py-0.5 text-[11px] font-mono font-bold text-ink"
                      :style="chipStyle(folder.color)"
                    >
                      {{ getFolderBookmarks(folder).length }} 件
                    </span>

                    <FolderActionsMenu
                      v-if="isCustomFolder(folder)"
                      :folder="folder"
                      @rename="handleRenameFolder(folder, $event)"
                      @color-change="handleUpdateFolderColor(folder, $event)"
                      @delete="handleDeleteFolder(folder)"
                    />
                  </div>
                </div>
              </div>
            </div>
          </section>

          <!-- 最近追加した資料（プレビュー） -->
          <section v-if="recentBookmarks.length" class="space-y-3 pt-2 border-t border-canvas-border" aria-label="最近追加した資料">
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-sm font-bold text-ink flex items-center gap-2">
                <Bookmark class="w-4 h-4 text-brand" />
                <span>最近追加した資料</span>
              </h2>
              <button
                type="button"
                class="text-xs font-bold text-brand hover:underline flex items-center gap-1"
                @click="selectedFolder = null; switchSection('library')"
              >
                <span>ライブラリですべて見る ({{ boardStore.bookmarks.length }}件)</span>
                <ChevronRight class="w-3.5 h-3.5" />
              </button>
            </div>

            <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 sm:gap-3">
              <figure
                v-for="b in recentBookmarks"
                :key="b.id"
                tabindex="0"
                role="button"
                draggable="true"
                :aria-label="`${b.title} の詳細プレビューを開く`"
                class="group relative flex flex-col rounded-xl bg-canvas-card border border-canvas-border hover:border-brand transition-colors cursor-grab active:cursor-grabbing overflow-hidden"
                @dragstart="onBookmarkDragStart($event, b)"
                @click="boardStore.openQuickLook(b)"
                @keydown.enter.self.prevent="boardStore.openQuickLook(b)"
                @keydown.space.self.prevent="boardStore.openQuickLook(b)"
              >
                <div class="aspect-square bg-canvas-sunken overflow-hidden">
                  <img
                    :src="resolveThumbnail(b.file_path)"
                    :alt="b.title"
                    class="w-full h-full object-cover"
                    loading="lazy"
                  >
                </div>
                <figcaption class="p-2 bg-canvas-card">
                  <p class="text-[11px] font-semibold text-ink truncate">{{ b.title }}</p>
                  <p class="text-[10px] text-ink-muted truncate">{{ b.folder_name }}</p>
                </figcaption>
              </figure>
            </div>
          </section>
        </div>

        <!-- =========================================================
             2. 検索（スマート総合検索）& 3. ライブラリ（ブックマーク一覧）
             ========================================================= -->
        <div v-else class="space-y-3.5 pb-6">
          <!-- 検索モード用: スマート総合検索パネル -->
          <section
            v-if="activeSection === 'search'"
            class="studio-frame p-3 sm:p-4 rounded-2xl bg-canvas-panel border border-canvas-border space-y-3"
            aria-label="スマート総合検索"
          >
            <div class="flex items-center justify-between gap-2">
              <div>
                <span class="studio-kicker mb-1">Index &amp; Visual Search</span>
                <h1 class="text-sm sm:text-base font-bold text-ink flex items-center gap-2">
                  <span>スマート総合検索</span>
                </h1>
              </div>
              <button
                v-if="hasActiveSearchFilters"
                type="button"
                class="px-2.5 py-1 rounded-lg text-xs font-semibold text-ink-muted hover:text-ink bg-canvas-bg hover:bg-canvas-hover border border-canvas-border transition-colors flex items-center gap-1"
                @click="resetFilters"
              >
                <RotateCcw class="w-3 h-3" />
                <span>条件をクリア</span>
              </button>
            </div>

            <!-- 検索入力コンテナ + 検索サジェスト・ドロップダウン（タグ検索統合） -->
            <div ref="searchContainerRef" class="relative">
              <!-- キーワード横断検索入力 -->
              <div class="relative flex items-center">
                <Search class="absolute left-3.5 w-4 h-4 text-ink-muted pointer-events-none" />
                <input
                  ref="smartSearchInputRef"
                  v-model="searchQuery"
                  type="search"
                  placeholder="キーワード・被写体・タグ・配色イメージで検索（例: 女の子、逆光、風景）..."
                  class="w-full bg-canvas-bg border border-canvas-border-strong rounded-xl pl-10 pr-9 py-2.5 text-xs sm:text-sm text-ink placeholder:text-ink-muted focus:outline-none focus:border-brand transition-colors"
                  aria-label="スマート総合検索キーワード"
                  @focus="handleSearchInputFocus"
                  @input="handleSearchInput"
                  @keydown.esc="closeSearchSuggest"
                >
                <button
                  v-if="searchQuery"
                  type="button"
                  class="absolute right-3 p-1 rounded-full text-ink-muted hover:text-ink transition-colors"
                  aria-label="検索キーワードをクリア"
                  @click="searchQuery = ''; clearSearchSuggest(); closeSearchSuggest()"
                >
                  <X class="w-4 h-4" />
                </button>
              </div>

              <!-- 検索サジェスト ドロップダウン (タグ検索・AI予測・被写体サジェストを統合) -->
              <div
                v-if="isSuggestOpen"
                class="absolute top-full left-0 right-0 mt-1.5 z-40 bg-canvas-card border border-canvas-border shadow-2xl rounded-2xl overflow-hidden max-h-[380px] overflow-y-auto divide-y divide-canvas-border animate-in fade-in zoom-in-95 duration-100"
              >
                <!-- A. キーワード入力時 -->
                <template v-if="searchQuery.trim()">
                  <!-- 視覚被写体認識サジェスト -->
                  <div v-if="ollamaAIIntent || ollamaAIMatches.length" class="p-2.5 bg-brand/5 space-y-1.5">
                    <p class="text-[10px] font-bold uppercase tracking-wider text-brand flex items-center gap-1 font-mono">
                      <ScanEye class="w-3 h-3 text-brand" />
                      <span>視覚特徴マッチ</span>
                    </p>
                    <button
                      type="button"
                      class="w-full text-left p-2 rounded-xl bg-canvas-bg hover:bg-brand/10 border border-brand/20 transition-all flex items-center justify-between gap-2 group cursor-pointer"
                      @click="selectSuggestItem(searchQuery)"
                    >
                      <div class="flex items-center gap-2 min-w-0">
                        <span class="w-1.5 h-1.5 rounded-full bg-brand shrink-0" />
                        <div class="min-w-0">
                          <p class="text-xs font-bold text-ink group-hover:text-brand truncate">
                            「{{ ollamaAIIntent || searchQuery }}」の視覚特徴に一致
                          </p>
                          <p class="text-[10px] text-ink-muted truncate">
                            タグ未設定の資料も含めて被写体・構図から抽出
                          </p>
                        </div>
                      </div>
                      <span class="text-xs font-mono font-bold text-brand bg-brand/10 px-2 py-0.5 rounded-md shrink-0">
                        {{ ollamaAIMatchedIds.length || visibleBookmarks.length }} 件
                      </span>
                    </button>
                  </div>

                  <!-- 統合タグ検索（ライブラリ内のタグ候補） -->
                  <div class="p-2.5 space-y-1.5">
                    <div class="flex items-center justify-between">
                      <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted flex items-center gap-1">
                        <Tag class="w-3 h-3 text-brand" />
                        <span>ライブラリのタグで検索</span>
                      </p>
                      <span v-if="isPredicting" class="text-[10px] text-brand flex items-center gap-1">
                        <Loader2 class="w-2.5 h-2.5 animate-spin" />
                        <span>予測中</span>
                      </span>
                    </div>

                    <div v-if="predictedLibraryTags.length" class="flex flex-wrap gap-1.5">
                      <button
                        v-for="item in predictedLibraryTags"
                        :key="'sug-lib-' + item.tag"
                        type="button"
                        class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-brand text-brand-fg flex items-center gap-1 hover:brightness-110 active:scale-95 transition-all shadow-2xs cursor-pointer"
                        @click="selectSuggestItem(item.tag)"
                      >
                        <span>#{{ item.tag }}</span>
                        <span class="text-[10px] opacity-80 font-mono">({{ item.count }}件)</span>
                      </button>
                    </div>
                    <div v-else-if="matchingPopularTags.length" class="flex flex-wrap gap-1.5">
                      <button
                        v-for="item in matchingPopularTags"
                        :key="'sug-pop-' + item.tag"
                        type="button"
                        class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-canvas-bg hover:bg-canvas-hover border border-canvas-border text-ink flex items-center gap-1 active:scale-95 transition-all cursor-pointer"
                        @click="selectSuggestItem(item.tag)"
                      >
                        <span>#{{ item.tag }}</span>
                        <span class="text-[10px] text-ink-muted font-mono">({{ item.count }})</span>
                      </button>
                    </div>
                    <p v-else class="text-[11px] text-ink-muted">
                      「{{ searchQuery }}」に一致するタグはありません（視覚特徴および関連キーワードで検索します）
                    </p>
                  </div>

                  <!-- 関連キーワード -->
                  <div v-if="predictedSuggestions.length" class="p-2.5 space-y-1.5">
                    <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted flex items-center gap-1">
                      <Hash class="w-3 h-3 text-brand" />
                      <span>関連キーワード</span>
                    </p>
                    <div class="flex flex-wrap gap-1.5">
                      <button
                        v-for="sug in predictedSuggestions"
                        :key="'sug-word-' + sug"
                        type="button"
                        class="px-2.5 py-1 rounded-lg text-xs font-medium border border-canvas-border hover:border-brand hover:text-brand bg-canvas-bg hover:bg-canvas-hover text-ink transition-all active:scale-95 cursor-pointer"
                        @click="selectSuggestItem(sug)"
                      >
                        {{ sug }}
                      </button>
                    </div>
                  </div>
                </template>

                <!-- B. 入力が空の時（フォーカス時クイックサジェスト） -->
                <template v-else>
                  <!-- おすすめ被写体クイック検索 -->
                  <div class="p-3 space-y-2">
                    <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted flex items-center gap-1">
                      <ScanEye class="w-3 h-3 text-brand" />
                      <span>よく使われるモチーフ・ジャンル検索</span>
                    </p>
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-1.5">
                      <button
                        v-for="item in SUGGEST_RECOMMENDED_KEYWORDS"
                        :key="item.label"
                        type="button"
                        class="p-2 rounded-xl text-left bg-canvas-bg hover:bg-canvas-hover border border-canvas-border hover:border-brand/50 transition-all flex items-center gap-2.5 group cursor-pointer"
                        @click="selectSuggestItem(item.label)"
                      >
                        <span class="text-[10px] font-mono font-bold text-brand bg-brand-soft px-1.5 py-0.5 rounded shrink-0">{{ item.code }}</span>
                        <div class="min-w-0">
                          <p class="text-xs font-bold text-ink group-hover:text-brand truncate">{{ item.label }}</p>
                          <p class="text-[9px] text-ink-muted truncate">{{ item.hint }}</p>
                        </div>
                      </button>
                    </div>
                  </div>

                  <!-- 統合された人気タグ一覧（全タグ） -->
                  <div v-if="popularAiTags.length" class="p-3 space-y-2">
                    <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted flex items-center gap-1">
                      <Tag class="w-3 h-3 text-brand" />
                      <span>よく使われているタグ</span>
                    </p>
                    <div class="flex flex-wrap gap-1.5 max-h-[140px] overflow-y-auto">
                      <button
                        v-for="item in popularAiTags"
                        :key="'pop-tag-' + item.tag"
                        type="button"
                        class="px-2.5 py-1 rounded-full text-[11px] font-medium border border-canvas-border hover:border-brand bg-canvas-bg hover:bg-canvas-hover text-ink transition-colors flex items-center gap-1 active:scale-95 cursor-pointer"
                        @click="selectSuggestItem(item.tag)"
                      >
                        <span>#{{ item.tag }}</span>
                        <span class="text-[10px] text-ink-muted font-mono">({{ item.count }})</span>
                      </button>
                    </div>
                  </div>
                </template>
              </div>
            </div>

            <!-- 検索実行中のコンパクトステータス行（入力時のみ表示） -->
            <div
              v-if="searchQuery.trim()"
              class="flex flex-wrap items-center justify-between gap-2 px-1 pt-0.5 text-xs text-ink-muted"
            >
              <div class="flex items-center gap-1.5 flex-wrap">
                <span
                  v-if="ollamaAIIntent || ollamaAIMatchedIds.length"
                  class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-brand/10 text-brand font-medium text-[11px]"
                >
                  <ScanEye class="w-3 h-3 text-brand shrink-0" />
                  <span>視覚マッチ: <strong>{{ ollamaAIIntent || searchQuery }}</strong> (<span class="font-mono">{{ visibleBookmarks.length }}</span>件)</span>
                </span>
                <span v-else class="text-[11px]">
                  「{{ searchQuery }}」の検索結果: <strong class="text-ink font-mono">{{ visibleBookmarks.length }}</strong> 件
                </span>
              </div>

              <!-- 関連タグ展開トグル -->
              <button
                type="button"
                class="text-[11px] px-2 py-0.5 rounded-lg border transition-colors flex items-center gap-1 cursor-pointer"
                :class="isSemanticExpansionEnabled
                  ? 'bg-brand/10 text-brand border-brand/30'
                  : 'bg-canvas-bg text-ink-muted border-canvas-border hover:text-ink'"
                :title="isSemanticExpansionEnabled ? '関連タグを含めた展開検索が有効です' : '完全一致のみに制限します'"
                @click="isSemanticExpansionEnabled = !isSemanticExpansionEnabled"
              >
                <Hash class="w-3 h-3" />
                <span>関連タグ展開:</span>
                <span class="font-bold font-mono">{{ isSemanticExpansionEnabled ? 'ON' : 'OFF' }}</span>
              </button>
            </div>

            <!-- ソース別・フォルダ別・並び順フィルタ -->
            <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
              <!-- ソース別ピル -->
              <div class="flex flex-wrap items-center gap-1.5">
                <button
                  v-for="src in SOURCE_VIEWS"
                  :key="src.id"
                  type="button"
                  class="px-2.5 py-1.5 rounded-xl text-xs font-semibold transition-colors flex items-center gap-1.5 border"
                  :class="selectedSource === src.id
                    ? 'bg-brand text-brand-fg border-brand'
                    : 'bg-canvas-bg text-ink border-canvas-border-strong hover:bg-canvas-hover'"
                  @click="selectedSource = src.id"
                >
                  <component :is="src.icon" class="w-3.5 h-3.5 shrink-0" />
                  <span>{{ src.label }}</span>
                </button>
              </div>

              <!-- フォルダ絞り込み + 並び順 -->
              <div class="flex items-center gap-2">
                <select
                  :value="selectedFolder ?? ''"
                  class="bg-canvas-bg border border-canvas-border-strong rounded-xl px-2.5 py-1.5 text-xs font-medium text-ink focus:outline-none focus:border-brand"
                  aria-label="フォルダで絞り込み"
                  @change="selectedFolder = ($event.target as HTMLSelectElement).value || null"
                >
                  <option value="">すべてのフォルダ</option>
                  <option
                    v-for="f in boardStore.folders.filter(item => item.name !== 'All References')"
                    :key="f.name"
                    :value="f.name"
                  >
                    {{ f.name }}
                  </option>
                </select>

                <select
                  v-model="sortOrder"
                  class="bg-canvas-bg border border-canvas-border-strong rounded-xl px-2.5 py-1.5 text-xs font-medium text-ink focus:outline-none focus:border-brand"
                  aria-label="並び順"
                >
                  <option v-for="opt in SORT_OPTIONS" :key="opt.id" :value="opt.id">
                    {{ opt.label }}
                  </option>
                </select>
              </div>
            </div>

            <!-- カラーソート & 色相フィルタ（Color Sort & Filter） -->
            <div class="pt-2.5 border-t border-canvas-border space-y-2">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <p class="text-[11px] font-bold text-ink flex items-center gap-1.5">
                  <Palette class="w-3.5 h-3.5 text-brand shrink-0" />
                  <span>カラーソート・色相検索</span>
                  <span v-if="selectedColor" class="font-mono text-[10px] px-1.5 py-0.5 rounded bg-brand-soft text-brand">
                    {{ selectedColor }} ({{ colorMode === 'sort' ? '近い色順でソート' : '近似色のみ表示' }})
                  </span>
                </p>

                <div class="flex flex-wrap items-center gap-1.5">
                  <!-- クイックカラーソート切替 -->
                  <button
                    type="button"
                    class="px-2 py-1 rounded-lg text-[11px] font-semibold border transition-colors"
                    :class="!selectedColor && sortOrder === 'color_hue'
                      ? 'bg-brand text-brand-fg border-brand font-bold'
                      : 'bg-canvas-bg text-ink border-canvas-border-strong hover:border-brand'"
                    @click="selectedColor = null; sortOrder = sortOrder === 'color_hue' ? 'newest' : 'color_hue'"
                  >
                    🌈 色相スペクトル順
                  </button>
                  <button
                    type="button"
                    class="px-2 py-1 rounded-lg text-[11px] font-semibold border transition-colors"
                    :class="!selectedColor && sortOrder === 'folder_color'
                      ? 'bg-brand text-brand-fg border-brand font-bold'
                      : 'bg-canvas-bg text-ink border-canvas-border-strong hover:border-brand'"
                    @click="selectedColor = null; sortOrder = sortOrder === 'folder_color' ? 'newest' : 'folder_color'"
                  >
                    📁 フォルダカラー順
                  </button>

                  <!-- 特定カラー選択時のソート / 絞り込みモード切替 -->
                  <template v-if="selectedColor">
                    <div class="flex items-center p-0.5 rounded-lg bg-canvas-bg border border-canvas-border-strong">
                      <button
                        type="button"
                        class="px-2 py-0.5 rounded-md text-[10px] font-bold transition-colors"
                        :class="colorMode === 'sort' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                        @click="colorMode = 'sort'"
                      >
                        近い色順ソート
                      </button>
                      <button
                        type="button"
                        class="px-2 py-0.5 rounded-md text-[10px] font-bold transition-colors"
                        :class="colorMode === 'filter' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                        @click="colorMode = 'filter'"
                      >
                        近似色のみ
                      </button>
                    </div>
                    <button
                      type="button"
                      class="px-2 py-1 rounded-lg text-[11px] font-semibold text-ink-muted hover:text-ink bg-canvas-bg border border-canvas-border transition-colors"
                      @click="selectedColor = null"
                    >
                      色解除
                    </button>
                  </template>
                </div>
              </div>

              <!-- プリセットカラースウォッチ + カスタムカラーピッカー -->
              <div class="flex flex-wrap items-center gap-2">
                <button
                  v-for="preset in COLOR_SEARCH_PRESETS"
                  :key="preset.hex"
                  type="button"
                  class="group relative w-6 h-6 rounded-full border transition-transform hover:scale-110 flex items-center justify-center"
                  :class="selectedColor?.toLowerCase() === preset.hex.toLowerCase()
                    ? 'border-ink ring-2 ring-brand scale-110'
                    : 'border-canvas-border-strong'"
                  :style="{ backgroundColor: preset.hex }"
                  :title="`${preset.label} (${preset.hex}) に近い色順でソート`"
                  :aria-label="`${preset.label} (${preset.hex}) でカラーソート`"
                  @click="toggleColorSearch(preset.hex)"
                >
                  <Check
                    v-if="selectedColor?.toLowerCase() === preset.hex.toLowerCase()"
                    class="w-3 h-3 drop-shadow"
                    :class="preset.hex === '#f8fafc' || preset.hex === '#eab308' ? 'text-slate-900' : 'text-white'"
                  />
                </button>

                <!-- 自由な色を指定できるカラーピッカー -->
                <label
                  class="px-2.5 py-1 rounded-full bg-canvas-bg border border-canvas-border-strong hover:border-brand text-[11px] font-semibold text-ink cursor-pointer transition-colors flex items-center gap-1.5"
                  title="任意のカラーを指定してソート"
                >
                  <input
                    type="color"
                    :value="selectedColor || '#6366f1'"
                    class="w-3.5 h-3.5 rounded border-0 bg-transparent p-0 cursor-pointer"
                    aria-label="カスタムカラーでソート"
                    @input="selectedColor = ($event.target as HTMLInputElement).value"
                  >
                  <span>カスタム色</span>
                </label>
              </div>
            </div>

          </section>

          <!-- ライブラリモード用: シンプルなフォルダ見出し & 切替バー -->
          <section
            v-else
            class="studio-frame p-3 rounded-2xl bg-canvas-panel border border-canvas-border space-y-2.5"
            aria-label="ライブラリ表示設定"
          >
            <div class="flex flex-wrap items-center justify-between gap-2 relative z-10">
              <div class="flex items-center gap-2 min-w-0">
                <span class="studio-kicker hidden sm:inline-flex mr-0.5" aria-hidden="true">Library</span>
                <Bookmark class="w-4 h-4 text-brand shrink-0 sm:hidden" />
                <h1 class="text-sm sm:text-base font-bold text-ink truncate">
                  {{ selectedFolder || 'すべてのブックマーク' }}
                </h1>
                <span class="text-xs font-mono text-ink-muted shrink-0">
                  ({{ visibleBookmarks.length }} 件)
                </span>
                <button
                  v-if="selectedFolder"
                  type="button"
                  class="px-2 py-0.5 rounded-lg text-[11px] font-semibold bg-canvas-bg hover:bg-canvas-hover text-ink-muted hover:text-ink border border-canvas-border transition-colors"
                  @click="selectedFolder = null"
                >
                  すべて表示に戻す
                </button>
              </div>

              <div class="grid w-full grid-cols-2 items-center gap-2 sm:flex sm:w-auto sm:max-w-full sm:flex-wrap">
                <!-- フォルダ絞り込みドロップダウン（ツールバー） -->
                <div class="relative flex min-w-0 items-center">
                  <FolderOpen class="absolute left-2.5 w-3.5 h-3.5 text-brand pointer-events-none" />
                  <select
                    :value="selectedFolder || ''"
                    class="w-full min-w-0 appearance-none truncate rounded-xl border border-canvas-border-strong bg-canvas-bg py-1.5 pl-8 pr-7 text-xs font-semibold text-ink shadow-2xs transition-colors hover:bg-canvas-hover focus:border-brand sm:w-auto sm:max-w-[210px]"
                    aria-label="フォルダで絞り込み"
                    @change="selectedFolder = ($event.target as HTMLSelectElement).value || null"
                  >
                    <option value="">すべてのフォルダ ({{ boardStore.bookmarks.length }})</option>
                    <option
                      v-for="folder in visibleFolders.filter(f => f.name !== 'All References')"
                      :key="folder.name"
                      :value="folder.name"
                    >
                      {{ folder.name }} ({{ getFolderBookmarks(folder).length }})
                    </option>
                  </select>
                  <ChevronDown class="absolute right-2 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
                </div>

                <div class="relative flex min-w-0 items-center">
                  <ArrowUpDown class="absolute left-2.5 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
                  <select
                    v-model="sortOrder"
                    class="w-full min-w-0 appearance-none truncate rounded-xl border border-canvas-border-strong bg-canvas-bg py-1.5 pl-7 pr-6 text-xs font-medium text-ink shadow-2xs transition-colors hover:bg-canvas-hover focus:border-brand sm:w-auto"
                    aria-label="資料の並び順"
                  >
                    <option v-for="opt in SORT_OPTIONS" :key="opt.id" :value="opt.id">
                      {{ opt.label }}
                    </option>
                  </select>
                  <ChevronDown class="absolute right-2 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
                </div>

                <div class="flex items-center gap-0.5 p-0.5 rounded-xl border border-canvas-border-strong bg-canvas-bg justify-self-start" role="group" aria-label="表示形式の切り替え">
                  <button
                    type="button"
                    class="p-1.5 rounded-lg transition-colors"
                    :class="viewMode === 'grid' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                    title="グリッド表示"
                    aria-label="グリッド表示"
                    :aria-pressed="viewMode === 'grid'"
                    @click="viewMode = 'grid'"
                  >
                    <LayoutGrid class="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    class="p-1.5 rounded-lg transition-colors"
                    :class="viewMode === 'list' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                    title="リスト表示"
                    aria-label="リスト表示"
                    :aria-pressed="viewMode === 'list'"
                    @click="viewMode = 'list'"
                  >
                    <List class="w-3.5 h-3.5" />
                  </button>
                </div>

                <button
                  type="button"
                  class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors cursor-pointer justify-self-start"
                  :class="isSelectionMode || selectedBookmarkCount > 0
                    ? 'bg-brand text-brand-fg border-brand shadow-sm font-bold'
                    : 'bg-canvas-bg text-ink border-canvas-border-strong hover:bg-canvas-hover'"
                  :aria-pressed="isSelectionMode"
                  title="複数選択モード（Shift+クリックで範囲選択、Ctrl/⌘クリックで個別選択も可能）"
                  @click="toggleSelectionMode"
                >
                  <CheckSquare2 class="w-3.5 h-3.5" />
                  <span class="hidden sm:inline">
                    {{ selectedBookmarkCount > 0 ? `${selectedBookmarkCount}件選択中` : (isSelectionMode ? '選択終了' : '複数選択') }}
                  </span>
                  <span v-if="selectedBookmarkCount > 0" class="sm:hidden font-mono">
                    {{ selectedBookmarkCount }}
                  </span>
                </button>
              </div>
            </div>

            <!-- フォルダクイック絞り込みバー（検索付きポップオーバー ＋ 横スクロールピル） -->
            <div class="flex items-center gap-2 pt-1">
              <!-- 検索付きフォルダ選択ポップオーバーボタン -->
              <div ref="libraryFolderMenuRef" class="relative shrink-0">
                <button
                  type="button"
                  class="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all shadow-2xs cursor-pointer"
                  :class="isFolderPickerOpen
                    ? 'bg-brand text-brand-fg border-brand ring-2 ring-brand/30'
                    : selectedFolder
                      ? 'bg-brand-soft text-brand border-brand/50 hover:bg-brand-soft/80'
                      : 'bg-canvas-bg text-ink border-canvas-border-strong hover:bg-canvas-hover'"
                  aria-label="フォルダを検索して選択"
                  :aria-expanded="isFolderPickerOpen"
                  @click="toggleFolderPicker"
                >
                  <FolderOpen class="w-3.5 h-3.5 shrink-0" />
                  <span class="max-w-[130px] truncate">{{ selectedFolder ? selectedFolder : 'フォルダ検索' }}</span>
                  <ChevronDown class="w-3.5 h-3.5 shrink-0 transition-transform" :class="{ 'rotate-180': isFolderPickerOpen }" />
                </button>

                <!-- ポップオーバーメニュー -->
                <div
                  v-if="isFolderPickerOpen"
                  class="absolute left-0 top-full mt-1.5 w-64 max-h-80 bg-canvas-panel border border-canvas-border-strong rounded-2xl shadow-xl z-30 p-2.5 flex flex-col gap-2"
                  @click.stop
                >
                  <!-- 検索入力 -->
                  <div class="relative">
                    <Search class="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
                    <input
                      ref="folderPickerSearchInputRef"
                      v-model="libraryFolderQuery"
                      type="text"
                      placeholder="フォルダを検索..."
                      class="w-full pl-8 pr-7 py-1.5 text-xs bg-canvas-bg border border-canvas-border rounded-xl text-ink placeholder:text-ink-muted focus:outline-none focus:border-brand"
                      @keydown.enter.prevent="selectFirstMatchingLibraryFolder"
                    />
                    <button
                      v-if="libraryFolderQuery"
                      type="button"
                      class="absolute right-2 top-1/2 -translate-y-1/2 p-0.5 text-ink-muted hover:text-ink"
                      title="クリア"
                      @click="libraryFolderQuery = ''"
                    >
                      <X class="w-3 h-3" />
                    </button>
                  </div>

                  <!-- フォルダリスト -->
                  <div class="overflow-y-auto max-h-56 space-y-0.5 pr-0.5">
                    <button
                      type="button"
                      class="w-full flex items-center justify-between px-2.5 py-1.5 rounded-xl text-xs transition-colors"
                      :class="selectedFolder === null
                        ? 'bg-brand text-brand-fg font-bold'
                        : 'text-ink hover:bg-canvas-hover font-medium'"
                      @click="selectedFolder = null; isFolderPickerOpen = false"
                    >
                      <span class="flex items-center gap-2">
                        <FolderOpen class="w-3.5 h-3.5" />
                        <span class="leading-none">すべての資料</span>
                      </span>
                      <span class="text-[10px] font-mono opacity-80">({{ boardStore.bookmarks.length }})</span>
                    </button>

                    <div class="my-1 border-t border-canvas-border" />

                    <button
                      v-for="folder in libraryVisibleFolders.filter(f => f.name !== 'All References')"
                      :key="folder.name"
                      type="button"
                      class="w-full flex items-center justify-between px-2.5 py-1.5 rounded-xl text-xs transition-colors"
                      :class="selectedFolder === folder.name
                        ? 'bg-brand text-brand-fg font-bold'
                        : 'text-ink hover:bg-canvas-hover font-medium'"
                      @click="selectedFolder = folder.name; isFolderPickerOpen = false"
                    >
                      <span class="flex items-center gap-2 truncate">
                        <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: folder.color || '#6366f1' }" />
                        <span class="truncate">{{ folder.name }}</span>
                      </span>
                      <span class="text-[10px] font-mono opacity-80 shrink-0 ml-2">({{ getFolderBookmarks(folder).length }})</span>
                    </button>

                    <div
                      v-if="libraryVisibleFolders.filter(f => f.name !== 'All References').length === 0"
                      class="text-xs text-ink-muted text-center py-3"
                    >
                      該当するフォルダがありません
                    </div>
                  </div>
                </div>
              </div>

              <!-- スクロール左ボタン -->
              <button
                type="button"
                class="hidden sm:flex items-center justify-center w-7 h-7 rounded-lg border border-canvas-border bg-canvas-bg hover:bg-canvas-hover text-ink-muted hover:text-ink shrink-0 transition-colors"
                title="左にスクロール"
                aria-label="フォルダ一覧を左にスクロール"
                @click="scrollLibraryFolders(-160)"
              >
                <ChevronLeft class="w-3.5 h-3.5" />
              </button>

              <!-- 横スクロールコンテナ -->
              <div
                ref="libraryFolderScrollRef"
                class="flex items-center gap-1.5 overflow-x-auto no-scrollbar scroll-smooth flex-1 min-w-0 py-0.5"
              >
                <!-- すべて (All) -->
                <button
                  type="button"
                  class="px-2.5 py-1 rounded-full text-xs font-semibold whitespace-nowrap border transition-all shrink-0 flex items-center gap-1.5"
                  :class="[
                    selectedFolder === null
                      ? 'bg-brand text-brand-fg border-brand shadow-sm'
                      : 'bg-canvas-bg text-ink border-canvas-border hover:bg-canvas-hover',
                    dragOverFolderTarget === 'All References' ? 'ring-2 ring-brand border-brand bg-brand-soft font-bold scale-105' : '',
                  ]"
                  @dragover="onFolderBookmarkDragOver({ name: 'All References', count: 0, icon: '', color: '' }, $event)"
                  @dragleave="onFolderBookmarkDragLeave({ name: 'All References', count: 0, icon: '', color: '' })"
                  @drop.prevent="onFolderBookmarkDrop({ name: 'All References', count: 0, icon: '', color: '' }, $event)"
                  @click="selectedFolder = null"
                >
                  <span>すべて</span>
                  <span class="text-[10px] font-mono opacity-80">({{ boardStore.bookmarks.length }})</span>
                </button>

                <!-- 各フォルダ -->
                <button
                  v-for="folder in visibleFolders.filter(f => f.name !== 'All References')"
                  :key="folder.name"
                  type="button"
                  class="px-2.5 py-1 rounded-full text-xs font-semibold whitespace-nowrap border transition-all flex items-center gap-1.5 shrink-0"
                  :class="[
                    selectedFolder === folder.name
                      ? 'bg-brand text-brand-fg border-brand shadow-sm ring-1 ring-brand'
                      : 'bg-canvas-bg text-ink border-canvas-border hover:bg-canvas-hover',
                    dragOverFolderTarget === folder.name ? 'ring-2 ring-brand border-brand bg-brand-soft font-bold scale-105' : '',
                  ]"
                  @dragover="onFolderBookmarkDragOver(folder, $event)"
                  @dragleave="onFolderBookmarkDragLeave(folder)"
                  @drop.prevent="onFolderBookmarkDrop(folder, $event)"
                  @click="selectedFolder = folder.name"
                >
                  <span
                    class="w-2 h-2 rounded-full shrink-0"
                    :style="{ backgroundColor: folder.color || '#6366f1' }"
                  />
                  <span>{{ folder.name }}</span>
                  <span class="text-[10px] font-mono opacity-75">
                    {{ getFolderBookmarks(folder).length }}
                  </span>
                </button>
              </div>

              <!-- スクロール右ボタン -->
              <button
                type="button"
                class="hidden sm:flex items-center justify-center w-7 h-7 rounded-lg border border-canvas-border bg-canvas-bg hover:bg-canvas-hover text-ink-muted hover:text-ink shrink-0 transition-colors"
                title="右にスクロール"
                aria-label="フォルダ一覧を右にスクロール"
                @click="scrollLibraryFolders(160)"
              >
                <ChevronRight class="w-3.5 h-3.5" />
              </button>

              <!-- 絞り込み解除ボタン -->
              <button
                v-if="selectedFolder"
                type="button"
                class="px-2 py-1 rounded-full text-xs font-semibold text-ink-muted hover:text-ink bg-canvas-bg hover:bg-canvas-hover border border-canvas-border flex items-center gap-1 transition-colors shrink-0"
                title="フォルダ絞り込みを解除"
                @click="selectedFolder = null"
              >
                <X class="w-3 h-3" />
                <span>解除</span>
              </button>
            </div>
          </section>

          <!-- 検索モード時の件数・表示切替バー -->
          <div v-if="activeSection === 'search'" class="flex items-center justify-between gap-2 px-1">
            <span class="text-xs font-semibold text-ink-muted flex items-center gap-1.5" aria-live="polite">
              <span>検索結果: <strong class="text-ink font-mono">{{ visibleBookmarks.length }}</strong> 件</span>
              <span
                v-if="searchQuery.trim() && isSemanticExpansionEnabled && predictedSuggestions.length"
                class="text-[11px] font-normal px-1.5 py-0.5 rounded bg-brand/10 text-brand flex items-center gap-1"
              >
                <Hash class="w-3 h-3 text-brand" />
                <span>関連展開中</span>
              </span>
            </span>
            <div class="flex items-center gap-0.5 p-0.5 rounded-xl border border-canvas-border-strong bg-canvas-panel" role="group" aria-label="表示形式の切り替え">
              <button
                type="button"
                class="p-1.5 rounded-lg transition-colors"
                :class="viewMode === 'grid' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                aria-label="グリッド表示"
                :aria-pressed="viewMode === 'grid'"
                @click="viewMode = 'grid'"
              >
                <LayoutGrid class="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                class="p-1.5 rounded-lg transition-colors"
                :class="viewMode === 'list' ? 'bg-brand text-brand-fg' : 'text-ink-muted hover:text-ink'"
                aria-label="リスト表示"
                :aria-pressed="viewMode === 'list'"
                @click="viewMode = 'list'"
              >
                <List class="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <!-- ブックマークカード一覧 -->
          <div role="region" aria-label="資料カード一覧">
            <!-- グリッド表示 -->
            <div v-if="viewMode === 'grid'" class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-2.5 sm:gap-3.5">
              <figure
                v-for="b in visibleBookmarks"
                :key="b.id"
                tabindex="0"
                role="button"
                draggable="true"
                :aria-label="isSelectionMode
                  ? `${b.title} の選択を切り替え`
                  : `${b.title} の詳細プレビューを開く`"
                :aria-pressed="activeSection === 'library' ? isBookmarkSelected(b.id) : undefined"
                :class="[
                  'group relative flex flex-col rounded-xl bg-canvas-card border transition-colors cursor-grab active:cursor-grabbing focus-visible:border-brand',
                  isBookmarkSelected(b.id)
                    ? 'border-brand ring-2 ring-brand/40 bg-brand-soft/20'
                    : 'border-canvas-border hover:border-brand/50',
                ]"
                @dragstart="onBookmarkDragStart($event, b)"
                @click="handleBookmarkActivate(b, $event)"
                @keydown.enter.self.prevent="handleBookmarkActivate(b, $event)"
                @keydown.space.self.prevent="handleBookmarkActivate(b, $event)"
              >
                <div class="relative aspect-square bg-canvas-sunken rounded-t-xl overflow-hidden">
                  <!-- 複数選択チェックボックス＋ソースバッジ（左側にまとめ、右上の操作メニューと重ならないようにする） -->
                  <div class="absolute top-2 left-2 flex items-center gap-1.5">
                    <button
                      v-if="activeSection === 'library' && (isSelectionMode || selectedBookmarkCount > 0)"
                      type="button"
                      class="relative z-20 shrink-0 w-6 h-6 rounded-md border flex items-center justify-center transition-all animate-scale-in"
                      :class="[
                        isBookmarkSelected(b.id)
                          ? 'bg-brand border-brand text-brand-fg opacity-100 shadow-sm'
                          : 'bg-canvas-panel/90 border-canvas-border-strong text-transparent hover:border-brand opacity-90',
                      ]"
                      :aria-label="isBookmarkSelected(b.id) ? `${b.title} の選択を解除` : `${b.title} を選択`"
                      :aria-pressed="isBookmarkSelected(b.id)"
                      @click.stop="toggleBookmarkSelection(b)"
                    >
                      <Check v-if="isBookmarkSelected(b.id)" class="w-4 h-4" />
                    </button>
                    <span
                      v-if="b.source_type === 'pixiv'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-pixiv text-white"
                    >
                      pixiv
                    </span>
                    <span
                      v-else-if="b.source_type === 'instagram'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-instagram text-white flex items-center gap-0.5"
                    >
                      <Instagram class="w-3 h-3" />
                      IG
                    </span>
                    <span
                      v-else
                      class="px-2 py-0.5 rounded text-[10px] font-medium bg-canvas-panel/90 text-ink-muted border border-canvas-border"
                    >
                      Web
                    </span>
                  </div>

                  <img
                    :src="resolveThumbnail(b.file_path)"
                    :alt="b.title"
                    class="w-full h-full object-cover pointer-events-none"
                    loading="lazy"
                  >

                  <!-- 視覚特徴マッチバッジ（検索タブ時） -->
                  <span
                    v-if="activeSection === 'search' && searchQuery.trim() && getOllamaAIMatch(b.id)"
                    class="absolute bottom-2 left-2 px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-canvas-panel/90 text-brand border border-canvas-border shadow-xs flex items-center gap-1 z-10"
                    :title="getOllamaAIMatch(b.id)?.reasons.join('\n')"
                  >
                    <ScanEye class="w-2.5 h-2.5" />
                    <span>MATCH</span>
                  </span>

                  <!-- ホバー・キーボードフォーカス時アクション -->
                  <div
                    class="hidden sm:flex absolute inset-0 bg-canvas-panel/75 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity p-2 flex-col justify-between"
                  >
                    <div class="flex justify-end pr-8">
                      <a
                        v-if="b.source_url"
                        :href="b.source_url"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="p-1.5 rounded-lg bg-canvas-raised text-ink hover:text-pixiv transition-colors"
                        title="元のページを開く"
                        :aria-label="`${b.title} の元のページを開く`"
                        @click.stop
                      >
                        <ExternalLink class="w-3.5 h-3.5" />
                      </a>
                    </div>
                    <button
                      type="button"
                      class="w-full py-1.5 rounded-lg bg-brand text-brand-fg text-[11px] font-bold hover:bg-brand-hover transition-colors flex items-center justify-center gap-1"
                      @click.stop="handlePlaceOnBoard(b)"
                    >
                      <Layers class="w-3 h-3" />
                      キャンバスへ
                    </button>
                  </div>
                </div>

                <div class="absolute top-2 right-2 z-20">
                  <BookmarkActionsMenu
                    :item="b"
                    :folders="boardStore.folders"
                    @place="handlePlaceOnBoard(b)"
                    @move="handleMoveBookmark(b, $event)"
                    @delete="handleDeleteBookmark(b)"
                  />
                </div>

                <figcaption class="p-2.5 rounded-b-xl bg-canvas-card space-y-1.5 flex-1 flex flex-col">
                  <p class="text-[11px] font-bold text-ink truncate" :title="b.title">{{ b.title }}</p>
                  <p class="text-[10px] font-medium text-ink-muted truncate flex items-center gap-1.5">
                    <span
                      class="w-2 h-2 rounded-full shrink-0"
                      :style="{ backgroundColor: folderColorByName(boardStore.folders, b.folder_name) }"
                    />
                    <span class="truncate">{{ b.author_name || b.folder_name }}</span>
                  </p>

                  <div v-if="b.ai_analysis?.palette?.length" class="flex items-center gap-1 mt-auto pt-1">
                    <button
                      v-for="(hex, idx) in b.ai_analysis.palette.slice(0, 5)"
                      :key="idx"
                      type="button"
                      class="w-3 h-3 rounded-full border border-canvas-border hover:scale-125 transition-transform"
                      :class="activeSection === 'search' && selectedColor?.toLowerCase() === hex.toLowerCase() ? 'ring-2 ring-brand scale-125' : ''"
                      :style="{ backgroundColor: hex }"
                      :title="activeSection === 'search' ? `${hex} に近い色順でソート` : `${hex} をコピー`"
                      :aria-label="activeSection === 'search' ? `カラー ${hex} でソート` : `カラーコード ${hex} をコピー`"
                      @click.stop="handleClickPaletteDot(hex)"
                    />
                  </div>
                </figcaption>
              </figure>
            </div>

            <!-- リスト表示 -->
            <div v-else class="space-y-1.5">
              <div
                v-for="b in visibleBookmarks"
                :key="b.id"
                tabindex="0"
                role="button"
                draggable="true"
                :aria-label="isSelectionMode
                  ? `${b.title} の選択を切り替え`
                  : `${b.title} の詳細プレビューを開く`"
                :aria-pressed="activeSection === 'library' ? isBookmarkSelected(b.id) : undefined"
                :class="[
                  'group relative flex items-center gap-3 p-2.5 rounded-xl bg-canvas-card border cursor-grab active:cursor-grabbing transition-colors focus-visible:border-brand',
                  isBookmarkSelected(b.id)
                    ? 'border-brand ring-2 ring-brand/40 bg-brand-soft/20'
                    : 'border-canvas-border hover:border-brand',
                ]"
                @dragstart="onBookmarkDragStart($event, b)"
                @click="handleBookmarkActivate(b, $event)"
                @keydown.enter.self.prevent="handleBookmarkActivate(b, $event)"
                @keydown.space.self.prevent="handleBookmarkActivate(b, $event)"
              >
                <!-- 複数選択チェックボックス（選択モード中 または 選択中のみ表示） -->
                <button
                  v-if="activeSection === 'library' && (isSelectionMode || selectedBookmarkCount > 0)"
                  type="button"
                  class="shrink-0 w-6 h-6 rounded-md border flex items-center justify-center transition-all animate-scale-in"
                  :class="[
                    isBookmarkSelected(b.id)
                      ? 'bg-brand border-brand text-brand-fg opacity-100 shadow-sm'
                      : 'bg-canvas-panel border-canvas-border-strong text-transparent hover:border-brand opacity-90',
                  ]"
                  :aria-label="isBookmarkSelected(b.id) ? `${b.title} の選択を解除` : `${b.title} を選択`"
                  :aria-pressed="isBookmarkSelected(b.id)"
                  @click.stop="toggleBookmarkSelection(b)"
                >
                  <Check v-if="isBookmarkSelected(b.id)" class="w-4 h-4" />
                </button>
                <img
                  :src="resolveThumbnail(b.file_path)"
                  :alt="b.title"
                  class="w-12 h-12 rounded-lg object-cover shrink-0 bg-canvas-sunken"
                  loading="lazy"
                >
                <div class="flex-1 min-w-0">
                  <div class="flex items-center gap-1.5 truncate">
                    <p class="text-xs font-semibold text-ink truncate">{{ b.title }}</p>
                    <span
                      v-if="activeSection === 'search' && searchQuery.trim() && getOllamaAIMatch(b.id)"
                      class="px-1.5 py-0.2 rounded text-[9px] font-mono font-bold bg-brand/10 text-brand shrink-0 flex items-center gap-0.5"
                      :title="getOllamaAIMatch(b.id)?.reasons.join('\n')"
                    >
                      <ScanEye class="w-2.5 h-2.5" />
                      <span>MATCH</span>
                    </span>
                  </div>
                  <p class="text-[11px] text-ink-subtle truncate flex items-center gap-1.5">
                    <span
                      class="w-2 h-2 rounded-full shrink-0"
                      :style="{ backgroundColor: folderColorByName(boardStore.folders, b.folder_name) }"
                    />
                    <span class="capitalize">{{ b.source_type }}</span> ·
                    <span class="truncate">{{ b.author_name || b.folder_name }}</span>
                  </p>
                </div>

                <div v-if="b.ai_analysis?.palette?.length" class="hidden sm:flex items-center gap-1 shrink-0">
                  <button
                    v-for="(hex, idx) in b.ai_analysis.palette.slice(0, 5)"
                    :key="idx"
                    type="button"
                    class="w-3 h-3 rounded-full border border-canvas-border hover:scale-125 transition-transform"
                    :style="{ backgroundColor: hex }"
                    :title="activeSection === 'search' ? `${hex} に近い色順でソート` : `${hex} をコピー`"
                    @click.stop="handleClickPaletteDot(hex)"
                  />
                </div>

                <a
                  v-if="b.source_url"
                  :href="b.source_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="p-1.5 rounded-lg text-ink-subtle hover:text-pixiv transition-colors shrink-0"
                  aria-label="元のページを開く"
                  @click.stop
                >
                  <ExternalLink class="w-3.5 h-3.5" />
                </a>
                <BookmarkActionsMenu
                  :item="b"
                  :folders="boardStore.folders"
                  @place="handlePlaceOnBoard(b)"
                  @move="handleMoveBookmark(b, $event)"
                  @delete="handleDeleteBookmark(b)"
                />
                <button
                  type="button"
                  class="px-3 py-1.5 rounded-lg bg-brand text-brand-fg text-[11px] font-bold hover:bg-brand-hover transition-colors shrink-0"
                  @click.stop="handlePlaceOnBoard(b)"
                >
                  キャンバスへ
                </button>
              </div>
            </div>

            <!-- 空状態 -->
            <div
              v-if="boardStore.hasLoadedBookmarks && !boardStore.bookmarkLoadFailed && !visibleBookmarks.length"
              class="py-16 text-center space-y-3 bg-canvas-panel rounded-2xl border border-canvas-border"
            >
              <Bookmark class="w-8 h-8 text-ink-subtle mx-auto" />
              <p class="text-sm font-semibold text-ink">
                {{ boardStore.bookmarks.length ? '条件に一致する資料がありません' : 'ライブラリは空です' }}
              </p>
              <p class="text-xs text-ink-muted">
                {{ boardStore.bookmarks.length ? '検索キーワードやフィルタ条件を変更してください' : '上の入力欄にURLを貼り付けるか、pixivから取り込んでください' }}
              </p>
              <button
                v-if="boardStore.bookmarks.length"
                type="button"
                class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-brand text-brand-fg text-xs font-bold hover:bg-brand-hover transition-colors"
                @click="resetFilters"
              >
                <RotateCcw class="w-3.5 h-3.5" />
                絞り込みをリセット
              </button>
              <NuxtLink
                v-else
                to="/view"
                class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-pixiv text-white text-xs font-bold hover:bg-pixiv-hover transition-colors"
              >
                <Compass class="w-3.5 h-3.5" />
                pixivで作品を探す
              </NuxtLink>
            </div>
          </div>
        </div>
        </template>
      </main>
    </div>

    <!-- ライブラリ複数選択の一括アクションバー（スクロール追従フローティングドック） -->
    <div
      v-if="activeSection === 'library' && selectedBookmarkCount > 0"
      class="fixed bottom-4 sm:bottom-6 inset-x-0 z-40 flex justify-center px-3 sm:px-4 pointer-events-none pb-safe"
    >
      <div
        class="pointer-events-auto flex flex-wrap items-center justify-center gap-2 sm:gap-3 floating-bar px-3 sm:px-4 py-2 rounded-2xl shadow-pop animate-slide-up max-w-full border border-brand/40 bg-canvas-panel/95 backdrop-blur-md"
        role="toolbar"
        aria-label="選択した資料の一括操作"
      >
        <span class="text-xs font-bold text-brand flex items-center gap-1.5 shrink-0" aria-live="polite">
          <CheckSquare2 class="w-4 h-4" />
          {{ selectedBookmarkCount }} 件選択中
        </span>

        <button
          type="button"
          class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-canvas-bg border border-canvas-border-strong text-ink hover:bg-canvas-hover transition-colors"
          @click="selectAllVisibleBookmarks"
        >
          {{ allVisibleSelected ? '選択を解除' : 'すべて選択' }}
        </button>

        <div class="h-4 w-px bg-canvas-border hidden sm:block" />

        <template v-if="!isBulkDeleteConfirming">
          <label class="relative flex items-center shrink-0">
            <FolderInput class="absolute left-2.5 w-3.5 h-3.5 text-brand pointer-events-none" />
            <select
              v-model="bulkMoveTarget"
              class="appearance-none bg-canvas-bg border border-canvas-border-strong rounded-lg pl-8 pr-7 py-1.5 text-[11px] font-semibold text-ink focus:outline-none focus:border-brand cursor-pointer disabled:opacity-50 max-w-[170px]"
              aria-label="選択した資料の移動先フォルダ"
              :disabled="isBulkBusy"
              @change="handleBulkMove"
            >
              <option value="">フォルダへ移動...</option>
              <option v-for="folder in boardStore.folders" :key="folder.name" :value="folder.name">
                {{ formatFolderLabel(folder.name) }}
              </option>
            </select>
            <ChevronDown class="absolute right-2 w-3.5 h-3.5 text-ink-muted pointer-events-none" />
          </label>

          <button
            type="button"
            class="px-2.5 py-1.5 rounded-lg text-[11px] font-bold bg-brand text-brand-fg hover:bg-brand-hover disabled:opacity-50 transition-colors flex items-center gap-1 shrink-0 shadow-sm"
            :disabled="isBulkBusy"
            @click="handleBulkPlaceOnBoard"
          >
            <Layers class="w-3.5 h-3.5" />
            キャンバスへ
          </button>

          <button
            type="button"
            class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-danger-soft/70 text-danger hover:bg-danger-soft disabled:opacity-50 transition-colors flex items-center gap-1 shrink-0"
            :disabled="isBulkBusy"
            @click="isBulkDeleteConfirming = true"
          >
            <Trash2 class="w-3.5 h-3.5" />
            削除
          </button>

          <button
            type="button"
            class="px-2 py-1.5 rounded-lg text-[11px] font-semibold text-ink-muted hover:text-ink hover:bg-canvas-hover transition-colors flex items-center gap-1 shrink-0"
            @click="clearSelection"
          >
            <X class="w-3.5 h-3.5" />
            解除
          </button>
        </template>

        <template v-else>
          <span class="text-[11px] font-semibold text-danger shrink-0">
            {{ selectedBookmarkCount }} 件をライブラリから削除しますか？
          </span>
          <button
            type="button"
            class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-canvas-bg border border-canvas-border-strong text-ink hover:bg-canvas-hover transition-colors shrink-0"
            :disabled="isBulkBusy"
            @click="isBulkDeleteConfirming = false"
          >
            キャンセル
          </button>
          <button
            type="button"
            class="px-3 py-1.5 rounded-lg text-[11px] font-bold bg-danger text-white hover:opacity-90 disabled:opacity-50 transition-opacity shrink-0 shadow-sm"
            :disabled="isBulkBusy"
            @click="handleBulkDelete"
          >
            {{ isBulkBusy ? '削除中...' : '削除する' }}
          </button>
        </template>
      </div>
    </div>

    <QuickLookModal />
  </div>
</template>
