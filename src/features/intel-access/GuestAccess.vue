<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";

const zh = ref(true);
const text = (cn: string, en: string) => zh.value ? cn : en;
const brand = "/intel-brand/engine.png";
const institute = "/intel-brand/zgci.svg";
const code = ref("");
const proof = ref("");
const registration = ref(false);
const emailMode = ref<"activate" | "return">();
const email = ref("");
const otp = ref("");
const challenge = ref("");
const sent = ref(false);
const resendAt = ref(0);
const waiting = ref(false);
let resendTimer: number | undefined;

function clearEmailVerification() {
  window.clearTimeout(resendTimer);
  resendAt.value = 0;
  challenge.value = otp.value = "";
  sent.value = waiting.value = false;
}

function selectEmailMode(mode?: "activate" | "return") {
  clearEmailVerification();
  emailMode.value = mode;
  email.value = "";
  error.value = "";
}
const ended = ref(false);
const expires = ref<number>();
const busy = ref(false);
const error = ref("");
const contact = ref("");
const fullName = ref("");
const organization = ref(false);
const employer = ref("");
const terms = ref(false);
const hk = ref(false);
const analytics = ref(false);
const blocked = navigator.doNotTrack === "1" || Boolean((navigator as Navigator & {globalPrivacyControl?: boolean}).globalPrivacyControl);
const entry = ref<HTMLInputElement>();
const firstName = ref<HTMLInputElement>();
const panel = ref<HTMLDialogElement>();
const info = ref<"privacy" | "terms" | "contact">("privacy");
const feedback = ref("");
const contacts = [
  {label: "邹欣", value: "zouxin@bza.edu.cn"},
  {label: "孙铭浩", value: "sunminghao@zgci.ac.cn"},
  {label: "微信", value: "NoneAlieZ"},
];
const validity = computed(() => expires.value
  ? new Intl.DateTimeFormat(zh.value ? "zh-CN" : "en", {timeZone: "Asia/Shanghai", dateStyle: "medium", timeStyle: "short"}).format(expires.value * 1000)
  : "");
const accessPath = location.hostname === "intel.ryder-sun-ai.com" ? "/" : "/intel/";
let destination = "";
let sequence = 0;
const notice = "trial-20261219-v1";
watch(zh, () => { document.documentElement.lang = zh.value ? "zh-CN" : "en"; });

function readLink() {
  const part = location.hash.slice(1);
  if (!part) return;
  history.replaceState(null, "", location.pathname);
  const token = /^([2-9A-HJ-NP-Z]{2}-[2-9A-HJ-NP-Z]{2})\.([a-f0-9]{48})$/i.exec(part);
  if (token || /^[a-f0-9]{48}$/i.test(part)) {
    sequence++;
    busy.value = false;
    proof.value = token?.[2]?.toLowerCase() || "";
    code.value = token?.[1]?.toUpperCase() || part;
    error.value = "";
    ended.value = registration.value = terms.value = hk.value = analytics.value = false;
    selectEmailMode();
    fullName.value = contact.value = employer.value = "";
    destination = "";
  } else if (/^(?:home|ai-dynamics|industry|policy-intel|papers|tech-frontier|university-eco|following|favorites)(?:[/?][a-z0-9_?%&=./-]{1,280})?$/i.test(part)) {
    destination = "#" + part;
  }
}

function changeCode() {
  error.value = "";
  code.value = code.value.trim();
  if (code.value.length <= 5) {
    const value = code.value.toUpperCase().replace(/[\s-]/g, "");
    code.value = value.length === 4 ? value.slice(0, 2) + "-" + value.slice(2) : value;
  }
}

async function sendEmailCode() {
  if (busy.value || waiting.value) return;
  const field = document.getElementById("trial-work-email") as HTMLInputElement | null;
  if (!field?.reportValidity()) return;
  const token = ++sequence;
  waiting.value = true;
  error.value = "";
  try {
    const response = await redeem({
      emailAction: "send", email: email.value,
      ...(emailMode.value === "activate" ? invitationCredential() : {}),
    });
    if (token !== sequence) return;
    if (response.status !== 202) {
      error.value = emailError(response.status);
      return;
    }
    const result = await response.json();
    if (token !== sequence) return;
    challenge.value = result.challenge;
    otp.value = "";
    sent.value = true;
    resendAt.value = Date.now() + 60000;
    window.clearTimeout(resendTimer);
    resendTimer = window.setTimeout(() => { resendAt.value = 0; }, 60000);
    await nextTick();
    document.getElementById("trial-email-code")?.focus();
  } catch {
    if (token === sequence) error.value = emailError(503);
  } finally {
    if (token === sequence) waiting.value = false;
  }
}

