<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";

const props = defineProps<{
  progress: number;
  active: boolean;
  expanded: boolean;
  verifying: boolean;
  paused: boolean;
}>();

const surface = ref<HTMLCanvasElement>();
const motion = matchMedia("(prefers-reduced-motion: reduce)");
const tau = 2 * Math.PI;
let frame = 0;
let previous = 0;
let time = 0;
let intro = motion.matches ? 1 : 0;
let x = 0, y = 0, targetX = 0, targetY = 0;
let focus = 0, open = 0, completion = 0, flash = 0;
let side = 0;
let context: CanvasRenderingContext2D | null = null;
let observer: ResizeObserver | undefined;

// A twisted ribbon sampled in 3D. Fibres share the same centreline and local
// axes so moving the camera or opening the ribbon keeps every strand attached.
const steps = 260;
const axes = Array.from({ length: steps }, (_, i) => {
  const angle = i * tau / steps;
  return { angle, cos: Math.cos(angle), sin: Math.sin(angle), x: 0, y: 0, dx: 0, dy: 0, nx: 0, ny: 0 };
});

function project(phase: number, arrival: number) {
  const tilt = .55 + .12 * Math.sin(phase * .8) + .14 * y - .16 * open;
  const elevation = Math.cos(tilt), height = Math.sin(tilt);
  for (const p of axes) {
    const a = p.angle;
    const sweep = 2 * a + phase + .24 * Math.sin(3 * a - phase) + open * .8;
    const twist = Math.cos(sweep), pitch = Math.sin(sweep);
    const bend = Math.sin(2 * a + phase * .7);
    const r = .747 + .060 * Math.cos(3 * a - phase * .6) + .025 * bend + .045 * open;
    const z = .14 * bend + .04 * Math.sin(3 * a + phase) + .09 * x * p.cos;
    const width = (.355 + .066 * Math.sin(3 * a + phase) - .082 * completion) * (.32 + .68 * arrival);
    p.x = p.cos * r;
    p.y = p.sin * r * elevation + z * height;
    p.dx = width * p.cos * twist;
    p.dy = width * (p.sin * twist * elevation + pitch * height);
    p.nx = -p.cos * pitch;
    p.ny = twist * height - p.sin * pitch * elevation;
  }
}

function strand(ctx: CanvasRenderingContext2D, width: number, offset: number, stop: number) {
  ctx.beginPath();
  for (let i = 0; i < stop; i++) {
    const p = axes[i]!;
    ctx.lineTo(p.x + width * p.dx + offset * p.nx, p.y + width * p.dy + offset * p.ny);
  }
  if (stop === steps) ctx.closePath();
  ctx.stroke();
}

// The scattered ink is seeded once. Changing frame rate never makes it flicker.
const specks = Array.from({ length: 3500 }, (_, i) => ({
  index: i * .61803398875 % 1,
  width: Math.sin(i * 13.376) * (1.03 + .8 * (i * .3183098 % 1) ** 4),
  offset: Math.cos(i * 8.103) * (.03 + .37 * (i * .573217 % 1) ** 3),
  size: .0009 + (i * .73205 % 1) ** 6 * .004,
}));

