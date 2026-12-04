import { ref } from "vue";

import { LOCALE_DEFAULT } from "./constants";
import type { Locale } from "./types";

function initialLocale(): Locale {
  try {
    const saved = sessionStorage.getItem("ryder-locale");
    if (saved === "zh" || saved === "en") return saved;
  } catch { /* The site still works with browser storage disabled. */ }
  return LOCALE_DEFAULT;
}

export const locale = ref<Locale>(initialLocale());
export const translations = ref<Record<string, string>>({});
