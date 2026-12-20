<script setup lang="ts">
import { nextTick, onMounted, ref } from "vue";

const emit = defineEmits<{ back: []; privacy: []; contacts: [] }>();
const roles = [
  { value: "student", label: "学生", path: "M2 9l10-5 10 5-10 5L2 9Zm4 2v5c3 3 9 3 12 0v-5m4-2v7" },
  { value: "teacher", label: "老师", path: "M3 4h18v12H3zM12 16v5m-4 0h8M7 12l4-4 3 3 3-3" },
  { value: "other", label: "其他", path: "M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21a8 7 0 0 1 16 0" },
];
const form = ref({ name: "", organization: "", department: "", role: "", contact: "", consent: false });
const busy = ref(false);
const sent = ref(false);
const error = ref("");
const title = ref<HTMLHeadingElement>();
let lastBody = "";
let requestId = "";

onMounted(() => title.value?.focus({ preventScroll: true }));

async function submit() {
  if (busy.value || sent.value) return;
  const { name, organization, department, contact } = form.value;
  if (!name || !organization || !department || contact.length < 3) {
    error.value = "请补全姓名、机构、院系或部门和联系方式。";
    return;
  }
  if (contact.includes("@") && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(contact)) {
    error.value = "请检查邮箱地址，例如 name@example.com。";
    return;
  }
  error.value = "";
  busy.value = true;
  try {
    // Retries of the same request use the same ID, even after a timeout.
    const body = JSON.stringify(form.value);
    if (lastBody !== body) requestId = crypto.randomUUID();
    lastBody = body;
    const response = await fetch("/api/intel/request-access", {
      method: "POST", credentials: "omit", cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json" }, signal: AbortSignal.timeout(12000),
      body: JSON.stringify({ id: requestId, ...form.value }),
    });
    if (response.status === 202 && (await response.json()).received === true) {
      sent.value = true;
      lastBody = "";
      form.value = { name: "", organization: "", department: "", role: "", contact: "", consent: false };
      await nextTick();
      title.value?.focus();
    } else {
      error.value = response.status === 429 ? "提交次数较多，请稍后再试。"
        : response.status === 422 ? "请检查各项信息，去掉特殊字符后再提交。"
        : "申请暂时无法提交，请稍后重试或直接联系项目组。";
    }
  } catch {
    error.value = "暂时无法确认提交结果，请重试或直接联系项目组。";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <section class="request-step" aria-labelledby="request-title">
    <template v-if="sent">
      <svg class="success-mark" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <circle cx="24" cy="24" r="20"/><path d="m15 24 6 6 12-13"/>
      </svg>
      <h1 ref="title" tabindex="-1" id="request-title">申请已提交</h1>
      <p class="description" role="status">项目组已收到你的试用申请，将通过你留下的方式与你联系。</p>
      <button class="primary" type="button" @click="emit('back')">返回邀请页</button>
    </template>
    <template v-else>
      <button type="button" class="back" :disabled="busy" @click="emit('back')">
        <svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7"/></svg>
        返回邀请页
      </button>
      <h1 ref="title" tabindex="-1" id="request-title">联系项目组</h1>
      <p class="description">填写使用者信息，申请试用情报引擎。</p>
      <form @submit.prevent="submit" @input="error = ''" :aria-busy="busy">
        <fieldset class="inputs" :disabled="busy">
          <legend class="visually-hidden">试用申请</legend>
          <div class="fields">
            <label>姓名<input v-model.trim="form.name" name="name" autocomplete="name" required maxlength="80" placeholder="你的姓名"/></label>
            <label>联系方式<input v-model.trim="form.contact" name="contact" autocomplete="off" required minlength="3" maxlength="160" placeholder="邮箱、手机或微信号"/></label>
            <label>所在机构<input v-model.trim="form.organization" name="organization" autocomplete="organization" required maxlength="120" placeholder="学校或单位全称"/></label>
            <label>院系或部门<input v-model.trim="form.department" name="department" required maxlength="120" placeholder="所在院系或部门"/></label>
          </div>
          <fieldset class="choices">
            <legend>使用者身份</legend>
            <div class="segments">
              <label v-for="role in roles" :key="role.value" :class="{ chosen: form.role === role.value }">
                <input type="radio" name="role" v-model="form.role" :value="role.value" required/>
                <svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true"><path :d="role.path"/></svg>
                {{ role.label }}
              </label>
            </div>
          </fieldset>
          <div class="consents">
            <label><input type="checkbox" v-model="form.consent" required/>
              <span>我同意项目组在中国香港处理上述信息，用于联系我安排试用。<button type="button" class="link" @click.prevent="emit('privacy')">隐私说明</button></span>
            </label>
          </div>
        </fieldset>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <button class="primary" :disabled="busy" type="submit">
          {{ busy ? "正在提交…" : "提交试用申请" }}
          <svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>
        </button>
        <p class="help"><button type="button" class="link" @click="emit('contacts')">查看项目组联系方式</button></p>
      </form>
    </template>
  </section>
</template>
