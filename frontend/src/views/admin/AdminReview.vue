<template>
  <div class="page">
    <el-page-header content="管理员端 - 综测审核中心" @back="logout" />
    <el-space style="margin: 16px 0">
      <el-button type="primary" @click="loadPending">刷新待审</el-button>
      <el-button @click="goStats">综测排行榜</el-button>
      <el-button type="warning" @click="goCategories">加分项体系管理</el-button>
      <el-button type="info" @click="goGpa">学分绩录入</el-button>
      <span class="hint">共 {{ pendingRows.length }} 条待审核</span>
    </el-space>

    <el-table :data="pendingRows" border stripe>
      <el-table-column prop="student_no" label="学号" width="110" />
      <el-table-column prop="student_name" label="姓名" width="100" />
      <el-table-column prop="title" label="申报标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="module_name" label="模块" width="100">
        <template #default="{ row }">
          <el-tag :type="moduleTagType(row.module_name)" size="small">
            {{ row.module_name }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="category_name" label="加分项" min-width="180" show-overflow-tooltip />
      <el-table-column label="等级" width="80">
        <template #default="{ row }">
          <el-tag size="small">{{ levelLabel(row.level) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="分值" width="90">
        <template #default="{ row }">
          <span :class="row.is_deduction ? 'minus-text' : 'plus-text'">
            {{ row.is_deduction ? '-' : '+' }}{{ row.requested_score }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="凭证" width="80">
        <template #default="{ row }">
          <el-link v-if="row.proof_url" :href="row.proof_url" target="_blank" type="primary">查看</el-link>
          <span v-else class="hint">无</span>
        </template>
      </el-table-column>
      <el-table-column prop="term_name" label="学期" width="120" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="success" @click="review(row.id, 'approved')">通过</el-button>
          <el-button size="small" type="danger" @click="review(row.id, 'rejected')">驳回</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { getPendingSubmissions, reviewSubmission } from "../../api/score";

const router = useRouter();
const pendingRows = ref<any[]>([]);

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

function moduleTagType(name: string) {
  if (name?.includes("思想品德")) return "warning";
  if (name?.includes("专业学习")) return "primary";
  if (name?.includes("身心素质")) return "success";
  if (name?.includes("能力素质")) return "info";
  return "";
}

function logout() {
  localStorage.clear();
  router.push("/login");
}

function goStats() {
  router.push("/admin/stats");
}

function goCategories() {
  router.push("/admin/categories");
}

function goGpa() {
  router.push("/admin/gpa");
}

async function loadPending() {
  pendingRows.value = await getPendingSubmissions();
}

async function review(submissionId: number, action: "approved" | "rejected") {
  try {
    const { value } = await ElMessageBox.prompt("请输入审核意见（可选）", "审核确认", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      inputType: "textarea",
    });
    await reviewSubmission(submissionId, { action, comment: value ?? "" });
    ElMessage.success("审核完成");
    await loadPending();
  } catch {
    // 用户取消
  }
}

onMounted(loadPending);
</script>

<style scoped>
.page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}
.hint {
  color: #909399;
  font-size: 13px;
}
.plus-text { color: #67c23a; font-weight: 600; }
.minus-text { color: #f56c6c; font-weight: 600; }
</style>
