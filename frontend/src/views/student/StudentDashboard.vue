<template>
  <div class="page">
    <el-page-header content="学生端 - 综合测评申报" @back="logout" />

    <!-- 综测总分大看板 -->
    <el-card class="block score-card">
      <div class="welcome">
        <span class="hello">欢迎，{{ fullName }}</span>
        <el-select
          v-model="selectedTermId"
          style="width: 200px"
          @change="loadBreakdown"
        >
          <el-option
            v-for="t in terms"
            :key="t.id"
            :label="t.display_name"
            :value="t.id"
          />
        </el-select>
      </div>
      <div class="grand-total">
        <div class="total-label">本学期综合测评得分</div>
        <div class="total-value">{{ breakdown?.weighted_total ?? 0 }}</div>
        <div class="formula">
          公式：思想品德 × 10% + 专业学习 × 70% + 身心素质 × 5% + 能力素质 × 15%
        </div>
      </div>

      <!-- 四模块分项卡片 -->
      <div class="modules">
        <div
          v-for="m in breakdown?.modules ?? []"
          :key="m.module_code"
          class="module-card"
          :class="`mod-${m.module_code}`"
        >
          <div class="mod-name">{{ m.module_name }}</div>
          <div class="mod-score">{{ m.final_score }}</div>
          <div class="mod-info">
            权重 {{ (m.weight * 100).toFixed(0) }}% · 上限 {{ m.max_score }}
          </div>
          <div v-if="m.base_score > 0" class="mod-info">
            基础分 {{ m.base_score }}
          </div>
          <div v-if="m.raw_add > 0" class="mod-info plus">
            + 加分 {{ m.raw_add.toFixed(1) }}
          </div>
          <div v-if="m.raw_minus > 0" class="mod-info minus">
            - 扣分 {{ m.raw_minus.toFixed(1) }}
          </div>
        </div>
      </div>
    </el-card>

    <!-- 提交加分项表单（三级联动 + 等级 + 减分项标记） -->
    <el-card class="block">
      <h3>提交加分项申报</h3>
      <el-form label-width="100px" :model="form">
        <el-form-item label="学期">
          <el-select v-model="form.term_id" style="width: 280px" placeholder="请选择学期">
            <el-option
              v-for="t in terms"
              :key="t.id"
              :label="t.display_name"
              :value="t.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="测评模块">
          <el-select
            v-model="selectedModuleId"
            style="width: 280px"
            placeholder="请选择一级模块"
            @change="onModuleChange"
          >
            <el-option
              v-for="m in modules"
              :key="m.id"
              :label="`${m.name}（权重 ${(m.weight * 100).toFixed(0)}%）`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="子模块" v-if="filteredSubModules.length > 0">
          <el-select
            v-model="selectedSubModuleId"
            style="width: 280px"
            placeholder="请选择子模块"
            @change="onSubModuleChange"
          >
            <el-option
              v-for="sm in filteredSubModules"
              :key="sm.id"
              :label="sm.name"
              :value="sm.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="加分项">
          <el-select
            v-model="form.category_id"
            style="width: 380px"
            placeholder="请选择具体加分项"
            @change="onCategoryChange"
          >
            <el-option
              v-for="c in filteredCategories"
              :key="c.id"
              :label="`${c.name}${c.is_deduction ? '【减分】' : ''}（${levelLabel(c.level)} +${c.level_score}）`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="申请分值">
          <el-input-number
            v-model="form.requested_score"
            :min="0"
            :max="currentMaxScore"
            :step="0.5"
          />
          <span class="hint" v-if="currentCategory">
            上限：{{ currentMaxScore }} 分
            <el-tag v-if="currentCategory.is_deduction" type="danger" size="small" style="margin-left: 8px">
              减分项
            </el-tag>
          </span>
        </el-form-item>

        <el-form-item label="标题">
          <el-input
            v-model="form.title"
            placeholder="如：获得 2026 全国大学生数学建模竞赛省级一等奖"
            maxlength="200"
            minlength="2"
            show-word-limit
          />
          <span class="hint">至少 2 个字符，最多 200 个字符</span>
        </el-form-item>

        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>

        <el-form-item label="证明材料">
          <div class="proof-upload">
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              @change="onPickProofFile"
            />
            <el-button :loading="uploadingProof" @click="uploadProof" type="primary" plain>
              上传图片
            </el-button>
            <el-link v-if="form.proof_url" :href="form.proof_url" target="_blank" type="success">
              已上传，点击预览
            </el-link>
          </div>
        </el-form-item>

        <el-button type="primary" @click="submit" :loading="submitting">
          提交申报
        </el-button>
      </el-form>
    </el-card>

    <!-- 我的申报历史 -->
    <el-card class="block">
      <h3>我的申报历史</h3>
      <el-table :data="submissions" border stripe>
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="module_name" label="模块" width="100" />
        <el-table-column prop="sub_module_name" label="子模块" width="150" />
        <el-table-column prop="category_name" label="加分项" min-width="180" show-overflow-tooltip />
        <el-table-column label="等级" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ levelLabel(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="分值" width="80">
          <template #default="{ row }">
            <span :class="row.is_deduction ? 'minus-text' : 'plus-text'">
              {{ row.is_deduction ? '-' : '+' }}{{ row.requested_score }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'approved' ? 'success' : row.status === 'rejected' ? 'danger' : 'warning'"
              size="small"
            >
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  createSubmission,
  getCategoryTree,
  getMyBreakdown,
  getMySubmissions,
  getTerms,
  uploadProofFile,
} from "../../api/score";

interface Category {
  id: number;
  module_id: number;
  sub_module_id: number | null;
  name: string;
  level: string;
  level_score: number;
  max_score: number;
  is_deduction: boolean;
}

interface SubModule {
  id: number;
  module_id: number;
  code: string;
  name: string;
  categories: Category[];
}

interface Module {
  id: number;
  code: string;
  name: string;
  weight: number;
  base_score: number;
  max_score: number;
  sub_modules: SubModule[];
}

const router = useRouter();
const fullName = localStorage.getItem("fullName") ?? "同学";

const terms = ref<any[]>([]);
const modules = ref<Module[]>([]);
const submissions = ref<any[]>([]);
const breakdown = ref<any>(null);

const selectedTermId = ref<number>();
const selectedModuleId = ref<number>();
const selectedSubModuleId = ref<number | null>(null);
const submitting = ref(false);
const uploadingProof = ref(false);
const selectedProofFile = ref<File | null>(null);

const form = reactive({
  term_id: undefined as number | undefined,
  category_id: undefined as number | undefined,
  level: "none",
  title: "",
  description: "",
  requested_score: 0,
  proof_url: "",
  is_deduction: false,
});

// 联动逻辑
const filteredSubModules = computed<SubModule[]>(() => {
  if (!selectedModuleId.value) return [];
  const m = modules.value.find(x => x.id === selectedModuleId.value);
  return m?.sub_modules ?? [];
});

const filteredCategories = computed<Category[]>(() => {
  if (selectedSubModuleId.value) {
    const sm = filteredSubModules.value.find(x => x.id === selectedSubModuleId.value);
    return sm?.categories ?? [];
  }
  if (selectedModuleId.value) {
    const all: Category[] = [];
    for (const sm of filteredSubModules.value) {
      all.push(...sm.categories);
    }
    return all;
  }
  return [];
});

const currentCategory = computed<Category | null>(() => {
  if (!form.category_id) return null;
  for (const m of modules.value) {
    for (const sm of m.sub_modules) {
      const c = sm.categories.find(x => x.id === form.category_id);
      if (c) return c;
    }
  }
  return null;
});

const currentMaxScore = computed(() => currentCategory.value?.max_score ?? 100);

function levelLabel(level: string) {
  const map: Record<string, string> = {
    national: "国家级",
    provincial: "省级",
    school: "校级",
    department: "院级",
    none: "无等级",
  };
  return map[level] ?? level;
}

function statusLabel(s: string) {
  return { pending: "待审核", approved: "已通过", rejected: "已驳回" }[s] ?? s;
}

function logout() {
  localStorage.clear();
  router.push("/login");
}

function onModuleChange() {
  selectedSubModuleId.value = null;
  form.category_id = undefined;
}

function onSubModuleChange() {
  form.category_id = undefined;
}

function onCategoryChange() {
  if (currentCategory.value) {
    form.level = currentCategory.value.level;
    form.requested_score = currentCategory.value.level_score;
    form.is_deduction = currentCategory.value.is_deduction;
  }
}

function onPickProofFile(event: Event) {
  const target = event.target as HTMLInputElement;
  selectedProofFile.value = target.files?.[0] ?? null;
}

async function uploadProof() {
  if (!selectedProofFile.value) {
    ElMessage.warning("请先选择图片文件");
    return;
  }
  uploadingProof.value = true;
  try {
    const res = await uploadProofFile(selectedProofFile.value);
    form.proof_url = res.url;
    ElMessage.success("图片上传成功");
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? "上传失败");
  } finally {
    uploadingProof.value = false;
  }
}

