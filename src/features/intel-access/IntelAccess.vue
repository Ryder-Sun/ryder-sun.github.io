<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import Button from "../../components/Button.vue";
import LangSwitch from "../../components/LangSwitch.vue";
import Logo from "../../components/Logo.vue";
import { locale } from "../../i18n/store";
import { useTranslations } from "../../i18n/composables/useTranslations";

type Invite = { id: string; label: string; kind: "single" | "permanent"; expires: number | null; used: number | null; revoked: number | null };
const ownerPage = location.pathname === "/intel-invites";
const code = ref("");
const label = ref("");
const expires = ref(localValue(new Date(Date.now() + 7 * 86400000)));
const authenticated = ref(false);
const loading = ref(ownerPage);
const busy = ref(false);
const error = ref("");
const notice = ref("");
const copyField = ref<HTMLInputElement>();
const codeField = ref<HTMLInputElement>();
const pending = ref("");
const invites = ref<Invite[]>([]);
const created = ref<{ code: string; link: string }>();
const copyState = ref(false);
const t = computed(() => locale.value === "zh" ? {
  home: "返回主页", preview: "公开情报", login: "情报引擎", manage: "邀请管理",
  description: "输入邀请码，查看完整情报。", code: "邀请码", ownerCode: "管理码", enter: "进入情报引擎", manageEnter: "进入管理",
  logging: "正在验证…", loading: "正在读取邀请…", badCode: "邀请码无效、已用过或已失效。", badOwner: "管理码无效。",
  limited: "操作过于频繁，请稍后重试。", unavailable: "连接暂时不可用，请重试。",
  label: "受邀人备注", expires: "访问截止时间", create: "生成一次性邀请", new: "分享这条邀请",
  copy: "复制链接", copied: "已复制", manual: "请选择并复制链接。", codeOnly: "邀请码",
  list: "已发出的邀请", empty: "还没有邀请。", unused: "未使用", active: "已兑换", revoked: "已撤销",
  expired: "已到期", permanent: "永久有效", revoke: "撤销", confirm: "确认撤销", cancel: "取消",
  revokeDone: "已撤销，已登录的访客也将失去访问权限。", invalidForm: "填写备注并选择未来一年内的截止时间。",
} : {
  home: "Home", preview: "Public preview", login: "Intelligence Engine", manage: "Manage invites",
  description: "Enter your invite code to open the full intelligence site.", code: "Invite code", ownerCode: "Admin code",
  enter: "Open Intelligence Engine", manageEnter: "Continue", logging: "Checking…", loading: "Loading invites…",
  badCode: "This invite code is invalid, already used, or expired.", badOwner: "This admin code is invalid.",
  limited: "Too many attempts. Try again shortly.", unavailable: "Couldn’t connect. Try again.",
  label: "Recipient note", expires: "Access expires", create: "Create one-time invite", new: "Share this invitation",
  copy: "Copy link", copied: "Copied", manual: "Select and copy the link.", codeOnly: "Invite code",
  list: "Invitations", empty: "No invitations yet.", unused: "Unused", active: "Redeemed", revoked: "Revoked",
  expired: "Expired", permanent: "No expiry", revoke: "Revoke", confirm: "Confirm revoke", cancel: "Cancel",
  revokeDone: "Invitation revoked, including any active sessions.", invalidForm: "Enter a note and an expiry within the next year.",
});

useTranslations();

