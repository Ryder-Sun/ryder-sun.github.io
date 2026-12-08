<script setup lang="ts">
import Github from "./icons/Github.vue";
import Linkedin from "./icons/Linkedin.vue";
import Instagram from "./icons/Instagram.vue";
import Mail from "./icons/Mail.vue";
import X from "./icons/X.vue";
import Youtube from "./icons/Youtube.vue";
import Bilibili from "./icons/Bilibili.vue";
import Link from "./Link.vue";
import { t } from "../i18n/utils/translate";
import ButtonRound from "./ButtonRound.vue";

import { social } from "../content/social";

const props = defineProps<{
  variant?: "theme" | "background";
}>();

// map icon names to components
const icons = {
  mail: Mail,
  github: Github,
  linkedin: Linkedin,
  x: X,
  youtube: Youtube,
  instagram: Instagram,
  bilibili: Bilibili,
} as const;

const getAriaLabel = (name: string) => `${t("go-to")} ${name.charAt(0).toUpperCase() + name.slice(1)}`;
</script>

<template>
  <div class="social">
    <Link
      v-for="item in social"
      :key="item.name"
      external
      :href="item.url"
      :aria-label="getAriaLabel(item.name)"
      class="social-link"
      data-cursor="circle-white"
    >
      <ButtonRound
        renderAs="div"
        :variant="props.variant ?? 'theme'"
        class="children-unclickable"
        data-hoversound="hover"
      >
        <component :is="icons[item.name]" :aria-label="getAriaLabel(item.name)" external />
      </ButtonRound>
    </Link>
    <a class="social-extra" href="https://www.douyin.com/user/MS4wLjABAAAAwPg623JYalQjMBbs1_6UBxP78FFZp5TsTWlDN2-mr-_FEr61Z4e7z1RANV3K2PDL?from_tab_name=main" target="_blank" rel="noopener noreferrer" aria-label="抖音"><ButtonRound render-as="div" :variant="props.variant ?? 'theme'"><span aria-hidden="true">抖</span></ButtonRound></a>
    <a class="social-extra" href="https://www.xiaohongshu.com/user/profile/6a186fd70000000001007801" target="_blank" rel="noopener noreferrer" aria-label="小红书"><ButtonRound render-as="div" :variant="props.variant ?? 'theme'"><span aria-hidden="true">小红书</span></ButtonRound></a>
  </div>
</template>

<style scoped lang="scss">
.social-extra { display: inline-flex; font-size: .65rem; font-weight: 900; white-space: nowrap; }
.social {
  flex-wrap: wrap;
  display: flex;
  gap: var(--space-md);
}
</style>