async function loadBreakdown() {
  if (!selectedTermId.value) return;
  breakdown.value = await getMyBreakdown(selectedTermId.value);
  form.term_id = selectedTermId.value;
}

async function loadData() {
  terms.value = await getTerms();
  modules.value = await getCategoryTree();
  submissions.value = await getMySubmissions();
  if (terms.value.length > 0) {
    selectedTermId.value = terms.value[0].id;
    form.term_id = terms.value[0].id;
    await loadBreakdown();
  }
}

function extractApiError(e: any, fallback = "提交失败"): string {
  const detail = e?.response?.data?.detail;
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI 422 错误：detail 是 [{loc, msg, type}, ...]
    const fieldName: Record<string, string> = {
      title: "标题",
      term_id: "学期",
      category_id: "加分项",
      requested_score: "申请分值",
      level: "等级",
      proof_url: "证明材料",
      description: "说明",
    };
    return detail
      .map((item: any) => {
        const loc = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
        const label = fieldName[loc] ?? loc ?? "字段";
        return `${label}：${item.msg ?? "无效"}`;
      })
      .join("；");
  }
  return fallback;
}

async function submit() {
  if (!form.term_id || !form.category_id) {
    ElMessage.warning("请选择学期与加分项");
    return;
  }
  if (!form.title || form.title.trim().length < 2) {
    ElMessage.warning("标题至少 2 个字符");
    return;
  }
  if (form.title.length > 200) {
    ElMessage.warning("标题不能超过 200 个字符");
    return;
  }
  if (!form.proof_url) {
    ElMessage.warning("请先上传证明材料图片");
    return;
  }
  if (form.requested_score <= 0) {
    ElMessage.warning("申请分值必须大于 0");
    return;
  }
  submitting.value = true;
  try {
    await createSubmission({
      term_id: form.term_id,
      category_id: form.category_id,
      level: form.level,
      title: form.title.trim(),
      description: form.description,
      requested_score: form.requested_score,
      proof_url: form.proof_url,
      is_deduction: form.is_deduction,
    });
    ElMessage.success("提交成功，等待管理员审核");
    form.title = "";
    form.description = "";
    form.proof_url = "";
    submissions.value = await getMySubmissions();
    await loadBreakdown();
  } catch (e: any) {
    ElMessage.error(extractApiError(e));
  } finally {
    submitting.value = false;
  }
}

