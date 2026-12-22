import { computed } from 'vue'
import { FolderOpen, Compass, Layers } from 'lucide-vue-next'
import { useAuthStore } from '~/stores/authStore'
import { useBoardStore } from '~/stores/boardStore'

/** ヘッダーとモバイルメニューで現在地、デモ、ボードの遷移先を共有する。 */
export function useWorkspaceNav() {
  const route = useRoute()
  const boardStore = useBoardStore()
  const auth = useAuthStore()
  const currentSection = computed(() => {
    const path = route.path
    if (path === '/' && route.query.top === '1') return null
    if (path === '/') return auth.isAuthenticated || route.query.demo === '1' || route.query.demo === 'true' ? 'manager' : null
    if (path.startsWith('/view')) return 'view'
    if (path.startsWith('/board') || path.startsWith('/canvas')) return 'canvas'
    return null
  })

  const navItems = computed(() => [
    { key: 'manager', label: 'Manager', icon: FolderOpen, to: auth.isAuthenticated ? '/' : '/?demo=1' },
    { key: 'view', label: 'View (pixiv)', icon: Compass, to: '/view' },
    {
      key: 'canvas',
      label: 'Canvas',
      icon: Layers,
      to: boardStore.currentBoard ? `/board/${boardStore.currentBoard.id}` : '/canvas',
    },
  ])
  return { currentSection, navItems }
}
