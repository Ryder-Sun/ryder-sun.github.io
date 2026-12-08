<script setup lang="ts">
import { computed, nextTick, reactive, ref } from "vue";
import Button from "../../components/Button.vue";
import { t } from "../../i18n/utils/translate";

const purposes = ["promotion", "collaboration", "speaking", "other"] as const;
const methods = ["email", "wechat", "other"] as const;
const form = reactive({ purpose: "", name: "", organization: "", method: "email", contact: "", details: "", product: "", brief: "", website: "", consent: false });
const extra = reactive({ briefUrl: "", payment: "", budget: "", timeline: "", deliverables: "" });
const promotion = computed(() => form.purpose === "promotion");
const status = ref<"idle" | "sending" | "success" | "error" | "limited">("idle");
const result = ref<HTMLElement | null>(null);
let requestId = "";
const copyStatus = ref<"idle" | "copied" | "error">("idle");

async function copyWechat() {
  try {
    await navigator.clipboard.writeText("NoneAlieZ");
    copyStatus.value = "copied";
  } catch {
    copyStatus.value = "error";
  }
}

async function submit() {
  if (status.value === "sending") return;
  const payload = { ...form, product: promotion.value ? form.product : "", brief: [form.brief, extra.briefUrl && `在线文档: ${extra.briefUrl}`, extra.payment && `结款方式: ${extra.payment}`, extra.budget && `预算: ${extra.budget}`, extra.timeline && `时间: ${extra.timeline}`, extra.deliverables && `交付: ${extra.deliverables}`].filter(Boolean).join("\n") };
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
    <Button render-as="a" variant="theme" href="/">{{ t("back-to-home") }}</Button>
  </section>
  <form v-else class="business-form" @submit.prevent="submit">
    <div class="form-grid">
      <label class="field">
        <span>{{ t("business-purpose") }}</span>
        <select name="purpose" v-model="form.purpose" required>
          <option value="" disabled hidden>{{ t("business-select") }}</option>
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
    <div v-if="form.method === 'wechat'" class="wechat-contact">
      <span>{{ t("business-my-wechat") }}</span>
      <button type="button" class="wechat-copy" @click="copyWechat" :aria-label="t('business-copy-wechat')">
        NoneAlieZ <span aria-hidden="true">⧉</span>
      </button>
      <span class="wechat-status" role="status">{{ copyStatus === "copied" ? t("business-copied") : copyStatus === "error" ? t("business-copy-error") : t("business-copy-hint") }}</span>
    </div>
    <label class="field">
      <span>{{ t("business-details") }}</span>
      <textarea name="details" v-model="form.details" :placeholder="t('business-details-hint')" minlength="10" maxlength="2500" rows="4" required />
    </label>
    <label class="field" v-if="promotion">
      <span>{{ t("business-brief") }} <small>{{ t("business-optional") }}</small></span>
      <textarea name="brief" v-model="form.brief" :placeholder="t('business-brief-hint')" maxlength="600" rows="3" />
    </label>
    <fieldset class="project-fields">
      <legend>{{ t("business-project") }}</legend>
      <label class="field"><span>{{ t("business-document") }} <small>{{ t("business-optional") }}</small></span><input v-model.trim="extra.briefUrl" type="url" maxlength="300" placeholder="https://" /></label>
      <div class="form-grid">
        <label class="field"><span>{{ t("business-payment") }} <small>{{ t("business-optional") }}</small></span><select v-model="extra.payment"><option value="">{{ t("business-select") }}</option><option value="CPE">CPE</option><option value="一口价 / Fixed fee">{{ t("business-fixed") }}</option><option value="置换 / Exchange">{{ t("business-exchange") }}</option><option value="其他 / Other">{{ t("business-other") }}</option></select></label>
        <label class="field"><span>{{ t("business-budget") }} <small>{{ t("business-optional") }}</small></span><input v-model.trim="extra.budget" maxlength="120" /></label>
      </div>
      <div class="form-grid">
        <label class="field"><span>{{ t("business-timeline") }} <small>{{ t("business-optional") }}</small></span><input v-model.trim="extra.timeline" maxlength="120" /></label>
        <label class="field"><span>{{ t("business-deliverables") }} <small>{{ t("business-optional") }}</small></span><input v-model.trim="extra.deliverables" maxlength="200" /></label>
      </div>
    </fieldset>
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
.business-form { display: grid; gap: 1.25rem; padding: clamp(1.25rem, 4vw, 2.5rem); border: 1px solid var(--color-beige-700); border-radius: 1.5rem; background: var(--color-background-400); }
.project-fields { display: grid; gap: 1.1rem; padding: 1.25rem; border: 1px solid var(--color-beige-700); border-radius: 1rem; }
.project-fields legend { padding-inline: .5rem; font-size: 1.15rem; font-weight: 900; }
.wechat-contact { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .75rem; padding: .85rem 1rem; border-radius: .75rem; background: var(--color-beige-500); font-weight: 700; }
.wechat-copy { padding: .35rem .65rem; border: 1px solid currentColor; border-radius: .5rem; font-weight: 900; cursor: pointer; }
.wechat-copy:focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 2px; }
.wechat-status { font-size: .85rem; color: var(--color-text-300); }
.form-grid { display: grid; gap: 1.1rem; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.field { display: grid; gap: .45rem; min-width: 0; font-weight: 800; }
.field small { color: var(--color-text-300); font-size: .8em; font-weight: 600; }
.field input, .field select, .field textarea {
  width: 100%; min-height: 2.8rem; padding: .65rem .85rem; border: 1px solid var(--color-beige-700);
  border-radius: .65rem; background-color: var(--color-beige-500); font-weight: 600; line-height: 1.35;
}
.field textarea { resize: vertical; }
.field select { color: var(--color-text-400); cursor: pointer; }
.field select:invalid { color: var(--color-text-300); }

@supports (appearance: base-select) and selector(select::picker(select)) {
  .field select, .field select::picker(select) { appearance: base-select; }
  .field select { display: flex; align-items: center; justify-content: space-between; gap: .65rem; }
  .field select::picker-icon {
    content: "";
    width: .45rem; height: .45rem; flex: 0 0 .45rem;
    border-right: 1.5px solid currentColor; border-bottom: 1.5px solid currentColor;
    transform: translateY(-2px) rotate(45deg);
    transition: transform 180ms var(--ease-power2-out);
  }
  .field select:open::picker-icon { transform: translateY(2px) rotate(225deg); }
  .field select::picker(select) {
    margin-block: .3rem;
    padding: .3rem;
    border: 0;
    border-radius: .75rem;
    background: var(--color-background-400);
    color: var(--color-text-400);
    box-shadow: 0 8px 25px rgb(45 42 36 / .18);
    opacity: 0;
    transform: translateY(-4px);
    transition: opacity 160ms var(--ease-power2-out), transform 180ms var(--ease-power2-out),
      display 180ms allow-discrete, overlay 180ms allow-discrete;
  }
  .field select:open::picker(select) { opacity: 1; transform: translateY(0); }
  @starting-style {
    .field select:open::picker(select) { opacity: 0; transform: translateY(-4px); }
  }
  .field option {
    display: flex;
    gap: .5rem;
    align-items: center;
    min-height: 2.65rem;
    padding: .55rem .6rem;
    border-radius: .5rem;
    font-weight: 700;
  }
  .field option:hover, .field option:focus-visible, .field option:checked { background: var(--color-beige-500); }
  .field option:focus-visible { outline-offset: -2px; }
  .field option::checkmark { order: 1; margin-left: auto; }
  @media (prefers-reduced-motion: reduce) {
    .field select::picker-icon, .field select::picker(select) { transition: none; }
    .field select::picker(select) { transform: none; }
  }
}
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