function render() {
  const ctx = context;
  if (!ctx || !side) return;
  const arrival = 1 - (1 - intro) ** 4;
  const phase = time * .235 + .28 * x + 1.26 * completion + .37 * focus - (1 - arrival) * 1.7;
  const scale = side * .362 * (.73 + .27 * arrival + .04 * focus);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, side, side);
  ctx.translate(side * (.5 + .019 * x), side * (.5 + .02 * y));
  ctx.scale(scale, scale);
  ctx.rotate(-.59 + x * .12 + Math.sin(time * .15) * .08 - (1 - arrival) * .63);
  project(phase, arrival);
  const ink = ctx.createLinearGradient(-.9, -.7, .92, .68);
  ink.addColorStop(0, "#65a3ff");
  ink.addColorStop(.24, "#214cfa");
  ink.addColorStop(.47, "#120a85");
  ink.addColorStop(.75, "#173fec");
  ink.addColorStop(1, "#70bdff");
  ctx.lineJoin = "round";
  ctx.strokeStyle = ink;
  const count = side > 880 ? 175 : 112;
  for (let i = 0; i < count; i++) {
    const t = i / (count - 1);
    const w = -Math.cos(t * Math.PI);
    const thickness = .072 * Math.sin(t * Math.PI);
    const offset = thickness * Math.cos(9 * t + phase) + .0025 * Math.sin(i * 2.73);
    ctx.globalAlpha = (.51 + .19 * Math.sin(i * .43) + .1 * flash) * (.48 + .52 * arrival);
    ctx.lineWidth = .0034 + .0012 * Math.cos(t * 15);
    const stop = Math.min(steps, Math.floor(steps * (.04 + 1.45 * arrival - .44 * t)));
    strand(ctx, w, offset, stop);
  }

  ctx.lineWidth = .0016;
  for (let i = 1; i <= 19; i++) {
    ctx.globalAlpha = (.33 - i * .014) * arrival;
    strand(ctx, (i % 2 ? 1 : -1) * (1 + i * .023), Math.sin(i) * .014 * i, steps);
  }
  ctx.fillStyle = ink;
  ctx.globalAlpha = .72 * arrival;
  for (let i = 0; i < (side > 880 ? specks.length : 1600); i++) {
    const dot = specks[i]!;
    const p = axes[Math.floor(dot.index * steps)]!;
    ctx.fillRect(p.x + dot.width * p.dx + dot.offset * p.nx,
      p.y + dot.width * p.dy + dot.offset * p.ny, dot.size, dot.size);
  }

  // Four moving signals correspond to the four characters of the invitation.
  ctx.strokeStyle = "#ff662a";
  ctx.fillStyle = "#ff642f";
  ctx.globalAlpha = arrival;
  for (let i = 0; i < 4; i++) {
    const strength = Math.min(1, Math.max(0, completion * 4 - i));
    const angle = (i / 4 + .09 + time * .028 + completion * .08) % 1;
    const w = i % 2 ? 1.15 : -1.16;
    ctx.beginPath();
    const step = angle * steps;
    const fraction = step % 1;
    for (let j = -32; j <= 0; j++) {
      const index = (Math.floor(step) + steps + j) % steps;
      const p = axes[index]!, q = axes[(index + 1) % steps]!;
      const px = (p.x + w * p.dx + .09 * p.nx) * (1 - fraction) + (q.x + w * q.dx + .09 * q.nx) * fraction;
      const py = (p.y + w * p.dy + .09 * p.ny) * (1 - fraction) + (q.y + w * q.dy + .09 * q.ny) * fraction;
      ctx.lineTo(px, py);
      if (j === 0) {
        ctx.lineWidth = .0028 + .003 * strength;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(px, py, .011 + .011 * strength, 0, tau);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(px, py, .024 + .012 * strength + flash * .02, 0, tau);
        ctx.lineWidth = .0015;
        ctx.stroke();
      }
    }
  }
}

function requestFrame() {
  if (!frame && context && !document.hidden && !props.paused && !motion.matches) {
    frame = requestAnimationFrame(tick);
  }
}
function tick(now: number) {
  frame = 0;
  const elapsed = Math.min((now - previous) / 1000, .06);
  const inMotion = intro < 1 || flash > .03 || Math.abs(open - Number(props.expanded)) > .02 ||
    Math.abs(focus - Number(props.active)) > .02 || Math.abs(x - targetX) + Math.abs(y - targetY) > .12;
  // Prioritize a fluid reveal and input response. Idle motion only needs 30 fps.
  if (elapsed >= (inMotion ? .015 : .032)) {
    previous = now;
    const k = 1 - Math.exp(-elapsed * 6);
    time += elapsed * (props.verifying ? 3.5 : 1);
    intro = Math.min(1, intro + elapsed / 1.45);
    x += (targetX - x) * k;
    y += (targetY - y) * k;
    open += (Number(props.expanded) - open) * k;
    focus += (Number(props.active) - focus) * k;
    completion += (props.progress - completion) * k;
    flash *= 1 - k;
    render();
  }
  requestFrame();
}
function resize() {
  const canvas = surface.value;
  if (!canvas) return;
  const size = Math.min(1820, Math.round(canvas.clientWidth * Math.min(2, devicePixelRatio)));
  if (side === size) return;
  side = size;
  canvas.width = canvas.height = side;
  render();
}
function sync() {
  if (frame) cancelAnimationFrame(frame);
  previous = frame = 0;
  if (props.paused || motion.matches) {
    intro = 1;
    completion = props.progress;
    flash = 0;
    render();
  } else requestFrame();
}
function move(event: PointerEvent) {
  targetX = event.clientX / innerWidth * 2 - 1;
  targetY = event.clientY / innerHeight * 2 - 1;
}

watch(() => props.paused, sync);
watch(() => props.progress, () => {
  if (props.paused || motion.matches) sync();
  else flash = 1;
});
onMounted(() => {
  const canvas = surface.value!;
  context = canvas.getContext("2d");
  if (!context) return;
  observer = new ResizeObserver(resize);
  observer.observe(canvas);
  window.addEventListener("pointermove", move, { passive: true });
  document.addEventListener("visibilitychange", sync);
  motion.addEventListener("change", sync);
  resize();
  sync();
});
onUnmounted(() => {
  cancelAnimationFrame(frame);
  observer?.disconnect();
  window.removeEventListener("pointermove", move);
  document.removeEventListener("visibilitychange", sync);
  motion.removeEventListener("change", sync);
});
</script>

<template>
  <canvas ref="surface" class="signal" aria-hidden="true"></canvas>
</template>
