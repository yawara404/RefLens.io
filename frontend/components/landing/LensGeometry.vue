<script setup lang="ts">
import { ref, shallowRef, watch, onMounted } from 'vue'
import { Euler, Matrix4, Vector3 } from 'three'
import { useDocumentVisibility, useElementVisibility, usePreferredReducedMotion, useRafFn } from '@vueuse/core'
import { Pause, Play } from 'lucide-vue-next'

const container = ref<HTMLElement>()
const visible = useElementVisibility(container)
const pageVisibility = useDocumentVisibility()
const motion = usePreferredReducedMotion()
const paused = ref(false)

// 21枚の光学フレーム断面を3D空間上の進行波と連続ツイストで自動投影する（ホバー不要の自律モーション）
const phaseOffset = useState('lens-twist', () => (Math.random() - 0.5) * 0.18)
const count = 21
const inks = ['#a5b4fc', '#c7d2fe', '#e0e7ff', '#ffffff']
const rotation = new Matrix4()
const vertex = new Vector3()
const angles = new Euler(0, 0, 0, 'ZYX')

function project(time: number) {
  const pitch = 0.31 + 0.14 * Math.sin(time * 0.52)
  const yaw = -0.53 + 0.22 * Math.sin(time * 0.36 + 0.8)
  const roll = -0.08 + 0.06 * Math.cos(time * 0.44)
  rotation.makeRotationFromEuler(angles.set(pitch, yaw, roll))

  return Array.from({ length: count }, (_, i) => {
    const t = i / (count - 1)
    const wave = t * 2 * Math.PI - time * 1.05
    const lift = 112 * Math.sin(wave) - 76 * (t - 0.5)
    const twist = 0.1 + 3.62 * t + time * 0.48 + 0.24 * Math.sin(time * 0.68 - t * 2.1) + phaseOffset.value
    const size = (107 + 53 * Math.sin(t * Math.PI)) * (1 + 0.035 * Math.cos(time * 0.82 - t * 2.8))
    const corners = []
    for (let j = 0; j < 4; j++) {
      const angle = twist + j * Math.PI / 2
      vertex.set((t - 0.5) * 738, lift + size * Math.cos(angle), size * Math.sin(angle))
      vertex.applyMatrix4(rotation)
      corners.push(vertex.x.toFixed(1) + ',' + vertex.y.toFixed(1))
    }
    return corners.join(' ')
  })
}

const slices = shallowRef(project(0))
const reticleAngle = ref(0)
let elapsed = 0

const { pause, resume } = useRafFn(({ delta }) => {
  const dt = Math.min(delta, 80) / 1000
  elapsed += dt
  slices.value = project(elapsed)
  reticleAngle.value = Math.sin(elapsed * 0.45) * 18
}, { immediate: false, fpsLimit: 48 })

function syncPlayback() {
  if (visible.value && pageVisibility.value === 'visible' && !paused.value) resume()
  else pause()
}

onMounted(() => {
  paused.value = motion.value === 'reduce'
  syncPlayback()
})

watch(motion, (value) => {
  paused.value = value === 'reduce'
})

watch([visible, pageVisibility, paused], syncPlayback, { immediate: true })
</script>

<template>
  <div ref="container">
    <svg class="w-full overflow-visible" viewBox="0 0 820 650" fill="none" aria-hidden="true">
      <defs>
        <pattern id="lens-dots" width="7" height="7" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r=".95" fill="#c7d2fe" />
        </pattern>
        <path id="sight" d="M-8 0H8M0 -8V8" stroke="white" stroke-width="1.6" />
      </defs>
      <g transform="translate(410 325)">
        <path d="M-380 0H380" stroke="#a5b4fc" opacity=".54" stroke-dasharray="3 8" />
        <path fill="url(#lens-dots)" opacity=".72" d="M-368 -185h235L-368 50ZM368 185H133L368 -50Z" />
        <g fill="var(--signal)" stroke="white" stroke-width="2.8" stroke-linejoin="round">
          <polygon
            v-for="(slice, index) in slices"
            :key="index"
            :points="slice"
            :stroke="inks[Math.floor(index * inks.length / count)]"
          />
        </g>
        <g :transform="`translate(-368 -185) rotate(${reticleAngle.toFixed(1)})`">
          <use href="#sight" />
        </g>
        <g :transform="`translate(368 185) rotate(${(-reticleAngle).toFixed(1)})`">
          <use href="#sight" />
        </g>
      </g>
    </svg>
    <button
      type="button"
      class="motion-control"
      :aria-label="paused ? '図形の動きを再生' : '図形の動きを停止'"
      :title="paused ? '再生' : '一時停止'"
      @click="paused = !paused"
    >
      <component :is="paused ? Play : Pause" :size="15" fill="currentColor" />
    </button>
  </div>
</template>

<style scoped>
.motion-control {
  position: absolute;
  bottom: 2%;
  right: 1%;
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid #ffffff88;
  background: var(--signal);
  color: white;
  border-radius: 8px;
  transition: color .2s, background .2s, border-color .2s;
}
.motion-control:hover { color: var(--signal); background: white; border-color: white; }
.motion-control:focus-visible { outline: 2px solid white; outline-offset: 2px; }
@media (max-width: 767px) {
  .motion-control { right: -4%; bottom: -3%; }
}
</style>
