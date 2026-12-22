<script setup lang="ts">
import { ArrowRight, ArrowUpRight, LogIn } from 'lucide-vue-next'
import RefWordmark from '~/components/ui/RefWordmark.vue'
import LensGeometry from './LensGeometry.vue'
import FeatureGlyph from './FeatureGlyph.vue'

defineProps<{ authenticated: boolean }>()

const emit = defineEmits<{
  (event: 'open-library'): void
  (event: 'open-auth'): void
}>()

const features = [
  {
    name: 'collect',
    code: '01 / LIBRARY',
    title: '資料を整理する',
    description: '画像をフォルダやタグで整理。配色やキーワードから瞬時に引き出せます。',
    to: '/?demo=1',
  },
  {
    name: 'search',
    code: '02 / DISCOVER',
    title: 'pixivで探す',
    description: '気になる作品をブラウズし、その場でコレクションへストックできます。',
    to: '/view',
  },
  {
    name: 'canvas',
    code: '03 / CANVAS',
    title: '並べて見比べる',
    description: '無限キャンバスに資料を自在に配置。拡大・反転・グレースケール比較にも対応。',
    to: '/canvas',
  },
] as const
</script>

<template>
  <div class="landing">
    <section class="cover" aria-labelledby="hero-main-title">
      <div class="cover-inner">
        <LensGeometry class="sculpture" />
        <div class="copy">
          <p class="kicker"><span aria-hidden="true" />Illustration Reference Tool</p>
          <h1 id="hero-main-title">
            <span class="sr-only">RefLens.io</span>
            <RefWordmark class="w-full" />
          </h1>
          <p class="statement">イラスト資料を、ひとつの場所に。</p>
          <p class="description">
            参考画像を集めて、整理して、見比べる。<br>
            創作を支える無料の無限キャンバスツール。
          </p>
          <div class="actions">
            <button
              id="landing-demo-button"
              type="button"
              :aria-describedby="authenticated ? undefined : 'landing-demo-note'"
              @click="emit('open-library')"
            >
              {{ authenticated ? 'ライブラリを開く' : 'デモを体験する' }} <ArrowRight :size="19" aria-hidden="true" />
            </button>
            <button v-if="authenticated" type="button" @click="navigateTo('/canvas')">
              キャンバスを開く <ArrowUpRight :size="17" aria-hidden="true" />
            </button>
            <button v-else type="button" @click="emit('open-auth')">
              <LogIn :size="17" aria-hidden="true" />ログイン / 無料登録
            </button>
          </div>
          <p v-if="!authenticated" id="landing-demo-note" class="mt-3 text-xs font-medium">登録なしでデモをお試しいただけます。</p>
        </div>
      </div>
    </section>

    <section class="features" aria-label="主な機能を試す">
      <NuxtLink
        v-for="(feature, idx) in features"
        :key="feature.name"
        :to="authenticated && feature.name === 'collect' ? '/' : feature.to"
        class="feature group"
      >
        <FeatureGlyph :name="feature.name" class="glyph text-brand" :style="{ '--glyph-delay': `${idx * -1.8}s` }" />
        <span>
          <span class="block font-mono text-[11px] font-semibold tracking-[0.12em] text-brand mb-1">
            {{ feature.code }}
          </span>
          <span class="flex items-center gap-2 font-bold text-lg tracking-tight">
            {{ feature.title }}
            <ArrowUpRight class="text-brand transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" :size="18" aria-hidden="true" />
          </span>
          <span class="mt-1.5 block text-[13px] leading-6 text-ink-muted">{{ feature.description }}</span>
        </span>
      </NuxtLink>
    </section>

    <footer class="flex flex-wrap items-center justify-between gap-x-6 border-t border-canvas-border text-xs text-ink-muted">
      <nav class="flex flex-wrap gap-x-5 font-semibold" aria-label="RefLens.io の詳しい情報">
        <NuxtLink to="/about">サイトについて</NuxtLink>
        <NuxtLink to="/help">使い方</NuxtLink>
        <NuxtLink to="/privacy">プライバシーポリシー</NuxtLink>
        <NuxtLink to="/terms">利用上の注意</NuxtLink>
      </nav>
      <small class="text-xs font-medium">© RefLens.io</small>
    </footer>
  </div>
</template>

