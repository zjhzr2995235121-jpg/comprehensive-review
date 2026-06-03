<template>
  <button
    v-show="!nlQueryPanelOpen"
    type="button"
    class="nl-fab"
    title="自然语言查库"
    @click="openNlQueryPanel"
  >
    <span class="nl-fab-icon">问</span>
    <span class="nl-fab-label">查库</span>
  </button>

  <div
    v-show="nlQueryPanelOpen"
    ref="panelRef"
    class="nl-panel"
    :style="{ left: `${pos.x}px`, top: `${pos.y}px` }"
  >
    <div class="nl-panel-header" @mousedown="onDragStart">
      <span class="nl-panel-title">自然语言查库</span>
      <div class="nl-panel-actions" @mousedown.stop>
        <el-button link size="small" :disabled="loading" @click="resetAll">清空</el-button>
        <el-button link size="small" @click="collapsed = !collapsed">
          {{ collapsed ? "展开" : "收起" }}
        </el-button>
        <el-button link size="small" @click="closeNlQueryPanel">关闭</el-button>
      </div>
    </div>

    <div v-show="!collapsed" class="nl-panel-body">
      <el-input
        v-model="question"
        type="textarea"
        :rows="2"
        maxlength="4000"
        placeholder="用中文描述要查询或统计的内容"
        resize="none"
        @keydown.enter.ctrl.prevent="runQuery"
      />

      <div class="nl-toolbar">
        <el-button type="primary" size="small" :loading="loading" :disabled="!question.trim()" @click="runQuery">
          查询
        </el-button>
      </div>

      <div class="nl-result-area">
        <div v-if="loading" class="nl-placeholder">正在查询并生成回答…</div>

        <div v-else-if="displayAnswer" class="nl-answer">
          {{ displayAnswer }}
        </div>

        <div v-else class="nl-placeholder">输入问题后点击查询，回答将显示在这里</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import axios from "axios";
import { ElMessage } from "element-plus";
import { adminNlQuery } from "../api/score";
import {
  closeNlQueryPanel,
  nlQueryPanelOpen,
  openNlQueryPanel,
} from "../composables/nlQueryPanel";

const panelRef = ref<HTMLElement | null>(null);
const pos = ref({ x: 0, y: 72 });
const collapsed = ref(false);

const question = ref("");
const loading = ref(false);
const displayAnswer = ref<string | null>(null);

let dragActive = false;
let dragStartX = 0;
let dragStartY = 0;
let dragOriginX = 0;
let dragOriginY = 0;

function clampPosition() {
  const el = panelRef.value;
  if (!el) return;
  const w = el.offsetWidth;
  const h = el.offsetHeight;
  const maxX = Math.max(8, window.innerWidth - w - 8);
  const maxY = Math.max(8, window.innerHeight - h - 8);
  pos.value.x = Math.min(Math.max(8, pos.value.x), maxX);
  pos.value.y = Math.min(Math.max(8, pos.value.y), maxY);
}

function defaultPosition() {
  const w = 440;
  pos.value.x = Math.max(8, window.innerWidth - w - 24);
  pos.value.y = 72;
  clampPosition();
}

function onDragStart(e: MouseEvent) {
  if (e.button !== 0) return;
  dragActive = true;
  dragStartX = e.clientX;
  dragStartY = e.clientY;
  dragOriginX = pos.value.x;
  dragOriginY = pos.value.y;
  document.body.style.userSelect = "none";
  document.addEventListener("mousemove", onDragMove);
  document.addEventListener("mouseup", onDragEnd);
}

function onDragMove(e: MouseEvent) {
  if (!dragActive) return;
  pos.value.x = dragOriginX + (e.clientX - dragStartX);
  pos.value.y = dragOriginY + (e.clientY - dragStartY);
  clampPosition();
}

function onDragEnd() {
  dragActive = false;
  document.body.style.userSelect = "";
  document.removeEventListener("mousemove", onDragMove);
  document.removeEventListener("mouseup", onDragEnd);
}

function resetAll() {
  question.value = "";
  displayAnswer.value = null;
}

function formatError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join("; ");
    }
    return err.message;
  }
  if (err instanceof Error) return err.message;
  return "请求失败";
}

async function runQuery() {
  const q = question.value.trim();
  if (!q) {
    ElMessage.warning("请输入查询问题");
    return;
  }
  loading.value = true;
  displayAnswer.value = null;
  collapsed.value = false;
  try {
    const data = await adminNlQuery({ question: q, dry_run: false });
    displayAnswer.value = data.answer?.trim() || "未生成回答，请重试。";
  } catch (err) {
    ElMessage.error(formatError(err));
  } finally {
    loading.value = false;
  }
}

function onResize() {
  if (nlQueryPanelOpen.value) clampPosition();
}

onMounted(() => {
  defaultPosition();
  window.addEventListener("resize", onResize);
});

onBeforeUnmount(() => {
  onDragEnd();
  window.removeEventListener("resize", onResize);
});
</script>

<style scoped>
.nl-fab {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 4000;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  border: none;
  border-radius: 24px;
  background: linear-gradient(135deg, #409eff, #337ecc);
  color: #fff;
  font-size: 14px;
  cursor: pointer;
  box-shadow: 0 4px 14px rgba(64, 158, 255, 0.45);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.nl-fab:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 18px rgba(64, 158, 255, 0.55);
}
.nl-fab-icon {
  width: 22px;
  height: 22px;
  line-height: 22px;
  text-align: center;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.25);
  font-weight: 700;
}

.nl-panel {
  position: fixed;
  z-index: 3999;
  width: min(480px, calc(100vw - 16px));
  max-height: min(85vh, 560px);
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.18);
  overflow: hidden;
}

.nl-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px;
  background: linear-gradient(90deg, #409eff, #53a8ff);
  color: #fff;
  cursor: move;
  user-select: none;
  flex-shrink: 0;
}
.nl-panel-title {
  font-weight: 600;
  font-size: 14px;
}
.nl-panel-actions :deep(.el-button.is-link) {
  color: #fff;
}
.nl-panel-actions :deep(.el-button.is-link:hover) {
  color: #ecf5ff;
}

.nl-panel-body {
  padding: 12px;
  overflow-y: auto;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.nl-toolbar {
  margin-top: 8px;
}

.nl-result-area {
  margin-top: 12px;
  flex: 1;
  min-height: 100px;
}

.nl-placeholder {
  font-size: 13px;
  color: #909399;
  text-align: center;
  padding: 24px 8px;
  line-height: 1.5;
}

.nl-answer {
  font-size: 14px;
  line-height: 1.65;
  color: #303133;
  padding: 12px;
  background: #f4f8ff;
  border-radius: 8px;
  border: 1px solid #d9ecff;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
