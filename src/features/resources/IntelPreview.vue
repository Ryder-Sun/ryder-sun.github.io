<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { locale } from "../../i18n/store";

type Entry = { title: string; excerpt: string; source: string; date: string };
type Count = number | null;
type Row = { label: [string, string]; venues: Count[]; years: Count[] };
type Preview = {
  updatedAt: string;
  summaries: Record<"technology" | "industry" | "policy", Entry[]>;
  venues: string[];
  years: number[];
  matrix: Row[];
};

const preview = ref<Preview>();
const error = ref(false);
const matrix = ref<"venues" | "years">("venues");
const language = computed(() => locale.value === "zh" ? 0 : 1);
const words = computed(() => language.value === 0 ? {
  summaries: "公开摘要", technology: "AI 资讯", industry: "产业动态", policy: "政策情报",
  matrix: "前沿论文矩阵", venues: "主题 × 会议", years: "主题 × 年份", topic: "研究主题",
  loading: "正在读取本期情报", error: "暂时无法读取本期情报。", retry: "重试",
  empty: "本期暂无符合公开条件的摘要。", updated: "更新于", low: "低于 5 篇的单元以「—」显示。",
} : {
  summaries: "Public summaries", technology: "AI news", industry: "Industry", policy: "Public policy",
  matrix: "Research paper matrices", venues: "Topic × venue", years: "Topic × year", topic: "Research topic",
  loading: "Loading the latest edition", error: "This edition couldn’t be loaded.", retry: "Try again",
  empty: "No summaries met the publication criteria for this edition.", updated: "Updated",
  low: "Cells with fewer than five papers are shown as a dash.", scroll: "Scroll across for more venues.",
});
const categories = ["technology", "industry", "policy"] as const;
const updated = computed(() => preview.value && new Intl.DateTimeFormat(locale.value === "zh" ? "zh-CN" : "en-GB", {
  dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Shanghai",
}).format(new Date(preview.value.updatedAt)));

async function load() {
  error.value = false;
  try {
    const response = await fetch("/intel-preview/data.json", { credentials: "omit", signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error("Preview unavailable");
    preview.value = await response.json() as Preview;
  } catch {
    error.value = true;
  }
}

function intensity(count: Count) {
  return count === null ? 0 : count < 100 ? 1 : count < 400 ? 2 : count < 1000 ? 3 : 4;
}

onMounted(load);
</script>

<template>
  <p v-if="error" role="alert" class="preview-status">
    {{ words.error }} <button type="button" @click="load">{{ words.retry }}</button>
  </p>
  <p v-else-if="!preview" role="status" class="preview-status">{{ words.loading }}</p>
  <template v-else>
    <p class="edition"><time :datetime="preview.updatedAt">{{ words.updated }} {{ updated }} (UTC+8)</time></p>
    <div class="digest">
      <h2>{{ words.summaries }}</h2>
      <section v-for="category in categories" :key="category" class="digest-section">
        <h3>{{ words[category] }}</h3>
        <p v-if="!preview.summaries[category].length">{{ words.empty }}</p>
        <ul v-else>
          <li v-for="entry in preview.summaries[category]" :key="entry.title">
            <p class="source">{{ entry.source }} · <time :datetime="entry.date">{{ entry.date }}</time></p>
            <h4>{{ entry.title }}</h4>
            <p>{{ entry.excerpt }}</p>
          </li>
        </ul>
      </section>
    </div>
    <section class="matrix">
      <h2 id="paper-matrices">{{ words.matrix }}</h2>
      <div class="matrix-controls">
        <button v-for="mode in (['venues', 'years'] as const)" :key="mode" type="button"
          :aria-pressed="matrix === mode" @click="matrix = mode">{{ words[mode] }}</button>
      </div>
      <p v-if="matrix === 'venues'" class="matrix-scroll-hint source">{{ words.scroll }}</p>
      <div class="table-scroll" tabindex="0" role="region" :aria-label="words[matrix]">
        <table :data-matrix="matrix" aria-labelledby="paper-matrices">
          <thead><tr><th scope="col">{{ words.topic }}</th><th v-for="column in preview[matrix]" :key="column" scope="col">{{ column }}</th></tr></thead>
          <tbody>
            <tr v-for="row in preview.matrix" :key="row.label[1]">
              <th scope="row">{{ row.label[language] }}</th>
              <td v-for="(count, index) in row[matrix]" :key="index"><span :data-level="intensity(count)">{{ count ?? '—' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="source">{{ words.low }}</p>
    </section>
  </template>
</template>

<style scoped>
.edition, .source, .digest-section li p, .preview-status { color: var(--color-text-300); }
.edition, .source { font-size: .875rem; }
.edition { margin: 1rem 0 2.3rem; }
.digest, .matrix { border-top: 1px solid var(--color-grayscale-500); padding-top: 1.55rem; }
.digest h2, .matrix h2 { font-size: clamp(1.55rem, 3vw, 2.15rem); font-weight: 900; }
.digest-section { display: grid; grid-template-columns: minmax(8rem, 1fr) minmax(0, 4fr); gap: .8rem 2rem; margin: 1.5rem 0 2rem; }
.digest-section h3 { font-size: 1.2rem; font-weight: 900; }
.digest-section ul { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem 1.75rem; }
.digest-section li { padding-bottom: .8rem; border-bottom: 1px solid var(--color-grayscale-500); }
.digest-section h4 { margin-block: .3rem; line-height: 1.35; font-weight: 900; }
.digest-section p { line-height: 1.55; overflow-wrap: anywhere; }
.matrix-controls { display: flex; flex-wrap: wrap; gap: .4rem; margin-block: .85rem 1rem; }
.matrix-controls button, .preview-status button { padding: .5rem .85rem; border-radius: 99px; background: var(--color-beige-500); font-weight: 800; }
.matrix-controls button[aria-pressed="true"] { background: var(--color-black-400); color: var(--color-white-400); }
.table-scroll { overflow-x: auto; }
table { border-spacing: .25rem; width: 100%; min-width: 36rem; font-variant-numeric: tabular-nums; }
[data-matrix="years"] { min-width: 20rem; }
.matrix-scroll-hint { display: none; }
td, th { vertical-align: middle; padding: .2rem; text-align: center; }
th:first-child { position: sticky; left: 0; background: var(--color-background-400); text-align: start; padding-right: .65rem; }
td span { display: block; padding: .45rem; border-radius: .32rem; background: var(--color-beige-500); }
[data-level="1"] { background: #ead9c4; }
[data-level="2"] { background: #edc296; }
[data-level="3"] { background: #eea45b; }
[data-level="4"] { background: #ca6b28; color: #241506; }
.matrix .source { margin-top: .65rem; }
@media (max-width: 680px) {
  .matrix-scroll-hint { display: block; margin-bottom: .5rem; }
  .digest-section { grid-template-columns: minmax(0, 1fr); }
  .digest-section ul { grid-template-columns: minmax(0, 1fr); }
}
</style>
