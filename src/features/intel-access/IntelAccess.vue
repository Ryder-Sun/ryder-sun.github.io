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
if (!ownerPage) {
  locale.value = "zh";
  document.documentElement.lang = "zh-CN";
}
const code = ref("");
const inviteProof = ref("");
const registration = ref(false);
const trialEnded = ref(false);
const contactCopyNotice = ref("");
const serviceContacts = [
  { name: "邹欣", email: "zouxin@bza.edu.cn" },
  { name: "孙铭浩", email: "sunminghao@zgci.ac.cn" },
];
const serviceWeChat = "NoneAlieZ";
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
const search = ref("");
const expandedPerson = ref("");
const created = ref<{ code: string; link: string }>();
const copyState = ref(false);
const t = computed(() => locale.value === "zh" ? {
  home: "返回主页", preview: "公开情报", login: "情报引擎", manage: "邀请管理",
  description: "首次使用短码，请打开专属邀请链接并完成登记。", code: "邀请码", ownerPassword: "管理密码", enter: "进入情报引擎", manageEnter: "进入管理",
  returning: "有效期内，用同一浏览器可以直接回访。如需重新验证，可以再输入原邀请码。换浏览器、清除网站数据或邀请过期后，请联系邀请人。",
  linkNeeded: "请打开邀请人发给你的专属链接，再使用这个短码。",
  shareHint: "首次访问请分享完整邀请链接。",
  trialEnded: "试用期已结束",
  trialContact: "如果想继续试用或体验完整服务，请联系邹欣或孙铭浩。",
  wechat: "微信", copyContact: "复制", contactCopied: "已复制到剪贴板", contactCopyFailed: "复制失败，请手动复制。",
  logging: "正在验证…", loading: "正在读取邀请…", badCode: "邀请码无效或已过期。", badOwner: "管理密码不正确。",
  limited: "操作过于频繁，请稍后重试。", unavailable: "连接暂时不可用，请重试。",
  label: "受邀人备注", expires: "访问截止时间", create: "生成专属邀请", new: "分享这条邀请",
  copy: "复制链接", copied: "已复制", manual: "请选择并复制链接。", codeOnly: "邀请码",
  list: "受邀人员", empty: "还没有邀请。", unused: "待登记", active: "访问有效", revoked: "已撤销",
  expired: "已到期", permanent: "永久有效", revoke: "撤销", confirm: "确认撤销", cancel: "取消",
  revokeDone: "已撤销，已登录的访客也将失去访问权限。", invalidForm: "填写备注并选择未来一年内的截止时间。",
  name: "姓名", contact: "联系方式（邮箱、微信或手机）", affiliation: "访问名义", company: "公司名称",
  personal: "个人", organization: "公司", registration: "首次登记",
  bound: "邀请已绑定其他浏览器。请使用原浏览器，或联系邀请人换发。",
  privacy: "隐私说明", consent: "我同意登记这些信息，并记录我在情报引擎内访问的板块、停留时间和打开的帖子。",
  device: "登记后绑定当前浏览器，有效期内可反复进入。", invalidProfile: "请检查姓名、联系方式和公司名称。",
  activity: "访问记录（近 90 天）", noActivity: "暂无访问记录。", visits: "次访问", time: "分钟可见停留",
  refreshActivity: "刷新访问记录", opened: "次打开",
  overview: "行为总览", window: "近 90 天", visitors: "有访问记录的人", sectionViews: "板块访问", postOpens: "帖子打开",
  viewingTime: "可见停留分钟", sectionBreakdown: "各板块活动", person: "人员", access: "访问权限", details: "详情", hide: "收起",
  search: "搜索姓名、联系方式或邀请备注", noResults: "没有匹配的人员或邀请。", issue: "新建邀请", invitations: "邀请", moreInvites: "个邀请",
  last: "最近访问", edit: "调整有效期", save: "保存", changed: "有效期已更新。", noEdit: "该邀请已到期或撤销。",
  sections: { home: "情报总览", "ai-dynamics": "AI 资讯", industry: "产业动态", "policy-intel": "政策情报", papers: "前沿论文" },
} : {
  home: "Home", preview: "Public preview", login: "Intelligence Engine", manage: "Manage invites",
  description: "If this is your first visit with a short code, open your invitation link and register.", code: "Invite code", ownerPassword: "Admin password",
  returning: "Return in the same browser until your invitation expires. You can reuse your code if prompted. Contact your inviter if you switch browsers, clear site data, or your invitation expires.",
  linkNeeded: "Open the invitation link from your inviter to use this short code.",
  shareHint: "Share the full invitation link for a first visit.",
  trialEnded: "Your trial has ended",
  trialContact: "Contact 邹欣 or 孙铭浩 to continue your trial or try the full service.",
  wechat: "WeChat", copyContact: "Copy", contactCopied: "Copied to clipboard", contactCopyFailed: "Couldn’t copy. Please copy the text manually.",
  enter: "Open Intelligence Engine", manageEnter: "Continue", logging: "Checking…", loading: "Loading invites…",
  badCode: "This invite code is invalid or has expired.", badOwner: "The admin password is incorrect.",
  limited: "Too many attempts. Try again shortly.", unavailable: "Couldn’t connect. Try again.",
  label: "Recipient note", expires: "Access expires", create: "Create an invite", new: "Share this invitation",
  copy: "Copy link", copied: "Copied", manual: "Select and copy the link.", codeOnly: "Invite code",
  list: "Invitees", empty: "No invitations yet.", unused: "Pending registration", active: "Active access", revoked: "Revoked",
  expired: "Expired", permanent: "No expiry", revoke: "Revoke", confirm: "Confirm revoke", cancel: "Cancel",
  revokeDone: "Invitation revoked, including any active sessions.", invalidForm: "Enter a note and an expiry within the next year.",
  name: "Name", contact: "Contact (email, WeChat, or phone)", affiliation: "Visiting as", company: "Company name",
  personal: "Individual", organization: "Company", registration: "First-time registration",
  bound: "This invite is linked to another browser. Use that browser or ask your inviter for a replacement.",
  privacy: "Privacy notice", consent: "I agree to provide these details and have my section visits, viewing time, and opened posts recorded.",
  device: "Register to bind this browser. You can return until your access expires.", invalidProfile: "Check your name, contact details, and company.",
  activity: "Activity (last 90 days)", noActivity: "No visits recorded.", visits: "visits", time: "minutes visible",
  refreshActivity: "Refresh activity", opened: "opens",
  overview: "Activity overview", window: "Last 90 days", visitors: "Visitors with activity", sectionViews: "Section views", postOpens: "Post opens",
  viewingTime: "Visible minutes", sectionBreakdown: "Activity by section", person: "Person", access: "Access", details: "Details", hide: "Hide",
  search: "Search by name, contact, or invite note", noResults: "No matching people or invitations.", issue: "New invitation", invitations: "Invitations", moreInvites: "invitations",
  last: "Last visit", edit: "Change expiry", save: "Save", changed: "Expiry updated.", noEdit: "The invite already expired or was revoked.",
  sections: { home: "Overview", "ai-dynamics": "AI news", industry: "Industry", "policy-intel": "Policy", papers: "Research papers" },
});

