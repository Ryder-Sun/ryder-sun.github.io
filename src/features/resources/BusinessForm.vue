<script setup lang="ts">
import { computed, nextTick, reactive, ref } from "vue";
import Button from "../../components/Button.vue";
import { t } from "../../i18n/utils/translate";

const purposes = ["promotion", "collaboration", "speaking", "other"] as const;
const methods = ["email", "wechat", "other"] as const;
const form = reactive({ purpose: "", name: "", organization: "", method: "email", contact: "", details: "", product: "", brief: "", website: "", consent: false });
const promotion = computed(() => form.purpose === "promotion");
const status = ref<"idle" | "sending" | "success" | "error" | "limited">("idle");
const result = ref<HTMLElement | null>(null);
let requestId = "";

async function submit() {
  if (status.value === "sending") return;
  const payload = { ...form, product: promotion.value ? form.product : "", brief: promotion.value ? form.brief : "" };
  if (payload.details.trim().length < 10) {
    status.value = "error";
  } else {
    status.value = "sending";
    try {
      requestId ||= crypto.randomUUID();
      const response = await fetch("/api/site/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...payload, id: requestId }),
        signal: AbortSignal.timeout(12000),
      });
      status.value = response.status === 202 ? "success" : response.status === 429 ? "limited" : "error";
    } catch {
      status.value = "error";
    }
  }
  await nextTick();
  result.value?.focus();
}
</script>

<template>
  <section v-if="status === 'success'" class="business-result" tabindex="-1" ref="result" role="status">
    <h2>{{ t("business-success") }}</h2>
    <p>{{ t("business-follow-up") }}</p>
    <Button render-as="a" variant="theme" href="/resources">{{ t("resources-title") }}</Button>
  </section>
  <form v-else class="business-form" @submit.prevent="submit">
    <div class="form-grid">
      <label class="field">
        <span>{{ t("business-purpose") }}</span>
        <select name="purpose" v-model="form.purpose" required>
          <option value="" disabled>{{ t("business-select") }}</option>
          <option v-for="purpose in purposes" :key="purpose" :value="purpose">{{ t(`business-${purpose}`) }}</option>
        </select>
      </label>
      <label class="field" v-if="promotion">
        <span>{{ t("business-product") }}</span>
        <input name="product" v-model="form.product" maxlength="160" required />
      </label>
    </div>
    <div class="form-grid">
      <label class="field">
        <span>{{ t("business-name") }}</span>
        <input name="name" v-model.trim="form.name" autocomplete="name" maxlength="80" required />
      </label>
      <label class="field">
        <span>{{ t("business-organization") }} <small>{{ t("business-optional") }}</small></span>
        <input name="organization" v-model.trim="form.organization" autocomplete="organization" maxlength="120" />
      </label>
    </div>
    <div class="form-grid">
      <label class="field">
        <span>{{ t("business-method") }}</span>
        <select name="method" v-model="form.method" required>
          <option v-for="method in methods" :key="method" :value="method">{{ t(`business-method-${method}`) }}</option>
        </select>
      </label>
      <label class="field">
        <span>{{ t("business-contact-value") }}</span>
        <input name="contact" v-model.trim="form.contact" :type="form.method === 'email' ? 'email' : 'text'"
          :autocomplete="form.method === 'email' ? 'email' : 'off'" minlength="3" maxlength="160" required />
      </label>
    </div>
    <label class="field">
      <span>{{ t("business-details") }}</span>
      <textarea name="details" v-model="form.details" :placeholder="t('business-details-hint')" minlength="10" maxlength="2500" rows="4" required />
    </label>
    <label class="field" v-if="promotion">
      <span>{{ t("business-brief") }} <small>{{ t("business-optional") }}</small></span>
      <textarea name="brief" v-model="form.brief" :placeholder="t('business-brief-hint')" maxlength="1500" rows="3" />
    </label>
    <div class="form-decoy" aria-hidden="true" inert>
      <label>Website<input name="website" v-model="form.website" tabindex="-1" autocomplete="off" /></label>
    </div>
    <label class="consent">
      <input name="consent" type="checkbox" v-model="form.consent" required />
      <span>{{ t("business-consent") }} <a href="/privacy" target="_blank" rel="noopener">{{ t("privacy") }}</a></span>
    </label>
    <p v-if="status === 'error' || status === 'limited'" class="form-error" role="alert" tabindex="-1" ref="result">
      {{ t(status === 'limited' ? 'business-limited' : 'business-error') }}
    </p>
    <Button class="business-submit" type="submit" variant="accent" size="lg" :disabled="status === 'sending'">
      {{ t(status === 'sending' ? 'business-sending' : 'business-submit') }}
    </Button>
  </form>
</template>

<style scoped lang="scss">
.business-form, .business-result { max-width: 47rem; border-top: 1px solid var(--color-grayscale-500); padding-top: 1.75rem; }
.business-form { display: grid; gap: 1.1rem; }
.form-grid { display: grid; gap: 1.1rem; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.field { display: grid; gap: .45rem; min-width: 0; font-weight: 800; }
.field small { color: var(--color-text-300); font-size: .8em; font-weight: 600; }
.field input, .field select, .field textarea {
  width: 100%; min-height: 2.8rem; padding: .65rem .85rem; border: 1px solid var(--color-beige-700);
  border-radius: .65rem; background-color: var(--color-beige-500); font-weight: 600; line-height: 1.35;
}
.field textarea { resize: vertical; }
.field :focus-visible, .consent input:focus-visible, .business-submit:focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 2px; }
.field ::placeholder { color: var(--color-text-300); }
.consent { display: flex; align-items: flex-start; gap: .65rem; line-height: 1.4; color: var(--color-text-300); }
.consent input { margin-top: .16rem; min-width: 1.05rem; min-height: 1.05rem; accent-color: var(--color-dark-blue-500); }
.consent a { text-decoration: underline; }
.form-error { color: #8a341f; font-weight: 800; }
.form-decoy { position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden; clip-path: inset(50%); }
.business-submit { justify-self: start; --color-accent-text-400: var(--color-black-400); }
.business-submit:disabled { opacity: .7; cursor: wait; }
.business-result p { margin-block: .55rem 1.25rem; }
.business-result a { display: inline-flex; }
@media (max-width: 580px) { .form-grid { grid-template-columns: minmax(0, 1fr); } }
</style>