function emailError(status: number) {
  return status === 401 ? text("验证码错误或已失效，请核对或重新发送。", "The code is incorrect or expired. Check it or request a new code.")
    : status === 429 ? text("尝试次数较多，请稍后重试。", "Too many attempts. Try again later.")
    : text("邮箱验证暂时不可用，请稍后再试。", "Email verification is temporarily unavailable.");
}

function invitationCredential() {
  return { code: code.value.trim().toLowerCase(), proof: proof.value || undefined };
}

function redeem(payload: object) {
  return fetch("/api/intel/redeem", {
    method: "POST", credentials: "same-origin", cache: "no-store", redirect: "error",
    signal: AbortSignal.timeout(12000), headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

async function signIn() {
  if (busy.value || waiting.value) return;
  const token = ++sequence;
  error.value = "";
  busy.value = true;
  try {
    const profile = registration.value ? {name: fullName.value, contact: contact.value,
      affiliation: organization.value ? "company" : "personal", company: organization.value ? employer.value : "",
      consent: terms.value, hkProcessing: hk.value, notice, analytics: analytics.value && !blocked} : {};
    if (emailMode.value && (!challenge.value || !/^[0-9]{6}$/.test(otp.value))) {
      error.value = text("请先获取并输入六位验证码。", "Request and enter the six-digit email code.");
      return;
    }
    const payload = emailMode.value ? {emailAction: "verify", challenge: challenge.value, otp: otp.value, ...profile}
      : {...invitationCredential(), ...profile};
    const response = await redeem(payload);
    if (token !== sequence) return;
    if (response.ok) {
      code.value = proof.value = "";
      location.replace(accessPath + destination);
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (response.status === 410) {
      ended.value = true;
      registration.value = false;
      code.value = proof.value = "";
    } else if (response.status === 409 && (data.error === "registration_required" || data.error === "email_required")) {
      if (data.notice !== notice) {
        error.value = text("试用条款已更新，请重新打开专属邀请链接。", "Terms have changed. Please reopen your invitation link.");
        return;
      }
      if (data.error === "email_required") {
        selectEmailMode("activate");
        organization.value = true;
      }
      expires.value = data.expires;
      registration.value = true;
      ended.value = false;
      await nextTick();
      (emailMode.value ? document.getElementById("trial-work-email") : firstName.value)?.focus({ preventScroll: true });
    } else {
      error.value = emailMode.value ? emailError(response.status) : response.status === 429 ? text("尝试次数较多，请稍后再试。", "Too many attempts. Please try again later.")
        : data.error === "invite_link_required" ? text("首次使用请打开完整的专属邀请链接，短码用于原浏览器回访。", "Open the full invitation link on your first visit. Short codes work in registered browsers.")
        : data.error === "device_mismatch" ? text("邀请已绑定其他浏览器。请使用原浏览器或联系项目组。", "Use the registered browser or contact the project team.")
        : response.status === 422 ? text("请检查姓名、联系方式和单位名称。", "Check your name, contact details and organization.")
        : response.status === 401 ? text("邀请码无效，请检查并重新输入。", "Check your invitation code and try again.")
        : text("暂时无法验证，请稍后重试。", "Verification is temporarily unavailable.");
    }
  } catch { error.value = text("连接超时，请稍后重试。", "Connection timed out. Please try again."); }
  finally { if (token === sequence) busy.value = false; }
}

function openInfo(topic: typeof info.value) {
  info.value = topic;
  feedback.value = "";
  panel.value?.showModal();
}
async function copy(value: string) {
  try {
    await navigator.clipboard.writeText(value);
    feedback.value = text("已复制 ", "Copied ") + value;
  } catch {
    feedback.value = text("请长按或选择联系方式后复制。", "Select the contact detail to copy it.");
  }
}
async function back() {
  selectEmailMode();
  registration.value = false;
  terms.value = hk.value = analytics.value = false;
  error.value = "";
  await nextTick();
  entry.value?.focus();
}
onMounted(async () => {
  readLink();
  window.addEventListener("hashchange", readLink);
  if (code.value) return;
  const token = sequence;
  try {
    const response = await fetch("/api/intel/status", {cache:"no-store", signal: AbortSignal.timeout(5000)});
    if (response.ok && (await response.json()).ended && token === sequence && !code.value) ended.value = true;
  } catch { /* Entering a valid link still works if the status request fails. */ }
});
onUnmounted(() => {
  sequence++;
  window.clearTimeout(resendTimer);
  window.removeEventListener("hashchange", readLink);
});
</script>

<template>
  <div class="trial" :lang="zh ? 'zh-CN' : 'en'">
    <header class="top">
      <img :src="brand" alt="情报引擎 Intelligence Engine" width="147" />
      <nav>
        <a href="/intel-preview" target="_blank" rel="noreferrer">{{ text("公开预览", "Public preview") }} <span aria-hidden="true">↗</span></a>
        <button type="button" class="lang" @click="zh = !zh" :aria-label="text('Switch to English','切换至中文')">{{ text("EN", "中") }}</button>
      </nav>
    </header>
    <main class="workspace" :class="{ expanded: registration }">
      <section class="overview" :aria-label="text('产品介绍','About')">
        <div class="lede">
          <p class="eyebrow"><i />{{ text("机构试用版", "INSTITUTIONAL TRIAL") }}</p>
          <h2>{{ text("情报引擎", "Intelligence Engine") }}</h2>
          <p class="description">{{ text("为高校和政府机构汇集政策、产业与科研动态，持续跟进重点议题。", "Track policy, industry and research developments relevant to universities and public agencies.") }}</p>
        </div>
        <svg class="streams" viewBox="0 0 480 198" fill="none" aria-hidden="true">
          <defs>
            <pattern id="matrix" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".9" fill="#c5b69f" opacity=".56"/></pattern>
            <linearGradient id="fade"><stop stop-color="#f5efe5" stop-opacity="0"/><stop offset=".2" stop-color="#ffab85"/><stop offset=".8" stop-color="#ff693e"/><stop offset="1" stop-color="#ffa678" stop-opacity=".1"/></linearGradient>
          </defs>
          <rect width="480" height="198" fill="url(#matrix)"/>
          <g stroke="url(#fade)" stroke-width="1.1">
            <path v-for="n in 18" :key="n" :d="'M-6 '+ (6+n*10) +' C84 '+(35+n*5)+' 102 '+(198-n*6.5)+' 182 '+(94+n*2)+' S292 '+ (19+n*3) +' 345 71 S420 '+(201-n*10)+' 495 '+(168-n*7)" :opacity="n===9 ? 1 : .48"/>
          </g>
          <path d="M-5 122 C89 129 107 150 182 112 S289 19 345 71 S425 112 490 72" stroke="#d56036" stroke-width="1.6"/>
          <g v-for="([x,y],n) in [[80,131],[182,112],[345,71]]" :key="n" :transform="'translate('+x+' '+y+')'">
            <circle r="11" fill="#ff693e" fill-opacity=".13"/><circle r="5" fill="#ff693e" stroke="#fffbf5" stroke-width="2"/>
          </g>
        </svg>
        <div class="owner"><img :src="institute" alt="中关村两院" width="107" /><span>{{ text("产品归属", "Product of") }}<strong>中关村两院</strong></span></div>
      </section>
      <section class="entry" aria-labelledby="guest-title">
        <div :key="registration ? 2 : 1" class="step">
          <div v-if="registration" class="back">
            <button type="button" @click="back" :disabled="busy">← {{ text("更换邀请码", "Change code") }}</button>
            <span>{{ text("邀请码已验证", "Code verified") }}</span>
          </div>
          <h1 id="guest-title">{{ registration ? text("完善试用信息", "Complete registration") : ended ? text("试用期已结束", "Your trial has ended") : text("受邀访问", "Invited access") }}</h1>
          <template v-if="ended">
            <p class="hint" role="status">{{ text("如需继续试用或体验完整服务，请联系邹欣或孙铭浩。", "Contact 邹欣 or 孙铭浩 to extend your trial or arrange full access.") }}</p>
            <button class="primary" @click="openInfo('contact')">{{ text("联系项目组", "Contact us") }} <span aria-hidden="true">↗</span></button>
            <button class="again" @click="ended = false; back()">{{ text("使用新的邀请", "Use another invitation") }}</button>
          </template>
          <form v-else @submit.prevent="signIn">
            <div v-if="emailMode" class="email-fields">
              <p v-if="emailMode === 'return'" class="hint">{{ text("用已激活的受邀邮箱登录。换设备时可以重新验证。", "Sign in with your activated invitation email on any device.") }}</p>
              <label class="field"><span>{{ text("受邀邮箱", "Invited email") }}</span>
                <input id="trial-work-email" v-model.trim="email" type="email" autocomplete="email" required maxlength="160"
                  :disabled="waiting || busy" @input="challenge = ''; otp = ''; sent = false" />
              </label>
              <button type="button" class="again" :disabled="waiting || busy || !!resendAt" @click="sendEmailCode">
                {{ waiting ? text("正在发送…", "Sending…") : resendAt ? text("1 分钟后可重新发送", "Resend available in one minute") : text("发送邮箱验证码", "Send email code") }}
              </button>
              <p v-if="sent" class="hint" role="status">{{ text("如果邮箱符合邀请条件，验证码会发送到该邮箱，10 分钟内有效。", "If the address is eligible, a code will be sent and will expire in 10 minutes.") }}</p>
              <label v-if="sent" class="field"><span>{{ text("邮箱验证码", "Email code") }}</span>
                <input id="trial-email-code" v-model.trim="otp" type="text" inputmode="numeric" autocomplete="one-time-code"
                  pattern="[0-9]{6}" maxlength="6" required :disabled="busy" />
              </label>
            </div>
            <template v-if="!registration && !emailMode">
              <p class="hint">{{ proof || code.length === 48 ? text("已从专属链接填入邀请码，请继续验证。", "Your link filled the code. Continue to verify it.") : text("首次访问请打开项目组发给你的专属邀请链接。", "For a first visit, open your personal invitation link.") }}</p>
              <label class="field"><span>{{ text("邀请码","Invite code") }}</span>
                <input class="code" ref="entry" v-model="code" @input="changeCode" :type="code.length > 5 ? 'password' : 'text'"
                  placeholder="AB-CD" :disabled="busy" autocapitalize="characters" autocomplete="off" spellcheck="false"
                  required maxlength="64" minlength="4" :aria-invalid="!!error" :aria-describedby="error ? 'trial-error' : 'returning'" />
              </label>
            </template>
            <template v-if="registration">
              <p class="hint">{{ validity ? text("有效期至 ", "Access until ") + validity + text("（北京时间）", " (UTC+8)") : text("登记后绑定当前浏览器。", "Your invitation will be linked to this browser.") }}</p>
              <div class="fields">
                <label class="field"><span>{{ text("姓名","Name") }}</span><input id="invite-name" ref="firstName" v-model.trim="fullName" autocomplete="name" required maxlength="80" /></label>
                <label v-if="!emailMode" class="field"><span>{{ text("联系方式","Contact") }}</span><input v-model.trim="contact" :placeholder="text('邮箱、微信或手机','Email, WeChat or phone')" minlength="3" required maxlength="160" /></label>
              </div>
              <fieldset v-if="!emailMode">
                <legend>{{ text("访问身份","Visiting as") }}</legend>
                <div class="segment">
                  <label v-for="org in [false, true]" :key="String(org)" :class="{chosen: organization === org}">
                    <input type="radio" name="affiliation" v-model="organization" :value="org" />
                    {{ org ? text("单位 / 机构","Organization") : text("个人","Individual") }}
                  </label>
                </div>
              </fieldset>
              <label v-if="organization" class="field employer"><span>{{ text("单位全称","Organization name") }}</span><input v-model.trim="employer" autocomplete="organization" required maxlength="120" /></label>
              <div class="consents">
                <label><input type="checkbox" v-model="terms" required /><span>{{ text("我已阅读并同意","I accept the ") }}<button type="button" @click.prevent="openInfo('terms')">{{ text("《试用与知识产权条款》","Trial terms") }}</button>{{ text("和"," and ") }}<button type="button" @click.prevent="openInfo('privacy')">{{ text("《隐私说明》","Privacy notice") }}</button></span></label>
                <label><input type="checkbox" v-model="hk" required /><span>{{ text("我单独同意由项目组在中国香港服务器处理登记信息、浏览器标识和使用记录，范围见隐私说明。","I separately agree to processing my registration, browser identifier and usage records on servers in Hong Kong, China, as described in the privacy notice.") }}</span></label>
                <label v-if="!blocked"><input type="checkbox" v-model="analytics" /><span>{{ text("允许记录访问板块、停留时长和打开的文章标题以改进服务（可选）。","Allow collection of visited sections, time viewed and opened titles to improve the service (optional).") }}</span></label>
              </div>
            </template>
            <p v-if="error" id="trial-error" role="alert" class="error">{{ error }}</p>
            <button v-if="!emailMode || sent" type="submit" class="primary" :disabled="busy || waiting">{{ busy ? text("正在验证…","Verifying…") : emailMode === 'return' ? text("登录", "Sign in") : registration ? text("进入情报引擎","Enter workspace") : text("验证邀请码","Verify invitation") }}
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>
            </button>
            <button v-if="!registration" type="button" class="again" :disabled="busy || waiting"
              @click="selectEmailMode(emailMode ? undefined : 'return')">{{ emailMode ? text("使用邀请链接", "Use invitation link") : text("用邮箱验证码登录", "Sign in with an email code") }}</button>
            <p v-if="!emailMode" id="returning" class="returning">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 2 4 5v6c0 5 4 9 8 11 4-2 8-6 8-11V5zM8 11l3 3 5-5"/></svg>
              {{ text("邀请仅限本人使用。有效期内可用当前浏览器反复访问，换设备或清除网站数据后请联系项目组。","For your use only. Return in this browser during the trial. Contact us if you switch devices or clear site data.") }}
            </p>
          </form>
          <div v-if="!ended" class="help">{{ text("需要试用或专场演示？","Need a trial or a demo?") }} <button type="button" @click="openInfo('contact')">{{ text("联系项目组","Contact us") }} ↗</button></div>
        </div>
      </section>
    </main>
    <footer class="bottom">
      <span>{{ text("试用版仅展示部分公开来源的精选内容", "Trial access includes selected public-source material.") }}</span>
      <nav>
        <button type="button" @click="openInfo('privacy')">{{ text("隐私说明","Privacy") }}</button>
        <button type="button" @click="openInfo('terms')">{{ text("试用与知识产权条款","Trial terms & IP") }}</button>
      </nav>
    </footer>
    <dialog ref="panel" aria-labelledby="info-title" @click.self="panel?.close()">
      <article>
        <header><h2 id="info-title">{{ info === 'contact' ? text("服务与合作","Contact the team") : info === 'terms' ? text("试用与知识产权条款","Trial terms & intellectual property") : text("隐私说明","Privacy notice") }}</h2>
          <button class="close" type="button" :aria-label="text('关闭','Close')" @click="panel?.close()">×</button>
        </header>
        <div v-if="info === 'terms'" class="copy">
          <h3>{{ text("试用范围","Access") }}</h3>
          <p>{{ text("本产品归属中关村两院。邀请在授权期限内仅供受邀人试用评估。请勿转让链接、邀请码或会话，勿批量采集、绕过访问限制、转售或对外分发资料。发生滥用时，项目组可暂停或撤销访问。","This product belongs to 中关村两院. Only the invitee may evaluate it during the authorized period. Do not share links, codes or sessions, bulk-collect data, bypass controls, resell or redistribute material. Misuse may result in suspension or revocation.") }}</p>
          <h3>{{ text("内容权利与使用","Content rights and use") }}</h3>
          <p>{{ text("第三方文章、论文、商标和图像的权利归各自权利人。试用不授予复制传播或商业使用许可。引用请核对原文、注明来源，依法取得必要授权。","Original publishers and rights holders retain rights in articles, papers, marks and images. The trial does not grant redistribution or commercial rights. Check and cite the original source and obtain any required permission.") }}</p>
          <h3>{{ text("核验与反馈","Verification and feedback") }}</h3>
          <p>{{ text("摘要、翻译、关联和趋势可能由 AI 辅助生成，存在遗漏、误差或滞后。政策和法律事项以正式文件为准。请对重要决策独立核验。如有侵权、撤稿或纠错请求，请提供来源链接并联系项目组。","AI-assisted summaries, translations and trends can contain errors or lag behind. Verify decisions independently and rely on official documents for policy or legal matters. Send corrections or rights requests with the original link to the project team.") }}</p>
        </div>
        <div v-else-if="info === 'privacy'" class="copy">
          <h3>{{ text("谁处理哪些信息","Who processes your information") }}</h3>
          <p>{{ text("中关村两院情报引擎项目组通过本试用站收集姓名、联系方式、访问身份及单位名称（选择单位时），用于核验邀请、提供访问及处理服务请求。仅填写工作联络所必需的信息，请勿提交敏感、涉密信息或第三方资料。","The 中关村两院 Intelligence Engine project team collects your name, contact, visitor type and organization (if applicable) to verify the invitation, provide access and respond to service requests. Do not submit sensitive, classified or third-party data.") }}</p>
          <h3>{{ text("浏览器与使用记录","Browser and usage records") }}</h3>
          <p>{{ text("必要 Cookie 用于识别会话。高校定向邀请以受邀邮箱验证码确认身份，普通邀请使用浏览器绑定。服务器处理网络地址与请求信息以保障安全。关注、收藏按邀请保存条目标识。选择开启统计后，管理员可按登记身份查看访问板块、打开的文章标题与可见时长。拒绝统计不影响试用。","Required cookies protect sessions. Institutional invitations use an emailed code, and regular invitations use browser binding. Network and request information supports security. Follows and bookmarks store item identifiers by invitation. Optional analytics let administrators see your sections, opened titles and visible time by name. Declining analytics does not affect access.") }}</p>
          <h3>{{ text("处理地点与保存期限","Location and retention") }}</h3>
          <p>{{ text("试用服务部署在中国香港的阿里云服务器。上述信息通过 HTTPS 传输至香港，由项目组在该服务器处理，用于试用管理、个性化和安全保障。不同意该处理可使用公开预览。个人行为明细保留 90 天，登记及个人空间记录在到期或撤销后满 90 天的清理周期删除，浏览器 Cookie 最长保存一年。","The project team processes this information on Alibaba Cloud servers in Hong Kong, China. Data travels there over HTTPS for trial administration, personalization and security. Use the public preview if you decline. Activity is kept for 90 days. Registration and library records are purged on the cleanup cycle 90 days after expiry or revocation. Cookies last at most one year.") }}</p>
          <h3>{{ text("你的权利","Your choices") }}</h3>
          <p>{{ text("可通过下方邮箱申请查阅、复制、更正、删除、撤回同意、停止统计或注销试用。核验身份后项目组将处理申请。撤回必要信息的处理同意后将无法继续使用受邀服务。","Use the contacts below to request access, a copy, correction, deletion, withdrawal of consent, stopping analytics or account closure. The team will verify your identity. Withdrawing necessary processing ends invited access.") }}</p>
        </div>
        <p v-else>{{ text("欢迎高校和政府机构联系项目组，申请延长试用、定制区域信源或预约专场演示。点击下方联系方式即可复制。","Universities and public agencies can request extended access, regional coverage or a dedicated demo. Tap a contact detail to copy it.") }}</p>
        <dl><div v-for="person in contacts" :key="person.value">
          <dt>{{ person.label === '微信' ? text("微信","WeChat") : person.label }}</dt>
          <dd><button type="button" @click="copy(person.value)" :aria-label="text('复制 ','Copy ') + person.value">{{ person.value }}
            <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3v12h2"/></svg>
          </button></dd>
        </div></dl>
        <p class="feedback" role="status">{{ feedback }}</p>
      </article>
    </dialog>
  </div>
</template>

<style src="./guest.css" scoped></style>
