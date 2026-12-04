import { watch } from "vue";
import { loadTranslations } from "../utils/load";
import { locale, translations } from "../store";

export const useTranslations = () => {
  watch(
    locale,
    async (newLocale) => {
      const messages = await loadTranslations("common", newLocale);
      if (locale.value !== newLocale) return;
      translations.value = messages ?? {};
      document.documentElement.lang = newLocale;
    },
    { immediate: true },
  );
};