useTranslations();

const people = computed(() => {
  const groups = new Map<string, Invite[]>();
  for (const invite of invites.value) {
    const key = invite.name && invite.contact
      ? JSON.stringify([invite.name.trim().toLowerCase(), invite.contact.trim().toLowerCase()]) : invite.id;
    const group = groups.get(key);
    if (group) group.push(invite);
    else groups.set(key, [invite]);
  }
  return [...groups].map(([key, group]) => {
    const profile = group[0]!;
    const representative = group.find(canManage) ?? profile;
    const activity = new Map<string, Activity>();
    let views = 0, opens = 0, last = 0;
    for (const invite of group) {
      for (const entry of invite.activity) {
        const target = JSON.stringify([entry.section, entry.detail || ""]);
        const combined = activity.get(target);
        if (combined) {
          combined.visits += entry.visits;
          combined.seconds += entry.seconds;
          combined.last = Math.max(combined.last, entry.last);
        } else activity.set(target, { ...entry });
        if (entry.detail) opens += entry.visits;
        else views += entry.visits;
        last = Math.max(last, entry.last);
      }
    }
    return { key, profile, representative, group, views, opens, last,
      activity: [...activity.values()].sort((a, b) => b.last - a.last) };
  }).sort((a, b) => Number(Boolean(b.profile.name)) - Number(Boolean(a.profile.name)) || b.last - a.last);
});

