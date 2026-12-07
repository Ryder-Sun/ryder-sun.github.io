<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import Button from "../../components/Button.vue";
import LangSwitch from "../../components/LangSwitch.vue";
import Logo from "../../components/Logo.vue";
import { locale } from "../../i18n/store";
import { useTranslations } from "../../i18n/composables/useTranslations";

type Activity = { section: string; detail?: string; visits: number; seconds: number; last: number };
type Invite = {
  id: string; label: string; kind: "single" | "permanent"; expires: number | null;
  used: number | null; revoked: number | null; name: string | null; contact: string | null;
  affiliation: "personal" | "company" | null; company: string | null; activity: Activity[];
};
const ownerPage = location.pathname === "/intel-invites";
const code = ref("");
const registration = ref(false);
const name = ref("");
const contact = ref("");
const affiliation = ref<"personal" | "company">("personal");
const company = ref("");
const consent = ref(false);
const editing = ref("");
const editExpiry = ref("");
const label = ref("");
const expires = ref(localValue(new Date(Date.now() + 7 * 86400000)));
const authenticated = ref(false);
const loading = ref(ownerPage);
const busy = ref(false);
const refreshing = ref(false);
let activityTimer: number | undefined;
let refreshSequence = 0;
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
  description: "输入邀请码，查看完整情报。", code: "邀请码", ownerPassword: "管理密码", enter: "进入情报引擎", manageEnter: "进入管理",
  logging: "正在验证…", loading: "正在读取邀请…", badCode: "邀请码无效、已用过或已失效。", badOwner: "管理密码不正确。",
  limited: "操作过于频繁，请稍后重试。", unavailable: "连接暂时不可用，请重试。",
  label: "受邀人备注", expires: "访问截止时间", create: "生成专属邀请", new: "分享这条邀请",
  copy: "复制链接", copied: "已复制", manual: "请选择并复制链接。", codeOnly: "邀请码",
  list: "已发出的邀请", empty: "还没有邀请。", unused: "未使用", active: "已兑换", revoked: "已撤销",
  expired: "已到期", permanent: "永久有效", revoke: "撤销", confirm: "确认撤销", cancel: "取消",
  revokeDone: "已撤销，已登录的访客也将失去访问权限。", invalidForm: "填写备注并选择未来一年内的截止时间。",
  name: "姓名", contact: "联系方式（邮箱、微信或手机）", affiliation: "访问名义", company: "公司名称",
  personal: "个人", organization: "公司", registration: "首次登记",
  bound: "邀请已绑定其他浏览器。请使用原浏览器，或联系邀请人换发。",
  privacy: "隐私说明", consent: "我同意登记这些信息，并记录我在情报引擎内访问的板块、停留时间和打开的帖子。",
  device: "登记后绑定当前浏览器，有效期内可反复进入。", invalidProfile: "请检查姓名、联系方式和公司名称。",
  activity: "访问记录（近 90 天）", noActivity: "暂无访问记录。", visits: "次访问", time: "分钟可见停留",
  refreshActivity: "刷新访问记录", opened: "次打开",
  last: "最近访问", edit: "调整有效期", save: "保存", changed: "有效期已更新。", noEdit: "该邀请已到期或撤销。",
  sections: { home: "情报总览", "ai-dynamics": "AI 资讯", industry: "产业动态", "policy-intel": "政策情报", papers: "前沿论文" },
} : {
  home: "Home", preview: "Public preview", login: "Intelligence Engine", manage: "Manage invites",
  description: "Enter your invite code to open the full intelligence site.", code: "Invite code", ownerPassword: "Admin password",
  enter: "Open Intelligence Engine", manageEnter: "Continue", logging: "Checking…", loading: "Loading invites…",
  badCode: "This invite code is invalid, already used, or expired.", badOwner: "The admin password is incorrect.",
  limited: "Too many attempts. Try again shortly.", unavailable: "Couldn’t connect. Try again.",
  label: "Recipient note", expires: "Access expires", create: "Create an invite", new: "Share this invitation",
  copy: "Copy link", copied: "Copied", manual: "Select and copy the link.", codeOnly: "Invite code",
  list: "Invitations", empty: "No invitations yet.", unused: "Unused", active: "Redeemed", revoked: "Revoked",
  expired: "Expired", permanent: "No expiry", revoke: "Revoke", confirm: "Confirm revoke", cancel: "Cancel",
  revokeDone: "Invitation revoked, including any active sessions.", invalidForm: "Enter a note and an expiry within the next year.",
  name: "Name", contact: "Contact (email, WeChat, or phone)", affiliation: "Visiting as", company: "Company name",
  personal: "Individual", organization: "Company", registration: "First-time registration",
  bound: "This invite is linked to another browser. Use that browser or ask your inviter for a replacement.",
  privacy: "Privacy notice", consent: "I agree to provide these details and have my section visits, viewing time, and opened posts recorded.",
  device: "Register to bind this browser. You can return until your access expires.", invalidProfile: "Check your name, contact details, and company.",
  activity: "Activity (last 90 days)", noActivity: "No visits recorded.", visits: "visits", time: "minutes visible",
  refreshActivity: "Refresh activity", opened: "opens",
  last: "Last visit", edit: "Change expiry", save: "Save", changed: "Expiry updated.", noEdit: "The invite already expired or was revoked.",
  sections: { home: "Overview", "ai-dynamics": "AI news", industry: "Industry", "policy-intel": "Policy", papers: "Research papers" },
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

async function request(route: string, body?: Record<string, string | boolean>) {
  return fetch(`/api/intel/${route}`, {
    method: body ? "POST" : "GET", cache: "no-store",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(10000),
  });
}

async function refresh() {
  const sequence = ++refreshSequence;
  const response = await request("invites");
  if (sequence !== refreshSequence) return;
  if (response.status === 401) {
    authenticated.value = false;
    invites.value = [];
    created.value = undefined;
    return;
  }
  if (!response.ok) throw new Error("list");
  const data = await response.json();
  if (sequence !== refreshSequence) return;
  invites.value = data.invites;
  authenticated.value = true;
}

async function refreshActivity(showError = false) {
  if (!authenticated.value || busy.value || refreshing.value || document.hidden) return;
  refreshing.value = true;
  try { await refresh(); }
  catch { if (showError) error.value = t.value.unavailable; }
  finally { refreshing.value = false; }
}

const resumeActivity = () => void refreshActivity();

function resultMessage(status: number) {
  return status === 429 ? t.value.limited : t.value.unavailable;
}

async function signIn() {
  if (busy.value) return;
  error.value = "";
  busy.value = true;
  try {
    const payload: Record<string, string | boolean> = ownerPage ? { password: code.value } : { code: code.value.trim().toLowerCase() };
    if (!ownerPage && registration.value) Object.assign(payload, {
      name: name.value, contact: contact.value, affiliation: affiliation.value,
      company: company.value, consent: consent.value,
    });
    const response = await request(ownerPage ? "owner" : "redeem", payload);
    if (response.ok) {
      code.value = "";
      if (ownerPage) await refresh();
      else location.replace("/intel/");
    } else {
      if (!ownerPage && response.status === 409) {
        registration.value = true;
        await nextTick();
        document.getElementById("invite-name")?.focus();
        return;
      }
      error.value = response.status === 401 ? (ownerPage ? t.value.badOwner : t.value.badCode)
        : !ownerPage && response.status === 403 ? t.value.bound
        : response.status === 422 ? t.value.invalidProfile : resultMessage(response.status);
      await nextTick();
      if (!registration.value) codeField.value?.focus();
    }
  } catch { error.value = t.value.unavailable; }
  finally { busy.value = false; }
}

async function manage(action: "invites" | "revoke" | "expiry", id = "") {
  if (busy.value) return;
  error.value = "";
  notice.value = "";
  const date = new Date(action === "expiry" ? editExpiry.value : expires.value);
  if (action !== "revoke" && ((action === "invites" && !label.value.trim()) || !Number.isFinite(date.getTime()) || date <= new Date())) {
    error.value = t.value.invalidForm;
    return;
  }
  busy.value = true;
  try {
    const response = await request(action, action === "invites" ? { label: label.value, expires: date.toISOString() }
      : action === "expiry" ? { id, expires: date.toISOString() } : { id });
    if (response.status === 401) {
      await refresh();
      return;
    }
    if (!response.ok) {
      error.value = response.status === 422 ? t.value.invalidForm : response.status === 409 ? t.value.noEdit : resultMessage(response.status);
      return;
    }
    if (action === "invites") {
      const data = await response.json();
      created.value = { code: data.code, link: `${location.origin}/intel-access#${data.code}` };
      copyState.value = false;
      label.value = "";
    } else if (action === "expiry") {
      editing.value = "";
      notice.value = t.value.changed;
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

function readInviteLink() {
  const fragment = location.hash.slice(1);
  if (!fragment) return;
  history.replaceState(null, "", location.pathname);
  if (/^[a-f0-9]{48}$/i.test(fragment)) {
    code.value = fragment;
    registration.value = false;
    error.value = "";
  }
}

onMounted(async () => {
  if (!ownerPage) {
    readInviteLink();
    window.addEventListener("hashchange", readInviteLink);
    return;
  }
  activityTimer = window.setInterval(resumeActivity, 15000);
  document.addEventListener("visibilitychange", resumeActivity);
  window.addEventListener("focus", resumeActivity);
  try { await refresh(); }
  catch { error.value = t.value.unavailable; }
  finally { loading.value = false; }
});
onUnmounted(() => {
  window.removeEventListener("hashchange", readInviteLink);
  document.removeEventListener("visibilitychange", resumeActivity);
  window.removeEventListener("focus", resumeActivity);
  window.clearInterval(activityTimer);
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
        <span>{{ ownerPage ? t.ownerPassword : t.code }}</span>
        <input ref="codeField" v-model="code" type="password" :autocomplete="ownerPage ? 'current-password' : 'off'" autocapitalize="off"
          spellcheck="false" required :maxlength="ownerPage ? 128 : 64" :aria-invalid="!!error" :aria-describedby="error ? 'access-error' : undefined"
          @input="registration = false" />
      </label>
      <fieldset v-if="registration" class="registration">
        <legend>{{ t.registration }}</legend>
        <p class="invite-meta">{{ t.device }}</p>
        <label><span>{{ t.name }}</span><input id="invite-name" v-model.trim="name" autocomplete="name" maxlength="80" required /></label>
        <label><span>{{ t.contact }}</span><input v-model.trim="contact" minlength="3" maxlength="160" required /></label>
        <label><span>{{ t.affiliation }}</span><select v-model="affiliation"><option value="personal">{{ t.personal }}</option><option value="company">{{ t.organization }}</option></select></label>
        <label v-if="affiliation === 'company'"><span>{{ t.company }}</span><input v-model.trim="company" autocomplete="organization" maxlength="120" required /></label>
        <label class="registration-consent"><input v-model="consent" type="checkbox" required /><span>{{ t.consent }} <a href="/privacy" target="_blank" rel="noopener">{{ t.privacy }}</a></span></label>
      </fieldset>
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
        <div class="invite-list-header">
          <h2>{{ t.list }}</h2>
          <Button variant="theme" type="button" :disabled="busy || refreshing" @click="refreshActivity(true)">{{ t.refreshActivity }}</Button>
        </div>
        <p v-if="!invites.length">{{ t.empty }}</p>
        <ul v-else>
          <li v-for="invite in invites" :key="invite.id">
            <div><strong>{{ invite.label }}</strong><span class="invite-meta">{{ status(invite) }}<template v-if="invite.expires"> · {{ dateLabel(invite.expires) }}</template></span></div>
            <div v-if="!invite.revoked && (!invite.expires || invite.expires * 1000 > Date.now())" class="invite-actions">
              <template v-if="pending === invite.id">
                <button type="button" :disabled="busy" @click="manage('revoke', invite.id)">{{ t.confirm }}</button>
                <button type="button" @click="pending = ''">{{ t.cancel }}</button>
              </template>
              <template v-else>
                <button v-if="invite.expires" type="button" @click="editing = invite.id; editExpiry = localValue(new Date(invite.expires * 1000))">{{ t.edit }}</button>
                <button type="button" @click="pending = invite.id">{{ t.revoke }}</button>
              </template>
            </div>
            <form v-if="editing === invite.id" class="invite-edit" @submit.prevent="manage('expiry', invite.id)">
              <label><span>{{ t.expires }}</span><input v-model="editExpiry" type="datetime-local" required /></label>
              <button type="submit" :disabled="busy">{{ t.save }}</button>
              <button type="button" @click="editing = ''">{{ t.cancel }}</button>
            </form>
            <details v-if="invite.name" class="invite-details">
              <summary>{{ invite.name }} · {{ invite.affiliation === 'company' ? invite.company : t.personal }} · {{ t.activity }}</summary>
              <p class="invite-meta">{{ invite.contact }}</p>
              <p v-if="!invite.activity.length" class="invite-meta">{{ t.noActivity }}</p>
              <ul v-else>
                <li v-for="entry in invite.activity" :key="JSON.stringify([entry.section, entry.detail])">
                  {{ t.sections[entry.section as keyof typeof t.sections] }} ·
                  <template v-if="entry.detail">{{ entry.detail }} · {{ entry.visits }} {{ t.opened }}</template>
                  <template v-else>{{ entry.visits }} {{ t.visits }} · {{ (entry.seconds / 60).toFixed(1) }} {{ t.time }}</template>
                  <span class="invite-meta">{{ t.last }} {{ dateLabel(entry.last) }}</span>
                </li>
              </ul>
            </details>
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
input, select { min-width: 0; width: 100%; min-height: 2.8rem; padding: .6rem .8rem; border: 1px solid var(--color-beige-700); border-radius: .65rem; background: var(--color-beige-500); font: inherit; }
input[aria-invalid="true"] { border-color: #8a341f; }
.button { --color-accent-text-400: var(--color-black-400); }
.button:disabled, button:disabled { opacity: .65; }
.error, .notice { margin-top: 1rem; font-weight: 800; line-height: 1.4; }
.registration { display: grid; gap: .8rem; min-width: 0; border: 0; margin: 0; padding: 0; }
.registration legend { margin-bottom: .4rem; font-weight: 900; }
.registration-consent { display: flex; align-items: baseline; gap: .5rem; font-size: .86rem; font-weight: 650; }
.registration-consent input { width: 1rem; min-height: 1rem; flex: 0 0 1rem; accent-color: var(--color-dark-blue-500); }
.registration-consent a { text-decoration: underline; }
.invite-details, .invite-edit { flex-basis: 100%; }
.invite-details summary { font-weight: 800; cursor: pointer; }
.invite-details li { display: block; }
.invite-edit { display: flex; flex-wrap: wrap; align-items: end; gap: .55rem; }
.invite-edit button { padding: .5rem .75rem; font-weight: 800; border-radius: 99px; background: var(--color-beige-500); }
.error { color: #8a341f; }
.share, .invites { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid var(--color-grayscale-500); }
.invite-list-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .75rem; }
.share-line { display: flex; gap: .55rem; margin-block: .65rem; }
.code-line { font-size: .9rem; }
.invites li { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; padding-block: .75rem; border-bottom: 1px solid var(--color-grayscale-500); overflow-wrap: anywhere; }
.invite-meta { display: block; color: var(--color-text-300); font-size: .88rem; }
.invite-actions { display: flex; gap: .4rem; }
.invite-actions button { padding: .45rem .65rem; border-radius: 99px; background: var(--color-beige-500); color: #81351f; font-weight: 800; }
:where(input, button, a):focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 3px; }
@media (max-width: 620px) { .admin-form { grid-template-columns: minmax(0, 1fr); } }
</style>
