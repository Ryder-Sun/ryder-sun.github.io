<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";

import SignalField from "./SignalField.vue";
import TrialRequest from "./TrialRequest.vue";
import signature from "./academy.svg";

const brand = "/intel-brand/engine.png";
const brandMissing = ref(false);
const request = ref(false);
const paused = ref(false);
const focused = ref(false);
const caret = ref(0);
const selected = ref(0);
const contactTrigger = ref<HTMLButtonElement>();
const code = ref("");
const legacy = computed(() => code.value.length === 48);
const invitation = ref<{ short: string; proof: string }>();
const proof = computed(() => invitation.value?.short === code.value ? invitation.value.proof : undefined);
const registration = ref(false);
const ended = ref(false);
const screen = computed(() => request.value ? "request" : ended.value ? "expired" : registration.value ? "register" : "enter");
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
const reading = ref(false);
const info = ref<"privacy" | "terms" | "contact">("privacy");
const feedback = ref("");
const contacts = [
  {label: "邹欣", value: "zouxin@bza.edu.cn"},
  {label: "孙铭浩", value: "sunminghao@zgci.ac.cn"},
  {label: "微信", value: "NoneAlieZ"},
];
const validity = computed(() => expires.value
  ? new Intl.DateTimeFormat("zh-CN", {timeZone: "Asia/Shanghai", dateStyle: "medium", timeStyle: "short"}).format(expires.value * 1000)
  : "");
const accessPath = location.hostname === "intel.ryder-sun-ai.com" ? "/" : "/intel/";
let destination = "";
let sequence = 0;
const notice = "trial-20261219-v1";


function readLink() {
  const part = location.hash.slice(1);
  if (!part) return;
  history.replaceState(null, "", location.pathname);
  const token = /^([2-9A-HJ-NP-Z]{2}-[2-9A-HJ-NP-Z]{2})\.([a-f0-9]{48})$/i.exec(part);
  if (token || /^[a-f0-9]{48}$/i.test(part)) {
    sequence++;
    busy.value = false;
    code.value = token?.[1]?.replace("-", "").toUpperCase() || part;
    invitation.value = token ? { short: code.value, proof: token[2]!.toLowerCase() } : undefined;
    error.value = "";
    request.value = organization.value = false;
    ended.value = registration.value = terms.value = hk.value = analytics.value = false;
    fullName.value = contact.value = employer.value = "";
    destination = "";
  } else if (/^(?:home|ai-dynamics|industry|policy-intel|papers|tech-frontier|university-eco|following|favorites)(?:[/?][a-z0-9_?%&=./-]{1,280})?$/i.test(part)) {
    destination = "#" + part;
  }
}

function selection() {
  caret.value = entry.value?.selectionStart ?? 0;
  selected.value = entry.value?.selectionEnd ?? caret.value;
}
function changeCode(event: Event) {
  const input = event.target as HTMLInputElement;
  const plain = (raw: string) => raw.normalize("NFKC").toUpperCase().replace(/[\s-]/g, "");
  const next = plain(input.value);
  const position = plain(input.value.slice(0, input.selectionStart ?? input.value.length)).length;
  if (next.length > 4 && !/^[A-F0-9]{48}$/.test(next)) {
    input.value = code.value;
    error.value = "请填写四位邀请码。首次访问请直接打开专属链接。";
  } else {
    error.value = "";
    input.value = code.value = next;
    input.setSelectionRange(position, position);
  }
  selection();
}
function selectSlot(event: MouseEvent) {
  if (!entry.value || !event.detail) return;
  if (legacy.value) return entry.value.select();
  const bounds = entry.value.getBoundingClientRect();
  const slot = Math.min(3, Math.max(0, Math.floor((event.clientX - bounds.left) / bounds.width * 4)));
  entry.value.setSelectionRange(slot, slot + 1);
  selection();
}
async function toggleRequest(show: boolean) {
  request.value = show;
  focused.value = false;
  await nextTick();
  if (show) window.scrollTo({top: 0, behavior: "instant"});
  else contactTrigger.value?.focus();
}