const filteredPeople = computed(() => {
  const query = search.value.trim().toLowerCase();
  return people.value.filter(person => !query || person.group.some(invite =>
    [invite.name, invite.contact, invite.company, invite.label].some(value => value?.toLowerCase().includes(query))));
});

const overview = computed(() => {
  const totals = { visitors: 0, views: 0, opens: 0, seconds: 0 };
  const sections = new Map(Object.entries(t.value.sections).map(([key, label]) => [key, { key, label, views: 0, opens: 0 }]));
  for (const person of people.value) {
    if (person.profile.name && person.last) totals.visitors++;
    totals.views += person.views;
    totals.opens += person.opens;
    for (const entry of person.activity) {
      const section = sections.get(entry.section);
      if (!section) continue;
      if (entry.detail) section.opens += entry.visits;
      else { section.views += entry.visits; totals.seconds += entry.seconds; }
    }
  }
  const bars = [...sections.values()];
  return { ...totals, bars, max: Math.max(1, ...bars.flatMap(section => [section.views, section.opens])) };
});

function canManage(invite: Invite) {
  return !invite.revoked && (!invite.expires || invite.expires * 1000 > Date.now());
}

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
    if (!ownerPage && inviteProof.value) payload.proof = inviteProof.value;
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
      if (!ownerPage && response.status === 410) {
        trialEnded.value = true;
        registration.value = false;
        return;
      }
      if (!ownerPage && response.status === 409) {
        registration.value = true;
        await nextTick();
        document.getElementById("invite-name")?.focus();
        return;
      }
      const result = !ownerPage && response.status === 403 ? await response.json() : null;
      error.value = response.status === 401 ? (ownerPage ? t.value.badOwner : t.value.badCode)
        : result ? (result.error === "invite_link_required" ? t.value.linkNeeded : t.value.bound)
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
      const fragment = data.shortCode ? `${data.shortCode}.${data.code}` : data.code;
      created.value = { code: data.shortCode || data.code, link: `${location.origin}/intel-access#${fragment}` };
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

async function copyContact(value: string) {
  try {
    await navigator.clipboard.writeText(value);
    contactCopyNotice.value = t.value.contactCopied;
  } catch {
    contactCopyNotice.value = t.value.contactCopyFailed;
  }
}

function readInviteLink() {
  const fragment = location.hash.slice(1);
  if (!fragment) return;
  history.replaceState(null, "", location.pathname);
  const short = /^([2-9A-HJ-NP-Z]{2}-[2-9A-HJ-NP-Z]{2})\.([a-f0-9]{48})$/i.exec(fragment);
  if (short || /^[a-f0-9]{48}$/i.test(fragment)) {
    inviteProof.value = short?.[2]?.toLowerCase() ?? "";
    code.value = short?.[1]?.toUpperCase() ?? fragment;
    registration.value = false;
    error.value = "";
  }
}

