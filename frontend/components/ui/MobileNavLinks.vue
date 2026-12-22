<script setup lang="ts">
import { HelpCircle, Info } from 'lucide-vue-next'
import { useWorkspaceNav } from '~/composables/useWorkspaceNav'
import { useMobileNav } from '~/composables/useMobileNav'

withDefaults(defineProps<{
  showSiteLinks?: boolean
}>(), {
  showSiteLinks: false,
})

const emit = defineEmits<{
  (e: 'navigate'): void
}>()

const route = useRoute()
const { currentSection, navItems } = useWorkspaceNav()
const mobileNav = useMobileNav()

function handleSelect() {
  mobileNav.close()
  emit('navigate')
}

function openSiteInfoModal() {
  handleSelect()
  window.dispatchEvent(new CustomEvent('reflens:open-site-info', { detail: 'about' }))
}
</script>

<template>
  <div class="space-y-1.5">
    <nav class="space-y-1" aria-label="メインナビゲーション">
      <NuxtLink
        v-for="item in navItems"
        :key="item.key"
        :to="item.to"
        class="w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm transition-colors"
        :class="currentSection === item.key
          ? 'text-brand font-bold bg-brand-soft ring-1 ring-inset ring-brand/30'
          : 'text-ink hover:bg-canvas-hover font-semibold'"
        :aria-current="currentSection === item.key ? 'page' : undefined"
        @click="handleSelect"
      >
        <component
          :is="item.icon"
          class="w-4 h-4 shrink-0"
          :class="currentSection === item.key ? 'text-brand' : 'text-ink-muted'"
        />
        <span class="truncate">{{ item.label }}</span>
      </NuxtLink>

      <!-- 使い方・ヘルプ専用ページへのリンク -->
      <NuxtLink
        to="/help"
        class="w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm transition-colors"
        :class="route.path === '/help'
          ? 'text-brand font-bold bg-brand-soft ring-1 ring-inset ring-brand/30'
          : 'text-ink hover:bg-canvas-hover font-semibold'"
        :aria-current="route.path === '/help' ? 'page' : undefined"
        @click="handleSelect"
      >
        <HelpCircle class="w-4 h-4 shrink-0" :class="route.path === '/help' ? 'text-brand' : 'text-ink-muted'" />
        <span class="truncate">使い方・ヘルプ</span>
      </NuxtLink>
    </nav>

    <!-- サイト情報・ポリシーへのリンク -->
    <NuxtLink
      v-if="showSiteLinks"
      to="/help#help-site"
      class="w-full flex items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-xs font-bold text-ink bg-canvas-bg hover:bg-canvas-hover border border-canvas-border-strong transition-colors"
      @click="handleSelect"
    >
      <span class="flex items-center gap-2.5">
        <Info class="w-4 h-4 text-brand shrink-0" />
        <span>サイト情報・規約</span>
      </span>
      <span class="text-[10px] font-mono font-semibold text-ink-muted">詳細</span>
    </NuxtLink>
  </div>
</template>