watch(selectedTermId, (v) => {
  if (v) form.term_id = v;
});

onMounted(loadData);
</script>

<style scoped>
.page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}
.block {
  margin-top: 16px;
}
.score-card {
  background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
  color: white;
}
.score-card :deep(.el-card__body) {
  padding: 24px;
}
.welcome {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.hello {
  font-size: 18px;
  font-weight: 600;
}
.grand-total {
  text-align: center;
  padding: 16px 0;
}
.total-label {
  font-size: 14px;
  opacity: 0.9;
}
.total-value {
  font-size: 56px;
  font-weight: 700;
  line-height: 1;
  margin: 8px 0;
}
.formula {
  font-size: 12px;
  opacity: 0.8;
}
.modules {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-top: 20px;
}
.module-card {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(8px);
  padding: 12px;
  border-radius: 8px;
  text-align: center;
}
.mod-name {
  font-size: 14px;
  opacity: 0.9;
}
.mod-score {
  font-size: 28px;
  font-weight: 700;
  margin: 4px 0;
}
.mod-info {
  font-size: 12px;
  opacity: 0.85;
}
.mod-info.plus { color: #86efac; }
.mod-info.minus { color: #fca5a5; }
.hint {
  margin-left: 12px;
  font-size: 13px;
  color: #909399;
}
.plus-text { color: #67c23a; font-weight: 600; }
.minus-text { color: #f56c6c; font-weight: 600; }
.proof-upload {
  display: flex;
  align-items: center;
  gap: 12px;
}
</style>
