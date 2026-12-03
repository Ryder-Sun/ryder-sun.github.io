import { onMounted, onUnmounted, ref, watch } from "vue";
import gsap from "gsap";
import { lerp } from "../../../utils/math";
import { Howler } from "howler";
import { isFeatureEnabled } from "../../../utils/features";
import { tick as contactTick } from "../core/contact";
import { useAgent } from "../../../composables/useAgent";
import { stopSnoreRepetition } from "../core/contact";
import { tick as roomTick } from "../core/room";
import { sounds } from "../definitions/sounds";
import { getSoundsHowl } from "../utils/sounds";

import type { SoundKey } from "../types";

export const howlerUnlocked = ref(false);
const SOUND_PREFERENCE_KEY = "ryder-portfolio.sound";
function readSoundPreference() {
  try {
    return localStorage.getItem(SOUND_PREFERENCE_KEY) !== "off";
  } catch {
    return true;
  }
}
export const soundsEnabled = ref(readSoundPreference());

export function toggleSounds() {
  soundsEnabled.value = !howlerUnlocked.value || !soundsEnabled.value;
}

Howler.volume(0);

// User gestures that browsers accept as "activation" to resume a suspended AudioContext.
// Covers mouse (pointerdown/click), keyboard (keydown) and touch (pointerdown/touchend).
const UNLOCK_EVENTS = ["pointerdown", "pointerup", "click", "keydown", "touchend"] as const;

export const useHowler = () => {
  const { isTouch } = useAgent();
  const enabledVolume = ref<number>(0);

  const handleUnlocked = () => {
    if (howlerUnlocked.value) return;
    howlerUnlocked.value = true;

    Howler.volume(soundsEnabled.value ? 1 : 0);
  };

  /**
   * Explicitly resumes the suspended AudioContext on the first real user gesture.
   * The gsap ticker polling below stays as a fallback, but the gesture listener
   * guarantees the unlock no matter which element consumes the event.
   */
  const handleUnlockGesture = () => {
    if (howlerUnlocked.value) {
      removeUnlockListeners();
      return;
    }

    const ctx = Howler.ctx;
    if (!ctx) return;

    if (ctx.state === "running") {
      handleUnlocked();
      removeUnlockListeners();
      return;
    }

    void ctx
      .resume()
      .then(() => {
        if (ctx.state === "running") {
          handleUnlocked();
          removeUnlockListeners();
        }
      })
      .catch(() => {
        // Resume rejected (e.g. gesture not counted as activation yet);
        // keep listening for the next gesture — ticker polling remains as fallback.
      });
  };

  const addUnlockListeners = () => {
    for (const eventName of UNLOCK_EVENTS) {
      window.addEventListener(eventName, handleUnlockGesture, { capture: true });
    }
  };

  const removeUnlockListeners = () => {
    for (const eventName of UNLOCK_EVENTS) {
      window.removeEventListener(eventName, handleUnlockGesture, { capture: true });
    }
  };

  const tick = () => {
    if (!howlerUnlocked.value) {
      if (Howler.ctx?.state !== "running") return;
      // Fallback: context already running (e.g. unlocked by Howler itself)
      handleUnlocked();
      removeUnlockListeners();
    } else {
      if (!isTouch.value) {
        contactTick();
        roomTick();
      }

      const currentVolume = Howler.volume();
      if (currentVolume > 0.99 && enabledVolume.value === 1) {
        return;
      }
      const speed = enabledVolume.value === 1 ? 0.01 : 0.05;
      Howler.volume(lerp(currentVolume, enabledVolume.value, speed));
    }
  };

  const handleVisibilityChange = () => {
    Howler.mute(document.visibilityState === "hidden");
  };

  const handleKeyPress = (event: KeyboardEvent) => {
    if (event.code === "KeyM" && !event.repeat && !isTouch.value) {
      soundsEnabled.value = !soundsEnabled.value;
    }
  };

  watch(
    soundsEnabled,
    (newVal) => {
      if (!isFeatureEnabled("sounds")) return;
      enabledVolume.value = newVal ? 1 : 0;
      try {
        localStorage.setItem(SOUND_PREFERENCE_KEY, newVal ? "on" : "off");
      } catch {
        // Playback remains available with storage disabled.
      }
    },
    { immediate: true },
  );

  const loadAllSounds = () => {
    for (const sound of Object.keys(sounds) as SoundKey[]) {
      const howl = getSoundsHowl(sound);
      if (howl) {
        howl.load();
      }
    }
  };

  onMounted(() => {
    if (!isFeatureEnabled("sounds")) return;
    Howler.volume(0);

    gsap.ticker.add(tick);
    addUnlockListeners();
    window.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("keydown", handleKeyPress);

    handleVisibilityChange();
    handleUnlockGesture();

    if (!isTouch.value) {
      loadAllSounds();
    }
  });

  onUnmounted(() => {
    if (!isFeatureEnabled("sounds")) return;
    gsap.ticker.remove(tick);
    removeUnlockListeners();
    window.removeEventListener("visibilitychange", handleVisibilityChange);
    window.removeEventListener("keydown", handleKeyPress);
    stopSnoreRepetition();
    howlerUnlocked.value = false;
  });

  return { resumeAudio: handleUnlockGesture };
};
