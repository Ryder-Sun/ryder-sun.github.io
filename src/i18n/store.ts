import { ref } from "vue";

import type { Locale } from "./types";

function initialLocale(): Locale {
  try {
    const saved = sessionStorage.getItem("ryder-locale");
    if (saved === "zh" || saved === "en") return saved;
  } catch { /* The site still works with browser storage disabled. */ }
  return "en";
}

export const locale = ref<Locale>(initialLocale());
export const translations = ref<Record<string, string>>({});

// A deliberate language choice wins over a delayed geographic lookup.
async function detectLocale() {
  if (location.pathname === "/intel-access" || location.pathname === "/intel-access.html") return;
  try {
    if (sessionStorage.getItem("ryder-locale")) return;
    const response = await fetch("/api/site/locale", { cache: "no-store", signal: AbortSignal.timeout(3000) });
    if (!response.ok) return;
    const result: unknown = await response.json();
    if (sessionStorage.getItem("ryder-locale")) return;
    if (result && typeof result === "object" && "locale" in result &&
        (result.locale === "zh" || result.locale === "en")) {
      locale.value = result.locale;
    }
  } catch { /* English remains available when lookup or storage fails. */ }
}
void detectLocale();
