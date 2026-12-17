<script setup lang="ts">
import { ArrowRight, Bookmark, FolderOpen, Layers, LogIn } from 'lucide-vue-next'

const emit = defineEmits<{
  (event: 'explore-demo'): void
  (event: 'open-auth'): void
}>()

const features = [
  {
    icon: Bookmark,
    title: '気になる資料を集める',
    description: 'pixivやWebで見つけた画像、手元の画像ファイルをひとつのライブラリにまとめます。',
  },
  {
    icon: FolderOpen,
    title: 'フォルダとタグで探す',
    description: '作品ごとのフォルダや「ポーズ」「配色」などのタグから、使いたい資料を取り出せます。',
  },
  {
    icon: Layers,
    title: 'キャンバスで見比べる',
    description: '複数の画像を並べ、拡大・反転・白黒表示で構図や明暗を確認できます。',
  },
]
</script>

<template>
  <div class="mx-auto w-full max-w-5xl space-y-4 py-2 sm:space-y-5 sm:py-4">
    <section
      class="relative grid items-center gap-6 rounded-2xl border border-canvas-border-strong bg-canvas-panel px-5 py-6 shadow-card sm:px-7 sm:py-8 lg:grid-cols-[1.55fr_1fr] lg:gap-7 lg:px-8 xl:px-10 xl:py-10"
      aria-labelledby="hero-main-title"
    >
      <div class="min-w-0">
        <h1 id="hero-main-title" class="text-[1.65rem] font-extrabold leading-[1.35] tracking-tight text-ink sm:text-3xl xl:text-4xl">
          <span class="inline-block">イラストの</span><span class="inline-block">参考資料を、</span><br>
          <span class="text-brand"><span class="inline-block">ひとつの</span><span class="inline-block">無限キャンバスに。</span></span>
        </h1>
        <p class="mt-3 max-w-lg text-sm leading-relaxed text-ink-muted sm:mt-4 sm:text-base">
          Webや手元の画像をまとめて、描くときに必要な資料をすぐに見比べられる無料のWebツールです。
        </p>

        <div class="mt-5 grid max-w-sm gap-2 min-[420px]:flex min-[420px]:max-w-none min-[420px]:flex-wrap sm:mt-6">
          <button
            id="landing-demo-button"
            type="button"
            aria-describedby="landing-demo-note"
            class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-brand px-4 py-2 text-sm font-bold text-brand-fg shadow-sm transition-colors hover:bg-brand-hover"
            @click="emit('explore-demo')"
          >
            デモを体験する <ArrowRight class="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border border-canvas-border-strong bg-canvas-card px-4 py-2 text-sm font-semibold text-ink transition-colors hover:bg-canvas-hover"
            @click="emit('open-auth')"
          >
            <LogIn class="h-4 w-4" aria-hidden="true" /> ログイン / 無料登録
          </button>
        </div>
        <p id="landing-demo-note" class="mt-2 text-xs leading-relaxed text-ink-muted">登録せずに、資料の一覧と検索を試せます。</p>
      </div>

      <figure class="hidden min-w-0 rounded-xl border border-canvas-border-strong bg-canvas-card p-3 lg:block" aria-labelledby="landing-illustration-label">
        <figcaption id="landing-illustration-label" class="flex items-center gap-1.5 pb-2 text-xs font-semibold text-ink-muted">
          <Layers class="h-3.5 w-3.5" aria-hidden="true" /> キャンバスの配置イメージ
        </figcaption>
        <div class="grid grid-cols-[1.15fr_1fr] gap-2 rounded-lg border border-canvas-border bg-canvas-sunken p-3" aria-hidden="true">
          <div class="row-span-2 flex min-h-24 items-end rounded-md border border-brand/30 bg-brand-soft p-2.5 text-xs font-semibold text-brand">ポーズ</div>
          <div class="flex min-h-12 items-end rounded-md border border-canvas-border-strong bg-canvas-panel p-2 text-xs font-semibold text-ink-muted">衣装</div>
          <div class="flex min-h-12 flex-col justify-end gap-1 rounded-md border border-canvas-border-strong bg-canvas-panel p-2 text-xs font-semibold text-ink-muted">
            配色
            <span class="flex gap-1">
              <span class="h-2.5 w-3.5 rounded-sm bg-[#365685]" />
              <span class="h-2.5 w-3.5 rounded-sm bg-[#8cafd2]" />
              <span class="h-2.5 w-3.5 rounded-sm bg-[#ce9f82]" />
            </span>
          </div>
        </div>
      </figure>
    </section>

    <section class="grid grid-cols-1 gap-2.5 lg:grid-cols-3 lg:gap-3" aria-label="RefLens.io の主な機能">
      <div v-for="feature in features" :key="feature.title" class="rounded-xl border border-canvas-border bg-canvas-panel p-3.5 sm:p-4">
        <h2 class="flex items-center gap-2 text-sm font-bold text-ink">
          <component :is="feature.icon" class="h-4 w-4 shrink-0 text-brand" aria-hidden="true" />
          {{ feature.title }}
        </h2>
        <p class="mt-1.5 text-[.8125rem] leading-relaxed text-ink-muted">{{ feature.description }}</p>
      </div>
    </section>

    <nav class="flex flex-wrap gap-x-5 text-xs font-semibold text-ink-muted" aria-label="RefLens.io の詳しい情報">
      <NuxtLink to="/about" class="inline-flex min-h-11 items-center hover:text-brand hover:underline">サイトについて</NuxtLink>
      <NuxtLink to="/help" class="inline-flex min-h-11 items-center hover:text-brand hover:underline">資料整理とキャンバスの使い方</NuxtLink>
    </nav>
  </div>
</template>