function localValue(date: Date) {
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function status(invite: Invite) {
  if (invite.revoked) return t.value.revoked;
  if (invite.expires && invite.expires * 1000 <= Date.now()) return t.value.expired;
  return invite.kind === "permanent" ? t.value.permanent : invite.used ? t.value.active : t.value.unused;
}

function dateLabel(timestamp: number) {
  return new Intl.DateTimeFormat(locale.value === "zh" ? "zh-CN" : "en", {
    dateStyle: "medium", timeStyle: "short",
  }).format(timestamp * 1000);
}

async function request(route: string, body?: Record<string, string>) {
  return fetch(`/api/intel/${route}`, {
    method: body ? "POST" : "GET", cache: "no-store",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(10000),
  });
}

async function refresh() {
  const response = await request("invites");
  if (response.status === 401) {
    authenticated.value = false;
    invites.value = [];
    created.value = undefined;
    return;
  }
  if (!response.ok) throw new Error("list");
  invites.value = (await response.json()).invites;
  authenticated.value = true;
}

function resultMessage(status: number) {
  return status === 429 ? t.value.limited : t.value.unavailable;
}

async function signIn() {
  if (busy.value) return;
  error.value = "";
  busy.value = true;
  try {
    const response = await request(ownerPage ? "owner" : "redeem", { code: code.value.trim().toLowerCase() });
    if (response.ok) {
      code.value = "";
      if (ownerPage) await refresh();
      else location.replace("/intel/");
    } else {
      error.value = response.status === 401 ? (ownerPage ? t.value.badOwner : t.value.badCode) : resultMessage(response.status);
      await nextTick();
      codeField.value?.focus();
    }
  } catch { error.value = t.value.unavailable; }
  finally { busy.value = false; }
}

async function manage(action: "invites" | "revoke", id = "") {
  if (busy.value) return;
  error.value = "";
  notice.value = "";
  const date = new Date(expires.value);
  if (action === "invites" && (!label.value.trim() || !Number.isFinite(date.getTime()) || date <= new Date())) {
    error.value = t.value.invalidForm;
    return;
  }
  busy.value = true;
  try {
    const response = await request(action, action === "invites" ? { label: label.value, expires: date.toISOString() } : { id });
    if (response.status === 401) {
      await refresh();
      return;
    }
    if (!response.ok) {
      error.value = response.status === 422 ? t.value.invalidForm : resultMessage(response.status);
      return;
    }
    if (action === "invites") {
      const data = await response.json();
      created.value = { code: data.code, link: `${location.origin}/intel-access#${data.code}` };
      copyState.value = false;
      label.value = "";
    } else {
      pending.value = "";
      created.value = undefined;
      notice.value = t.value.revokeDone;
    }
    await refresh();
  } catch { error.value = t.value.unavailable; }
  finally { busy.value = false; }
}

async function copyLink() {
  if (!created.value) return;
  try {
    await navigator.clipboard.writeText(created.value.link);
    copyState.value = true;
  } catch {
    copyField.value?.select();
    notice.value = t.value.manual;
  }
}

onMounted(async () => {
  if (!ownerPage) {
    const fragment = location.hash.slice(1);
    if (fragment) {
      history.replaceState(null, "", location.pathname);
      if (/^[a-f0-9]{48}$/i.test(fragment)) code.value = fragment;
    }
    return;
  }
  try { await refresh(); }
  catch { error.value = t.value.unavailable; }
  finally { loading.value = false; }
});
</script>

<template>
  <header class="access-header">
    <a class="brand" href="/" :aria-label="t.home"><Logo /></a>
    <div class="header-links"><a href="/intel-preview">{{ t.preview }}</a><LangSwitch /></div>
  </header>
  <main :class="['access', { 'access-admin': authenticated }]">
    <h1>{{ ownerPage ? t.manage : t.login }}</h1>
    <p v-if="!ownerPage" class="intro">{{ t.description }}</p>
    <p v-if="loading" role="status" class="intro">{{ t.loading }}</p>
    <form v-else-if="!authenticated" class="access-form" @submit.prevent="signIn">
      <label>
        <span>{{ ownerPage ? t.ownerCode : t.code }}</span>
        <input ref="codeField" v-model="code" type="password" autocomplete="off" autocapitalize="off"
          spellcheck="false" required maxlength="64" :aria-invalid="!!error" :aria-describedby="error ? 'access-error' : undefined" />
      </label>
      <Button variant="accent" type="submit" :disabled="busy">{{ busy ? t.logging : ownerPage ? t.manageEnter : t.enter }}</Button>
    </form>
    <template v-else>
      <form class="admin-form" @submit.prevent="manage('invites')">
        <label><span>{{ t.label }}</span><input v-model.trim="label" required maxlength="80" /></label>
        <label><span>{{ t.expires }}</span><input v-model="expires" type="datetime-local" required /></label>
        <Button variant="accent" type="submit" :disabled="busy">{{ t.create }}</Button>
      </form>
      <section v-if="created" class="share">
        <h2>{{ t.new }}</h2>
        <div class="share-line">
          <input ref="copyField" readonly :value="created.link" :aria-label="t.new" @focus="copyField?.select()" />
          <Button variant="theme" type="button" @click="copyLink">{{ copyState ? t.copied : t.copy }}</Button>
        </div>
        <label class="code-line"><span>{{ t.codeOnly }}</span><input readonly :value="created.code" @focus="($event.target as HTMLInputElement).select()" /></label>
      </section>
      <section class="invites">
        <h2>{{ t.list }}</h2>
        <p v-if="!invites.length">{{ t.empty }}</p>
        <ul v-else>
          <li v-for="invite in invites" :key="invite.id">
            <div><strong>{{ invite.label }}</strong><span class="invite-meta">{{ status(invite) }}<template v-if="invite.expires"> · {{ dateLabel(invite.expires) }}</template></span></div>
            <div v-if="!invite.revoked && (!invite.expires || invite.expires * 1000 > Date.now())" class="invite-actions">
              <template v-if="pending === invite.id">
                <button type="button" :disabled="busy" @click="manage('revoke', invite.id)">{{ t.confirm }}</button>
                <button type="button" @click="pending = ''">{{ t.cancel }}</button>
              </template>
              <button v-else type="button" @click="pending = invite.id">{{ t.revoke }}</button>
            </div>
          </li>
        </ul>
      </section>
    </template>
    <p v-if="error" id="access-error" class="error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
  </main>
</template>

<style scoped>
.access-header { max-width: 74rem; margin-inline: auto; padding: 1.25rem var(--space-outer); display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand { width: clamp(5.3rem, 18vw, 8rem); }
.header-links { display: flex; align-items: center; gap: clamp(.6rem, 2.5vw, 1.25rem); font-weight: 800; }
.header-links > a:hover { text-decoration: underline; text-underline-offset: .3em; }
.access { width: min(100% - 2rem, 28rem); margin: clamp(4rem, 11vh, 8rem) auto 3rem; }
.access-admin { width: min(100% - 2rem, 63rem); margin-top: clamp(3rem, 8vh, 6rem); }
h1 { font-size: clamp(2.75rem, 8vw, 5rem); font-weight: 900; line-height: 1; letter-spacing: -.03em; text-wrap: balance; }
h2 { font-size: 1.4rem; font-weight: 900; }
.intro { margin-top: 1rem; color: var(--color-text-300); font-size: 1.08rem; line-height: 1.55; }
.access-form, .admin-form { margin-top: 1.7rem; padding-top: 1.4rem; border-top: 1px solid var(--color-grayscale-500); display: grid; gap: 1rem; }
.admin-form { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; align-items: end; }
label { display: grid; gap: .42rem; min-width: 0; font-weight: 800; }
input { min-width: 0; width: 100%; min-height: 2.8rem; padding: .6rem .8rem; border: 1px solid var(--color-beige-700); border-radius: .65rem; background: var(--color-beige-500); font: inherit; }
input[aria-invalid="true"] { border-color: #8a341f; }
.button { --color-accent-text-400: var(--color-black-400); }
.button:disabled, button:disabled { opacity: .65; }
.error, .notice { margin-top: 1rem; font-weight: 800; line-height: 1.4; }
.error { color: #8a341f; }
.share, .invites { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid var(--color-grayscale-500); }
.share-line { display: flex; gap: .55rem; margin-block: .65rem; }
.code-line { font-size: .9rem; }
.invites li { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; padding-block: .75rem; border-bottom: 1px solid var(--color-grayscale-500); overflow-wrap: anywhere; }
.invite-meta { display: block; color: var(--color-text-300); font-size: .88rem; }
.invite-actions { display: flex; gap: .4rem; }
.invite-actions button { padding: .45rem .65rem; border-radius: 99px; background: var(--color-beige-500); color: #81351f; font-weight: 800; }
:where(input, button, a):focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 3px; }
@media (max-width: 620px) { .admin-form { grid-template-columns: minmax(0, 1fr); } }
</style>
