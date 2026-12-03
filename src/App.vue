<script setup lang="ts">
import Header from "./components/Header.vue";
import { useTranslations } from "./i18n/composables/useTranslations";
import { usePreloader } from "./composables/usePreloader";
import Cursor from "./components/Cursor.vue";
import { useAgent } from "./composables/useAgent";
import { useMusic } from "./features/sounds/composables/useMusic";
import { howlerUnlocked, soundsEnabled, useHowler } from "./features/sounds/composables/useHowler";
import { useRouteObserver } from "./composables/useRouteObserver";
import Home from "./features/home/components/Home.vue";
import Project from "./features/projects/components/Project.vue";
import { useProjectTransition } from "./composables/useProjectTransition";
import { useScroll } from "./composables/useScroll";
import { projectVisible } from "./composables/useRouteObserver";
import ProjectBackground from "./features/projects/components/ProjectBackground.vue";
import { useClickSound } from "./features/sounds/composables/useClickSounds";
//import { useHoverSound } from "./features/sounds/composables/useHoverSounds";
import { t } from "./i18n/utils/translate";

const { isTransitioning } = useProjectTransition();

useTranslations();
usePreloader();
const { resumeAudio } = useHowler();
useMusic();
useScroll();
useRouteObserver();
useClickSound();
//useHoverSound();
const { isTouch } = useAgent();
</script>

<template>
  <Header />

  <!-- main page -->
  <div :class="{ 'home-wrapper-projectIsReady': projectVisible }">
    <Home />
  </div>

  <!-- overlay page -->
  <ProjectBackground />
  <div
    class="project-wrapper"
    :class="{
      'project-wrapper-visible': projectVisible,
      'project-wrapper-transitioning': isTransitioning,
    }"
  >
    <div class="project-content">
      <Project />
    </div>
  </div>

  <!-- Browsers block audible autoplay on a cold visit. Tell the visitor what the
       first interaction does instead of failing silently. Hidden once the audio
       context is running (repeat visits / autoplay permission granted). -->
  <button v-if="soundsEnabled && !howlerUnlocked" class="audio-hint" type="button" @click="resumeAudio">
    {{ t("enable-sounds") }}
  </button>

  <Cursor v-if="!isTouch" />
</template>

<style lang="scss">
.home-wrapper-projectIsReady {
  visibility: hidden;
  position: fixed;
  inset: 0;
}

.project-wrapper {
  position: fixed; /* <-- key */
  inset: 0;
  overflow: hidden; /* new page must NOT scroll during transition */
  z-index: var(--z-index-layout-project);
  visibility: hidden;
  pointer-events: none; /* avoid interaction before fully opened */

  &-visible {
    visibility: visible;
    pointer-events: auto;
    position: static;
  }
}

.project-content {
  width: 100%;
  height: 100%;
  overflow: hidden; /* ensure no scroll container */
}

.audio-hint {
  position: fixed;
  left: 50%;
  bottom: var(--space-outer, 24px);
  transform: translateX(-50%);
  z-index: var(--z-index-header, 90);
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(5, 46, 135, 0.72);
  color: var(--color-white-400, #fff);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  white-space: nowrap;
  border: 0;
  cursor: pointer;
  opacity: 0.9;
}
</style>
