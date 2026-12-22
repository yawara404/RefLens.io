<script setup lang="ts">
import { computed, watch } from 'vue'
import RefCompass from './RefCompass.vue'
import { Menu, X, HelpCircle, Keyboard } from 'lucide-vue-next'
import { useWorkspaceNav } from '~/composables/useWorkspaceNav'
import { useBoardStore } from '~/stores/boardStore'
import { useHelpStore } from '~/stores/helpStore'
import { useMobileNav } from '~/composables/useMobileNav'
import ThemeToggle from '~/components/ui/ThemeToggle.vue'
import AuthButton from '~/components/ui/AuthButton.vue'
import MobileNavLinks from '~/components/ui/MobileNavLinks.vue'

const route = useRoute()
const boardStore = useBoardStore()
const { currentSection, navItems } = useWorkspaceNav()
const helpStore = useHelpStore()
const mobileNav = useMobileNav()

/** ページ独自のサイドメニューを持たないページ（/board, /account, /about 等）ではヘッダー側でモバイルナビドロワーを描画 */
const hasStandaloneDrawer = computed(() => {
  const path = route.path
  return path !== '/' && !path.startsWith('/view')
})

function handleMobileToggle() {
  mobileNav.toggle()
  if (mobileNav.isOpen.value) {
    boardStore.isBrowserOpen = false
  }
}

/**
 * ロゴクリック時の挙動。
 * - 別ページにいるとき: NuxtLink に任せてトップ（/）へ遷移する
 * - すでにトップページにいるとき: 同じ URL への遷移ではスクロールが戻らないため、
 *   ページ先頭までスクロールを戻す（メインスクロール領域 + window の両方）
 */
function handleLogoClick() {
  mobileNav.close()
  if (route.path !== '/') return

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const behavior: ScrollBehavior = reduceMotion ? 'auto' : 'smooth'

  document.getElementById('main-content')?.scrollTo({ top: 0, behavior })
  window.scrollTo({ top: 0, behavior })
}

watch(() => route.fullPath, () => {
  mobileNav.close()
})
</script>

<template>
  <header class="flex md:grid md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] h-14 shrink-0 items-center justify-between gap-2 border-b border-canvas-border bg-canvas-panel px-3 md:px-3 lg:px-5 sticky top-0 z-40 select-none">
    <!-- 左: ハンバーガーメニュー（モバイル）+ ロゴ -->
    <div class="flex items-center gap-2 min-w-0 md:justify-self-start">
      <button
        type="button"
        class="md:hidden p-1.5 -ml-1 rounded-lg text-ink-muted hover:text-ink hover:bg-canvas-hover transition-colors shrink-0"
        :aria-expanded="mobileNav.isOpen.value"
        :aria-label="mobileNav.isOpen.value ? 'メニューを閉じる' : 'メニューを開く'"
        @click="handleMobileToggle"
      >
        <X v-if="mobileNav.isOpen.value" class="w-5 h-5" />
        <Menu v-else class="w-5 h-5" />
      </button>

      <NuxtLink
        to="/"
        class="flex items-center gap-2.5 min-w-0 group"
        aria-label="RefLens.io ホーム"
        title="トップへ戻る"
        @click="handleLogoClick"
      >
        <RefCompass class="w-[28px] sm:w-[30px] text-brand transition-transform duration-200 group-hover:scale-[1.04]" />
        <span class="text-lg sm:text-[19px] font-bold tracking-[-0.03em] text-ink">RefLens<span class="text-brand">.io</span></span>
      </NuxtLink>
    </div>

    <!-- 中央: 3構成ナビゲーション（左右要素の幅に左右されず画面中央に固定配置） -->
    <nav class="workspace-nav hidden md:flex md:justify-self-center self-stretch gap-3 lg:gap-10" aria-label="メインナビゲーション">
      <NuxtLink
        v-for="item in navItems"
        :key="item.key"
        :to="item.to"
        class="flex items-center justify-center gap-2 border-b-[2.5px] pt-[2.5px] px-1.5 text-[13px] font-bold tracking-tight transition-colors whitespace-nowrap"
        :class="currentSection === item.key
          ? 'border-brand text-brand'
          : 'border-transparent text-ink-muted hover:text-ink'"
        :aria-current="currentSection === item.key ? 'page' : undefined"
      >
        <component :is="item.icon" class="w-4 h-4 shrink-0" />
        <span>{{ item.label }}</span>
      </NuxtLink>
    </nav>

    <div class="flex items-center justify-self-end gap-0.5 lg:gap-1 shrink-0 md:justify-self-end">
      <!-- キーボードショートカット一覧モーダル呼び出し -->
      <button
        type="button"
        class="hidden lg:inline-flex p-2.5 rounded-lg text-ink hover:text-brand hover:bg-canvas-hover transition-colors select-none"
        title="キーボードショートカット（?）"
        aria-label="キーボードショートカット一覧を開く"
        @click="helpStore.toggle()"
      >
        <Keyboard class="w-[18px] h-[18px]" />
      </button>

      <ThemeToggle />

      <NuxtLink
        to="/help"
        class="hidden min-[365px]:block p-2 sm:p-2.5 rounded-lg transition-colors"
        :class="route.path === '/help' ? 'text-brand bg-brand-soft' : 'text-ink hover:text-brand hover:bg-canvas-hover'"
        title="使い方・操作ガイド（ヘルプ）"
        aria-label="使い方・操作ガイド（ヘルプ）"
      >
        <HelpCircle class="w-[18px] h-[18px]" />
      </NuxtLink>
      <AuthButton class="ml-1 lg:ml-3" />
    </div>
  </header>

  <!-- サイドバーを持たないページ（/account, /about 等）向けのモバイルハンバーガードロワー -->
  <template v-if="hasStandaloneDrawer && mobileNav.isOpen.value">
    <aside
      class="md:hidden fixed inset-x-0 top-14 bottom-0 z-40 w-full h-[calc(100dvh-3.5rem)] bg-canvas-panel border-t border-canvas-border p-4 flex flex-col gap-3 overflow-y-auto overscroll-contain shadow-pop"
      aria-label="モバイルメニュー"
    >
      <MobileNavLinks :show-site-links="true" />
    </aside>
  </template>
</template>