onMounted(async () => {
  if (!ownerPage) {
    readInviteLink();
    window.addEventListener("hashchange", readInviteLink);
    try {
      const response = await request("status");
      if (response.ok && (await response.json()).ended) trialEnded.value = true;
    } catch { /* An unavailable status check does not block entering a new invitation. */ }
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
  <header :class="['access-header', { 'access-header-guest': !ownerPage }]">
    <a v-if="ownerPage" class="brand" href="/" :aria-label="t.home"><Logo /></a>
    <div class="header-links"><a href="/intel-preview">{{ t.preview }}</a><LangSwitch /></div>
  </header>
  <main :class="['access', { 'access-admin': authenticated }]">
    <h1>{{ ownerPage ? t.manage : t.login }}</h1>
    <aside v-if="!ownerPage && trialEnded" class="trial-notice" aria-labelledby="trial-ended">
      <div role="status">
        <h2 id="trial-ended">{{ t.trialEnded }}</h2>
        <p>{{ t.trialContact }}</p>
      </div>
      <dl>
        <div v-for="person in serviceContacts" :key="person.email">
          <dt>{{ person.name }}</dt>
          <dd><button type="button" :aria-label="t.copyContact + ' ' + person.email" @click="copyContact(person.email)">{{ person.email }}</button></dd>
        </div>
        <div>
          <dt>{{ t.wechat }}</dt>
          <dd><button type="button" :aria-label="t.copyContact + ' ' + serviceWeChat" @click="copyContact(serviceWeChat)">{{ serviceWeChat }}</button></dd>
        </div>
      </dl>
      <p v-if="contactCopyNotice" class="invite-meta" role="status">{{ contactCopyNotice }}</p>
    </aside>
    <p v-else-if="!ownerPage" class="intro">{{ t.description }}</p>
    <p v-if="!ownerPage && !trialEnded" id="invite-returning" class="returning">{{ t.returning }}</p>
    <p v-if="loading" role="status" class="intro">{{ t.loading }}</p>
    <form v-else-if="!authenticated" class="access-form" @submit.prevent="signIn">
      <label>
        <span>{{ ownerPage ? t.ownerPassword : t.code }}</span>
        <input ref="codeField" v-model="code" :type="ownerPage || code.length > 5 ? 'password' : 'text'"
          :autocomplete="ownerPage ? 'current-password' : 'off'" :autocapitalize="ownerPage ? 'off' : 'characters'"
          :placeholder="ownerPage ? undefined : 'AB-CD'" spellcheck="false" required :maxlength="ownerPage ? 128 : 64"
          :aria-invalid="!!error" :aria-describedby="error ? 'access-error' : ownerPage ? undefined : trialEnded ? 'trial-ended' : 'invite-returning'"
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
      <section class="overview" aria-labelledby="activity-overview">
        <div class="invite-list-header">
          <h2 id="activity-overview">{{ t.overview }}</h2>
          <span class="invite-meta">{{ t.window }}</span>
        </div>
        <dl class="overview-totals">
          <div><dt>{{ t.visitors }}</dt><dd>{{ overview.visitors }}</dd></div>
          <div><dt>{{ t.sectionViews }}</dt><dd>{{ overview.views }}</dd></div>
          <div><dt>{{ t.postOpens }}</dt><dd>{{ overview.opens }}</dd></div>
          <div><dt>{{ t.viewingTime }}</dt><dd>{{ (overview.seconds / 60).toFixed(1) }}</dd></div>
        </dl>
        <figure class="section-chart">
          <figcaption>{{ t.sectionBreakdown }}</figcaption>
          <div class="chart-legend" aria-hidden="true">
            <span class="views-key">{{ t.sectionViews }}</span><span class="opens-key">{{ t.postOpens }}</span>
          </div>
          <ul>
            <li v-for="bar in overview.bars" :key="bar.key">
              <span>{{ bar.label }}</span>
              <div class="chart-bars">
                <progress class="views-bar" :aria-label="bar.label + ' · ' + t.sectionViews" :value="bar.views" :max="overview.max" />
                <progress class="opens-bar" :aria-label="bar.label + ' · ' + t.postOpens" :value="bar.opens" :max="overview.max" />
              </div>
              <div class="chart-values" aria-hidden="true"><span>{{ bar.views }}</span><span>{{ bar.opens }}</span></div>
            </li>
          </ul>
        </figure>
      </section>
      <section class="invites" aria-labelledby="invitees">
        <div class="invite-list-header">
          <h2 id="invitees">{{ t.list }}</h2>
          <Button variant="theme" type="button" :disabled="busy || refreshing" @click="refreshActivity(true)">{{ t.refreshActivity }}</Button>
        </div>
        <details class="issue">
          <summary>{{ t.issue }}</summary>
          <form class="admin-form" @submit.prevent="manage('invites')">
            <label><span>{{ t.label }}</span><input v-model.trim="label" required maxlength="80" /></label>
            <label><span>{{ t.expires }}</span><input v-model="expires" type="datetime-local" required /></label>
            <Button variant="accent" type="submit" :disabled="busy">{{ t.create }}</Button>
          </form>
          <section v-if="created" class="share">
            <h3>{{ t.new }}</h3>
            <p class="invite-meta">{{ t.shareHint }}</p>
            <div class="share-line">
              <input ref="copyField" readonly :value="created.link" :aria-label="t.new" @focus="copyField?.select()" />
              <Button variant="theme" type="button" @click="copyLink">{{ copyState ? t.copied : t.copy }}</Button>
            </div>
            <label class="code-line"><span>{{ t.codeOnly }}</span><input readonly :value="created.code" @focus="($event.target as HTMLInputElement).select()" /></label>
          </section>
        </details>
        <input v-if="people.length" v-model="search" class="person-search" type="search" :aria-label="t.search" :placeholder="t.search" />
        <p v-if="!filteredPeople.length" class="empty-state">{{ people.length ? t.noResults : t.empty }}</p>
        <table v-else class="people-table" :aria-label="t.list">
          <thead>
            <tr>
              <th scope="col">{{ t.person }}</th>
              <th scope="col">{{ t.access }}</th>
              <th scope="col" class="desktop-value">{{ t.sectionViews }}</th>
              <th scope="col" class="desktop-value">{{ t.postOpens }}</th>
              <th scope="col" class="desktop-value">{{ t.last }}</th>
              <th scope="col">{{ t.details }}</th>
            </tr>
          </thead>
          <tbody v-for="person in filteredPeople" :key="person.key">
            <tr>
              <th scope="row">
                {{ person.profile.name || person.profile.label }}
                <span v-if="person.profile.name" class="invite-meta">
                  {{ person.profile.affiliation === 'company' ? person.profile.company : t.personal }}
                </span>
              </th>
              <td>
                <span class="access-status" :class="{ 'access-live': canManage(person.representative) && person.representative.used }">
                  {{ status(person.representative) }}
                </span>
                <span v-if="person.representative.expires" class="invite-meta expiry">{{ dateLabel(person.representative.expires) }}</span>
                <span v-if="person.group.length > 1" class="invite-meta">{{ person.group.length }} {{ t.moreInvites }}</span>
              </td>
              <td class="desktop-value numeric">{{ person.views }}</td>
              <td class="desktop-value numeric">{{ person.opens }}</td>
              <td class="desktop-value">{{ person.last ? dateLabel(person.last) : '—' }}</td>
              <td>
                <button class="row-toggle" type="button" :aria-expanded="expandedPerson === person.key"
                  :aria-label="(expandedPerson === person.key ? t.hide : t.details) + ' · ' + (person.profile.name || person.profile.label)"
                  @click="expandedPerson = expandedPerson === person.key ? '' : person.key">
                  {{ expandedPerson === person.key ? t.hide : t.details }}
                </button>
              </td>
            </tr>
            <tr v-if="expandedPerson === person.key" class="person-expanded">
              <td colspan="6">
                <div class="person-details">
                  <div v-if="person.profile.name">
                    <h3>{{ t.activity }}</h3>
                    <p v-if="person.profile.contact" class="invite-meta">{{ person.profile.contact }}</p>
                    <p v-if="!person.activity.length" class="empty-state">{{ t.noActivity }}</p>
                    <ul v-else class="activity-log">
                      <li v-for="entry in person.activity" :key="JSON.stringify([entry.section, entry.detail])">
                        <span>
                          {{ t.sections[entry.section as keyof typeof t.sections] }} ·
                          <template v-if="entry.detail">{{ entry.detail }} · {{ entry.visits }} {{ t.opened }}</template>
                          <template v-else>{{ entry.visits }} {{ t.visits }} · {{ (entry.seconds / 60).toFixed(1) }} {{ t.time }}</template>
                        </span>
                        <span class="invite-meta">{{ dateLabel(entry.last) }}</span>
                      </li>
                    </ul>
                  </div>
                  <div>
                    <h3>{{ t.invitations }}</h3>
                    <ul class="person-invites">
                      <li v-for="invite in person.group" :key="invite.id">
                        <div>
                          <strong>{{ invite.label }}</strong>
                          <span class="invite-meta">{{ status(invite) }}<template v-if="invite.expires"> · {{ dateLabel(invite.expires) }}</template></span>
                        </div>
                        <div v-if="canManage(invite)" class="invite-actions">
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
                      </li>
                    </ul>
                  </div>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </template>
    <p v-if="error" id="access-error" class="error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
  </main>
</template>

<style scoped>
.access-header { max-width: 74rem; margin-inline: auto; padding: 1.25rem var(--space-outer); display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.access-header-guest { justify-content: flex-end; }
.brand { width: clamp(5.3rem, 18vw, 8rem); }
.header-links { display: flex; align-items: center; gap: clamp(.6rem, 2.5vw, 1.25rem); font-weight: 800; }
.header-links > a:hover { text-decoration: underline; text-underline-offset: .3em; }
.access { width: min(100% - 2rem, 28rem); margin: clamp(4rem, 11vh, 8rem) auto 3rem; }
.access-admin { width: min(100% - 2rem, 69rem); margin-top: clamp(1.5rem, 5vh, 3rem); }
h1 { font-size: clamp(2.75rem, 8vw, 5rem); font-weight: 900; line-height: 1; letter-spacing: -.03em; text-wrap: balance; }
.access-admin h1 { font-size: clamp(2.3rem, 5vw, 3.7rem); }
h2 { font-size: 1.4rem; font-weight: 900; }
h3 { font-size: 1rem; font-weight: 850; }
.intro { margin-top: 1rem; color: var(--color-text-300); font-size: 1.08rem; line-height: 1.55; }
.returning { margin-top: .7rem; color: var(--color-text-300); font-size: .9rem; line-height: 1.6; }
.trial-notice { margin: 1rem 0; padding: 1rem; border: 1px solid var(--color-beige-700); border-radius: .8rem; background: var(--color-beige-500); }
.trial-notice h2 { margin-bottom: .35rem; }
.trial-notice dl { margin: .65rem 0 0; display: grid; gap: .3rem; }
.trial-notice dl > div { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 .65rem; }
.trial-notice dt { min-width: 3rem; font-weight: 750; }
.trial-notice dd { margin: 0; }
.trial-notice button { min-height: 2.3rem; padding: .25rem .55rem; border: 1px solid var(--color-beige-700); border-radius: .5rem; background: var(--color-beige-400); color: var(--color-dark-blue-500); user-select: text; }
.trial-notice button:hover { text-decoration: underline; text-underline-offset: .18rem; }
.access-form, .admin-form { margin-top: 1.7rem; padding-top: 1.4rem; border-top: 1px solid var(--color-grayscale-500); display: grid; gap: 1rem; }
.admin-form { margin: 0; border: 0; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; align-items: end; }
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
.overview { margin-top: 1.75rem; border-top: 1px solid var(--color-beige-700); padding-top: 1rem; }
.overview-totals { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .5rem 1rem; margin: .75rem 0 1.25rem; }
.overview-totals > div { padding: .5rem 0; }
.overview-totals dt { font-size: .85rem; color: var(--color-text-300); }
.overview-totals dd { margin: .25rem 0 0; font-size: clamp(1.85rem, 3.7vw, 2.75rem); font-weight: 850; line-height: 1; }
.numeric, .overview-totals dd, .chart-values { font-variant-numeric: tabular-nums; }
.section-chart { --chart-views: var(--color-dark-blue-500); --chart-opens: #a44a26; display: grid; grid-template-columns: 1fr auto; gap: .65rem 1.25rem; margin: 0; padding: 1rem; background: var(--color-beige-500); border-radius: .8rem; }
.section-chart figcaption { font-weight: 850; }
.chart-legend { display: flex; gap: .45rem 1rem; flex-wrap: wrap; font-size: .8rem; align-items: center; }
.chart-legend span { display: flex; align-items: center; gap: .4rem; }
.chart-legend span::before { content: ""; inline-size: .65rem; block-size: .65rem; background: var(--series); border-radius: 2px; }
.views-key, .views-bar { --series: var(--chart-views); }
.opens-key, .opens-bar { --series: var(--chart-opens); }
.section-chart ul { grid-column: 1 / -1; display: grid; gap: .45rem; padding: 0; margin: 0; list-style: none; }
.section-chart li { display: grid; grid-template-columns: minmax(5.5rem, 19%) minmax(0, 1fr) minmax(1.8rem, auto); align-items: center; gap: .7rem; font-size: .86rem; }
.chart-bars, .chart-values { display: grid; gap: .18rem; }
.chart-values { font-size: .72rem; line-height: 1; text-align: end; }
.chart-bars progress { display: block; appearance: none; width: 100%; height: .42rem; border: 0; border-radius: .1rem; overflow: hidden; accent-color: var(--series); background: var(--color-beige-700); }
.chart-bars progress::-webkit-progress-bar { background: var(--color-beige-700); }
.chart-bars progress::-webkit-progress-value { background: var(--series); }
.chart-bars progress::-moz-progress-bar { background: var(--series); }
.error { color: #8a341f; }
.share, .invites { margin-top: 1.6rem; padding-top: 1rem; border-top: 1px solid var(--color-beige-700); }
.invite-list-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .75rem; }
.share-line { display: flex; gap: .55rem; margin-block: .65rem; }
.code-line { font-size: .9rem; }
.issue { margin: .85rem 0; padding: .75rem 1rem; border: 1px solid var(--color-beige-700); border-radius: .65rem; }
.issue summary { cursor: pointer; font-weight: 850; }
.person-search { margin: 0 0 .75rem; max-width: 28rem; }
.people-table { width: 100%; border-collapse: collapse; text-align: start; }
.people-table th, .people-table td { padding: .7rem .6rem; border-bottom: 1px solid var(--color-beige-700); vertical-align: middle; overflow-wrap: anywhere; }
.people-table th { text-align: start; }
.people-table thead { background: var(--color-beige-500); font-size: .84rem; }
.invite-meta { display: block; color: var(--color-text-300); font-size: .84rem; }
.access-status { display: inline-block; font-size: .85rem; font-weight: 750; }
.access-live { color: var(--color-dark-blue-500); }
.expiry { margin-top: .15rem; }
.row-toggle { padding: .5rem .65rem; border: 1px solid var(--color-beige-700); border-radius: .5rem; font-weight: 800; }
.row-toggle[aria-expanded="true"] { background: var(--color-beige-500); }
.people-table .person-expanded td { background: var(--color-beige-500); padding: 1rem; }
.person-details { display: grid; grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr); gap: 1.4rem; }
.activity-log, .person-invites { margin: .45rem 0 0; padding: 0; list-style: none; }
.activity-log li, .person-invites li { padding: .6rem 0; border-bottom: 1px solid var(--color-beige-700); font-size: .88rem; }
.person-invites li:last-child, .activity-log li:last-child { border: 0; }
.activity-log li > span + span, .person-invites .invite-actions { margin-top: .25rem; }
.empty-state { padding: .65rem 0; color: var(--color-text-300); }
.invite-edit { display: flex; flex-wrap: wrap; align-items: end; gap: .55rem; margin-top: .6rem; }
.invite-edit button { padding: .45rem .65rem; font-weight: 800; border-radius: .5rem; background: var(--color-beige-700); }
.invite-actions { display: flex; flex-wrap: wrap; gap: .4rem; }
.invite-actions button { padding: .45rem .65rem; border: 1px solid var(--color-beige-700); border-radius: .5rem; color: #81351f; font-weight: 800; }
:where(input, button, a, summary):focus-visible { outline: 2px solid var(--color-dark-blue-500); outline-offset: 3px; }
@media (max-width: 700px) {
  .admin-form, .person-details { grid-template-columns: minmax(0, 1fr); }
  .overview-totals { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .people-table .desktop-value { display: none; }
}
@media (max-width: 450px) {
  .section-chart { grid-template-columns: minmax(0, 1fr); }
  .section-chart li { grid-template-columns: minmax(4.75rem, 26%) minmax(0, 1fr) minmax(1.1rem, auto); }
}
</style>