<style scoped>
.landing {
  --signal: #4338ca;
  background: var(--surface-panel);
  display: flex;
  min-height: 100%;
  flex-direction: column;
}
.dark .landing { --signal: #2e2682; }
.cover {
  position: relative;
  display: grid;
  flex: 1;
  isolation: isolate;
  overflow: hidden;
  background: var(--signal);
  color: white;
}
.cover-inner {
  width: min(100%, 1680px);
  min-height: clamp(510px, 43vw, 768px);
  margin: auto;
  position: relative;
  display: flex;
  align-items: center;
  padding: 64px min(6vw, 100px);
}
.sculpture {
  position: absolute;
  z-index: 0;
  width: 51%;
  right: 2%;
  overflow: visible;
}
.copy { width: min(44%, 650px); }
.kicker {
  display: flex;
  align-items: center;
  gap: 12px;
  font: 600 clamp(11px, .88vw, 15px)/1.2 'JetBrains Mono', monospace;
  letter-spacing: .1em;
  text-transform: uppercase;
  margin-bottom: clamp(22px, 2vw, 38px);
}
.kicker span {
  width: 35px;
  height: 1.1em;
  transform: skew(-26deg);
  margin-left: 4px;
  background: repeating-linear-gradient(to right, white 0 5px, transparent 5px 10px);
}
.statement {
  font-size: clamp(20px, 2.05vw, 36px);
  font-weight: 800;
  letter-spacing: .035em;
  margin-top: clamp(24px, 2.3vw, 42px);
  line-height: 1.5;
}
.description {
  margin-top: 12px;
  font-size: clamp(14px, 1.09vw, 18px);
  font-weight: 500;
  line-height: 1.9;
}
.actions { display: flex; gap: 14px; margin-top: clamp(28px, 2.6vw, 48px); }
.actions button {
  border: 1.5px solid white;
  border-radius: 5px;
  height: clamp(50px, 3.9vw, 62px);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 0 clamp(15px, 1.7vw, 32px);
  font-size: clamp(14px, 1.06vw, 18px);
  font-weight: 700;
  transition: background .18s;
}
.actions button:first-child { background: white; color: var(--signal); gap: 24px; }
.actions button:hover { background: #ffffff20; }
.actions button:first-child:hover { background: #eef2ff; }
.actions button:focus-visible { outline: 2px solid white; outline-offset: 4px; }
.features {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin: auto;
  width: min(100%, 1680px);
  padding: clamp(30px, 3.4vw, 64px) min(4vw, 68px);
}
.feature {
  display: flex;
  align-items: center;
  gap: min(1.6vw, 26px);
  text-align: left;
  padding: 10px min(2.5vw, 42px);
}
.feature + .feature { border-left: 1px solid var(--border-subtle); }
.glyph { width: clamp(62px, 6vw, 105px); flex: none; }
@media (min-width: 901px) {
  .feature { align-items: flex-start; }
  .glyph { margin-top: 1rem; }
}
.feature:hover { color: var(--accent-default); }
@media (prefers-reduced-motion: no-preference) {
  @keyframes glyphFloat {
    0%, 100% { transform: translateY(0) rotate(0deg); }
    50% { transform: translateY(-4px) rotate(-1.5deg); }
  }
  .glyph {
    animation: glyphFloat 5.4s ease-in-out infinite;
    animation-delay: var(--glyph-delay, 0s);
  }
  .actions button, .actions button svg {
    transition: transform .28s cubic-bezier(.2, .9, .25, 1.45), background .18s;
  }
  .actions button:hover { transform: translateY(-2px); }
  .actions button:first-child:hover svg { transform: translateX(4px); }
  .actions button:active { transform: scale(.97); }
}
footer { padding: 10px 6% max(10px, env(safe-area-inset-bottom)); }
footer a { display: inline-flex; align-items: center; min-height: 44px; }
footer a:hover { text-decoration: underline; color: var(--accent-default); }

@media (max-width: 1100px) {
  .cover-inner { padding-inline: 4%; }
  .copy { width: 49%; }
  .sculpture { width: 49%; right: 0; }
  .actions { gap: 10px; }
  .actions button { font-size: 13px; padding-inline: 12px; }
  .actions button:first-child { gap: 12px; }
  .features { padding-inline: 2%; }
  .feature { padding-inline: 2vw; }
}
@media (max-width: 900px) {
  .feature { align-items: start; flex-direction: column; gap: 10px; }
  .description { font-size: 13px; }
}
@media (max-width: 767px) {
  .cover-inner { padding: 36px 6% 34px; flex-direction: column; }
  .copy { display: contents; }
  .sculpture { position: relative; width: min(91%, 380px); order: 1; margin: 22px auto; }
  .kicker { font-size: 10px; margin-bottom: 16px; }
  h1 { width: min(94%, 380px); }
  .statement, .description, .actions, #landing-demo-note { order: 2; text-align: center; }
  .statement { margin-top: 0; font-size: clamp(16px, 5.1vw, 25px); }
  .description { margin-top: 8px; font-size: clamp(13px, 3.5vw, 15px); }
  .actions { width: min(100%, 400px); margin-top: 22px; }
  .actions button { flex: 1; padding-inline: 0; font-size: clamp(12px, 3.4vw, 14px); gap: 6px; height: 48px; }
  .features { grid-template-columns: 1fr; padding: 4px 6%; }
  .feature { flex-direction: row; align-items: center; padding: 24px 0; gap: 20px; }
  .feature + .feature { border: 0; border-top: 1px solid var(--border-subtle); }
  footer small { padding-block: 12px; }
}
@media (max-width: 360px) {
  .actions { flex-direction: column; }
  .actions button { flex: auto; font-size: 14px; }
}
</style>
