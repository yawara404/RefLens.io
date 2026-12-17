import { useBoardStore } from '~/stores/boardStore'
import { useAuthStore } from '~/stores/authStore'

/**
 * ログイン / ログアウトでユーザーが変わったときに、ボードとライブラリを読み直す。
 *
 * バックエンドはユーザー ID で絞り込むため、切り替え直後に古いデータが残ると
 * 「保存したはずが見つからない」状態になる。authStore はイベントを投げるだけで、
 * 実際の再取得はここに集約する（ストア同士を直接依存させないため）。
 */
export default defineNuxtPlugin({
  name: 'board-refresh',
  dependsOn: ['api-auth'],
  setup() {
    const boardStore = useBoardStore()
    const auth = useAuthStore()
    const router = useRouter()
    let accountId = auth.user?.id

    async function reload() {
      const nextAccountId = auth.user?.id
      const accountChanged = accountId !== nextAccountId
      accountId = nextAccountId
      const onBoard = router.currentRoute.value.name === 'board-id'
      if (accountChanged) boardStore.resetWorkspace()

      await Promise.all([
        boardStore.fetchBookmarks(),
        boardStore.fetchFolders(),
        onBoard && accountChanged ? router.replace('/canvas') : Promise.resolve(),
      ])
      const currentRoute = router.currentRoute.value.name
      if (!onBoard && currentRoute !== 'board-id' && currentRoute !== 'canvas' && auth.user?.id === nextAccountId) {
        await boardStore.loadFirstBoard()
      }
    }

    window.addEventListener('reflens:auth-changed', reload)
  },
})