async function signIn() {
  if (busy.value) return;
  if (!legacy.value && !/^[2-9A-HJ-NP-Z]{4}$/.test(code.value)) {
    error.value = "请输入四位邀请码，核对字母和数字后重试。";
    entry.value?.focus();
    return;
  }
  const token = ++sequence;
  error.value = "";
  busy.value = true;
  try {
    const credential = legacy.value ? code.value.toLowerCase() : code.value.slice(0, 2) + "-" + code.value.slice(2);
    const payload = {code: credential, proof: proof.value,
      ...(registration.value ? {name: fullName.value, contact: contact.value, affiliation: organization.value ? "company" : "personal",
        company: organization.value ? employer.value : "", consent: terms.value, hkProcessing: hk.value, notice, analytics: analytics.value && !blocked} : {})};
    const response = await fetch("/api/intel/redeem", {
      method: "POST", credentials: "same-origin", cache: "no-store", redirect: "error", signal: AbortSignal.timeout(12000),
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
    });
    if (token !== sequence) return;
    if (response.status === 200 && response.headers.get("Content-Type")?.includes("application/json")) {
      invitation.value = undefined;
      code.value = "";
      location.replace(accessPath + destination);
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (token !== sequence) return;
    if (response.status === 410) {
      ended.value = true;
      registration.value = false;
      invitation.value = undefined;
      code.value = "";
    } else if (response.status === 409 && data.error === "registration_required") {
      if (data.notice !== notice) {
        error.value = "试用条款已更新，请重新打开专属邀请链接。";
        return;
      }
      expires.value = data.expires;
      registration.value = true;
      ended.value = false;
      busy.value = false;
      await nextTick();
      firstName.value?.focus({ preventScroll: true });
    } else {
      error.value = response.status === 429 ? "尝试次数较多，请稍后再试。"
        : data.error === "invite_link_required" ? "新设备请打开完整邀请链接，已登记的浏览器可用短码回访。"
        : data.error === "device_limit" ? "此邀请已登记三个浏览器。请使用已登记的浏览器，或联系项目组。"
        : data.error === "device_mismatch" ? "邀请已绑定其他浏览器。请使用原浏览器或联系项目组。"
        : response.status === 422 ? "请检查姓名、联系方式和单位名称。"
        : response.status === 401 ? "邀请码无效，请检查并重新输入。"
        : "暂时无法验证，请稍后重试。";
    }
  } catch { if (token === sequence) error.value = "暂时无法连接，请稍后重试。"; }
  finally { if (token === sequence) busy.value = false; }
}

function openInfo(topic: typeof info.value) {
  info.value = topic;
  feedback.value = "";
  reading.value = true;
  panel.value?.showModal();
  if (panel.value) panel.value.scrollTop = 0;
}
async function copy(value: string) {
  try {
    await navigator.clipboard.writeText(value);
    feedback.value = "已复制 " + value;
  } catch {
    feedback.value = "请长按或选择联系方式后复制。";
  }
}
async function back() {
  registration.value = ended.value = organization.value = false;
  invitation.value = undefined;
  code.value = fullName.value = contact.value = employer.value = "";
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
onUnmounted(() => window.removeEventListener("hashchange", readLink));
</script>

<template>
  <div class="trial" :class="{ expanded: registration || request }" lang="zh-CN">
    <div class="scene" aria-hidden="true">
      <SignalField :progress="Math.min(1, code.length / 4)" :active="focused" :expanded="request || registration"
        :verifying="busy" :paused="paused || reading"/>
    </div>
    <header class="masthead">
      <div class="signature">
        <img :src="signature" alt="北京中关村学院与中关村人工智能研究院" width="786" height="156" />
      </div>
    </header>

    <main class="stage">
      <div class="step" :key="screen">
        <TrialRequest v-if="request" @back="toggleRequest(false)" @privacy="openInfo('privacy')" @contacts="openInfo('contact')" />
        <section v-else aria-labelledby="guest-title">
          <template v-if="ended">
            <h1 id="guest-title">试用期已结束</h1>
            <p class="description" role="status">如需继续试用或体验完整服务，请联系项目组的邹欣或孙铭浩。</p>
            <button ref="contactTrigger" type="button" class="primary" @click="toggleRequest(true)">联系项目组
              <svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>
            </button>
            <p class="help"><button type="button" class="link" @click="back">使用新的邀请</button></p>
          </template>
          <form v-else @submit.prevent="signIn" :aria-busy="busy">
            <template v-if="!registration">
              <h1 id="guest-title" class="engine">
                <span v-if="brandMissing">情报引擎</span>
                <img v-else :src="brand" alt="情报引擎" width="894" height="279" @error="brandMissing = true"/>
              </h1>
              <p class="description" id="invitation-hint">{{ proof || legacy ? "专属链接已识别，验证后即可继续。" : "首次请打开邀请链接，回访时输入邀请码。" }}</p>
              <label class="invite">
                <span class="visually-hidden">邀请码</span>
                <input class="code" ref="entry" :value="code" @input="changeCode" :type="legacy ? 'password' : 'text'"
                  :disabled="busy" autocapitalize="characters" autocomplete="off" autocorrect="off" spellcheck="false"
                  maxlength="64" :aria-invalid="!!error" :aria-describedby="error ? 'trial-error' : 'invitation-hint'"
                  @focus="focused = true; selection()" @blur="focused = false" @keyup="selection" @select="selection" @click="selectSlot"/>
                <template v-for="n in 4" :key="n">
                  <i v-if="n === 3" class="dash" aria-hidden="true"></i>
                  <span class="cell" aria-hidden="true" :class="{
                    filled: code[n - 1],
                    current: focused && (caret === selected ? Math.min(3, caret) === n - 1 : caret < n && selected >= n),
                  }">
                    <b v-if="code[n-1]" :key="code[n-1]">{{ legacy ? '•' : code[n-1] }}</b>
                    <i v-else></i>
                  </span>
                </template>
              </label>
            </template>
            <template v-else>
              <button type="button" class="back" @click="back" :disabled="busy">
                <svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7"/></svg>
                更换邀请码
              </button>
              <h1 id="guest-title">完善试用信息</h1>
              <p class="description">{{ validity ? "试用期至 " + validity + "（北京时间）" : "邀请码已验证，登记后可在当前浏览器回访。" }}</p>
              <fieldset :disabled="busy" class="inputs">
                <legend class="visually-hidden">试用登记</legend>
                <div class="fields">
                  <label>姓名<input id="invite-name" ref="firstName" v-model.trim="fullName" autocomplete="name" placeholder="你的姓名" required maxlength="80" /></label>
                  <label>联系方式<input v-model.trim="contact" placeholder="邮箱、手机或微信号" minlength="3" required maxlength="160" /></label>
                </div>
                <fieldset class="choices">
                  <legend>访问身份</legend>
                  <div class="segments">
                    <label v-for="org in [false, true]" :key="String(org)" :class="{chosen: organization === org}">
                      <input type="radio" name="affiliation" v-model="organization" :value="org" />
                      {{ org ? "单位或机构" : "个人" }}
                    </label>
                  </div>
                </fieldset>
                <div v-if="organization" class="fields employer"><label>单位全称<input v-model.trim="employer" autocomplete="organization" required maxlength="120" /></label></div>
                <div class="consents">
                  <label><input type="checkbox" v-model="terms" required /><span>我已阅读并同意<button type="button" class="link" @click.prevent="openInfo('terms')">《试用与知识产权条款》</button>和<button type="button" class="link" @click.prevent="openInfo('privacy')">《隐私说明》</button></span></label>
                  <label><input type="checkbox" v-model="hk" required /><span>我单独同意由项目组在中国香港服务器处理登记信息、浏览器标识和使用记录，范围见隐私说明。</span></label>
                  <label v-if="!blocked"><input type="checkbox" v-model="analytics" /><span>允许记录访问板块、停留时长和打开的文章标题以改进服务（可选）。</span></label>
                </div>
              </fieldset>
            </template>
            <p v-if="error" id="trial-error" role="alert" class="error">{{ error }}</p>
            <button type="submit" class="primary" :disabled="busy">
              {{ busy ? "正在验证…" : registration ? "进入情报引擎" : "验证邀请码" }}
              <svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>
            </button>
            <p v-if="!registration" class="help">还没有邀请码？<button ref="contactTrigger" type="button" class="link" :disabled="busy" @click="toggleRequest(true)">联系项目组
              <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M6 5h13v13"/></svg>
            </button></p>
            <p v-else class="returning">邀请仅限本人使用，最多登记三个浏览器。换设备请打开原邀请链接，清除网站数据会占用新名额。<button ref="contactTrigger" type="button" class="link" :disabled="busy" @click="toggleRequest(true)">联系项目组</button></p>
          </form>
        </section>
      </div>
    </main>

    <footer class="bottom">
      <nav aria-label="访问说明">
        <button type="button" @click="openInfo('privacy')">隐私说明</button>
        <button type="button" @click="openInfo('terms')">试用与知识产权条款</button>
      </nav>
      <button type="button" class="movement" @click="paused = !paused" :aria-label="paused ? '播放背景动画' : '暂停背景动画'"
        :title="paused ? '播放背景动画' : '暂停背景动画'">
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path :d="paused ? 'M7 4v16l12-8z' : 'M8 5v14m8-14v14'"/></svg>
      </button>
    </footer>
    <dialog ref="panel" aria-labelledby="info-title" @click.self="panel?.close()" @close="reading = false">
      <article>
        <header><h2 id="info-title">{{ info === 'contact' ? "项目组联系方式" : info === 'terms' ? "试用与知识产权条款" : "隐私说明" }}</h2>
          <button class="close" type="button" aria-label="关闭" @click="panel?.close()">×</button>
        </header>
        <div v-if="info === 'terms'" class="copy">
          <h3>试用范围</h3>
          <p>本产品归属中关村两院。邀请在授权期限内仅供受邀人试用评估。请勿转让链接、邀请码或会话，勿批量采集、绕过访问限制、转售或对外分发资料。发生滥用时，项目组可暂停或撤销访问。</p>
          <h3>内容权利与使用</h3>
          <p>第三方文章、论文、商标和图像的权利归各自权利人。试用不授予复制传播或商业使用许可。引用请核对原文、注明来源，依法取得必要授权。</p>
          <h3>核验与反馈</h3>
          <p>摘要、翻译、关联和趋势可能由 AI 辅助生成，存在遗漏、误差或滞后。政策和法律事项以正式文件为准。请对重要决策独立核验。如有侵权、撤稿或纠错请求，请提供来源链接并联系项目组。</p>
        </div>
        <div v-else-if="info === 'privacy'" class="copy">
          <h3>谁处理哪些信息</h3>
          <p>中关村两院情报引擎项目组通过本试用站收集姓名、联系方式、访问身份及单位名称（选择单位时），用于核验邀请、提供访问及处理服务请求。仅填写工作联络所必需的信息，请勿提交敏感、涉密信息或第三方资料。</p>
          <h3>试用申请</h3>
          <p>联系项目组时，你填写的姓名、机构、院系或部门、身份与联系方式仅用于试用沟通。申请由项目组在中国香港处理，在满 180 天后的清理周期删除。提交申请不会自动开通访问权限。</p>
          <h3>浏览器与使用记录</h3>
          <p>必要 Cookie 用于识别会话并记录已登记的浏览器。服务器处理网络地址与请求信息以保障安全。关注、收藏按邀请保存条目标识。选择开启统计后，管理员可按登记身份查看访问板块、打开的文章标题与可见时长。拒绝统计不影响试用。</p>
          <h3>处理地点与保存期限</h3>
          <p>试用服务部署在中国香港的阿里云服务器。上述信息通过 HTTPS 传输至香港，由项目组在该服务器处理，用于试用管理、个性化和安全保障。个人行为明细保留 90 天，登记及个人空间记录在到期或撤销后满 90 天的清理周期删除，浏览器 Cookie 最长保存一年。</p>
          <h3>你的权利</h3>
          <p>可通过下方邮箱申请查阅、复制、更正、删除、撤回同意、停止统计或注销试用。核验身份后项目组将处理申请。撤回必要信息的处理同意后将无法继续使用受邀服务。</p>
        </div>
        <p v-else>如需延长试用、更换设备或预约演示，请联系项目组。点击邮箱或微信号即可复制。</p>
        <dl><div v-for="person in contacts" :key="person.value">
          <dt>{{ person.label }}</dt>
          <dd><button type="button" @click="copy(person.value)" :aria-label="'复制 ' + person.value">{{ person.value }}
            <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3v12h2"/></svg>
          </button></dd>
        </div></dl>
        <p class="feedback" role="status">{{ feedback }}</p>
      </article>
    </dialog>
  </div>
</template>

<style src="./guest.css"></style>
