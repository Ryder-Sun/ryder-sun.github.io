<script setup lang="ts">
import { computed, watchEffect } from "vue";
import Button from "../../components/Button.vue";
import LangSwitch from "../../components/LangSwitch.vue";
import Logo from "../../components/Logo.vue";
import Social from "../../components/Social.vue";
import { locale } from "../../i18n/store";
import { useTranslations } from "../../i18n/composables/useTranslations";
import { t } from "../../i18n/utils/translate";
import BusinessForm from "./BusinessForm.vue";
import IntelPreview from "./IntelPreview.vue";
import { sections } from "./resources";

const business = /^\/business(?:\.html|\/)?$/.test(window.location.pathname);
const intel = /^\/intel-preview(?:\.html|\/)?$/.test(window.location.pathname);
const title = computed(() => t(business ? "business-contact" : intel ? "intel-preview" : "resources-title"));
useTranslations();
watchEffect(() => {
  document.documentElement.lang = locale.value;
  if (title.value) document.title = `${title.value} · Ryder Sun`;
});
</script>

<template>
  <a class="visually-hidden" href="#main">{{ t("skip-to-content") }}</a>
  <header class="utility-header">
    <a class="utility-logo" href="/" :aria-label="t('back-to-home')"><Logo /></a>
    <nav :aria-label="t('site-navigation')">
      <a :aria-current="!business && !intel ? 'page' : undefined" href="/resources">{{ t("resources-title") }}</a>
      <a :aria-current="business ? 'page' : undefined" href="/business">{{ t("business-contact") }}</a>
      <LangSwitch />
    </nav>
  </header>
  <main class="utility-main" id="main">
    <div class="utility-intro">
      <h1>{{ title }}</h1>
      <p>{{ t(business ? "business-intro" : intel ? "intel-preview-intro" : "resources-intro") }}</p>
    </div>
    <BusinessForm v-if="business" />
    <template v-else-if="intel">
      <div class="intel-actions">
        <Button render-as="a" variant="theme" href="/intel/">{{ t("intel-invite-login") }}</Button>
        <a href="#paper-matrices">{{ t("intel-jump-matrices") }}</a>
      </div>
      <IntelPreview />
    </template>
    <template v-else>
      <nav class="section-links" :aria-label="t('resource-categories')">
        <Button v-for="section in sections" :key="section.id" render-as="a" variant="theme" size="sm" :href="`#${section.id}`">
          {{ section.title[locale] }}
        </Button>
        <Button render-as="a" variant="border" size="sm" href="/intel-preview">{{ t("intel-preview") }}</Button>
      </nav>
      <section v-for="section in sections" :id="section.id" :key="section.id" class="resource-section">
        <h2>{{ section.title[locale] }}</h2>
        <ul>
          <li v-for="item in section.items" :key="item.url">
            <a class="resource-entry" :href="item.url">
              <div><h3>{{ item.title }}</h3><p>{{ item[locale] }}</p></div>
              <span class="resource-source">{{ locale === 'zh' ? item.zhSource : item.source }} <span aria-hidden="true">↗</span></span>
            </a>
          </li>
        </ul>
      </section>
    </template>
  </main>
  <footer class="utility-footer">
    <Social variant="theme" />
    <a href="/privacy">{{ t("privacy") }}</a>
  </footer>
</template>

<style scoped lang="scss">
.utility-header, .utility-main, .utility-footer {
  width: min(100%, 74rem);
  margin-inline: auto;
  padding-inline: var(--space-outer);
}
.utility-header, .utility-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding-block: 1.25rem;
}
.utility-logo { flex-shrink: 0; width: clamp(5rem, 17vw, 8rem); }
.utility-header nav { display: flex; gap: clamp(.55rem, 2.5vw, 1.5rem); align-items: center; font-weight: 800; }
.utility-header nav > a { padding-block: .6rem; line-height: 1.12; }
.utility-header nav > a[aria-current], .utility-footer a { text-decoration: underline; text-underline-offset: .35em; }
.utility-main { padding-block: clamp(2.4rem, 7vw, 5.8rem) 3.75rem; }
.utility-intro { max-width: 48rem; margin-bottom: 2rem; }
.utility-intro h1 {
  font-size: clamp(2.65rem, 8vw, 6rem);
  font-weight: 900;
  line-height: .98;
  letter-spacing: -.03em;
  text-wrap: balance;
}
.utility-intro p { margin-top: 1rem; color: var(--color-text-300); font-size: clamp(1rem, 2vw, 1.3rem); line-height: 1.5; }
.intel-actions { display: flex; align-items: center; flex-wrap: wrap; gap: .6rem 1rem; }
.intel-actions > a:not(.button) { font-weight: 800; text-decoration: underline; text-underline-offset: .3em; }
.section-links { display: flex; flex-wrap: wrap; gap: .5rem; margin-bottom: 2.65rem; }
.resource-section {
  display: grid;
  grid-template-columns: minmax(10rem, 1fr) minmax(0, 3fr);
  align-items: start;
  gap: clamp(1.25rem, 4vw, 4.5rem);
  padding-block: 1.6rem 2.5rem;
  border-top: 1px solid var(--color-grayscale-500);
  scroll-margin-top: 1rem;
}
.resource-section h2 { font-weight: 900; font-size: clamp(1.25rem, 2.8vw, 2rem); line-height: 1.16; }
.resource-section li + li { border-top: 1px solid var(--color-grayscale-500); }
.resource-entry { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .85rem .6rem; transition: background-color .18s ease; }
.resource-entry:hover { background-color: var(--color-beige-500); }
.resource-entry h3 { font-size: 1.25rem; font-weight: 900; line-height: 1.25; }
.resource-entry p { margin-top: .45rem; color: var(--color-text-300); line-height: 1.4; }
.resource-source { flex-shrink: 0; color: var(--color-text-300); font-size: .86rem; font-weight: 800; }
.resource-source span { margin-left: .3rem; }
.utility-footer { border-top: 1px solid var(--color-grayscale-500); flex-wrap: wrap; }
:where(a, button):focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 4px; }
@media (max-width: 650px) {
  .utility-header, .utility-main, .utility-footer { padding-inline: 1rem; }
  .utility-header { gap: .7rem; }
  .utility-header nav { font-size: .84rem; }
  .resource-section { grid-template-columns: 1fr; gap: .45rem; padding-block: 1.15rem 1.65rem; }
  .resource-entry { padding-inline: .1rem; }
}
@media (prefers-reduced-motion: reduce) { .resource-entry { transition: none; } }
</style>
