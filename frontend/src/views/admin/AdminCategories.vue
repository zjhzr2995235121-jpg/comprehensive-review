<template>
  <div class="page">
    <el-page-header content="管理员端 - 加分项体系管理" @back="goBack" />
    <el-space style="margin: 16px 0">
      <el-button type="primary" @click="loadCategories">刷新列表</el-button>
      <span class="hint">共 {{ categories.length }} 个加分/减分项，按四大模块分组</span>
    </el-space>

    <el-table
      :data="categories"
      border
      stripe
      row-key="id"
      :default-sort="{ prop: 'display_order', order: 'ascending' }"
      class="categories-table"
    >
      <el-table-column prop="module_name" label="模块" width="100">
        <template #default="{ row }">
          <el-tag :type="moduleTagType(row.module_name)" size="small">
            {{ row.module_name }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="sub_module_name" label="子模块" width="180" show-overflow-tooltip />
      <el-table-column prop="name" label="加分项名称" min-width="220" show-overflow-tooltip />
      <el-table-column label="等级" width="90">
        <template #default="{ row }">
          <el-tag size="small" effect="plain">{{ levelLabel(row.level) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="分值" width="90">
        <template #default="{ row }">
          <span :class="row.is_deduction ? 'minus-text' : 'plus-text'">
            {{ row.is_deduction ? "-" : "+" }}{{ row.level_score }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="max_score" label="单条上限" width="100" />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.is_deduction" type="danger" size="small">减分</el-tag>
          <el-tag v-else type="success" size="small">加分</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" show-overflow-tooltip />
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="openEditDialog(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 编辑弹窗 -->
    <el-dialog v-model="dialogVisible" title="编辑加分项" width="540px">
      <el-form label-width="100px">
        <el-form-item label="模块">
          <el-tag>{{ editForm.module_name }}</el-tag>
        </el-form-item>
        <el-form-item label="子模块">
          <span>{{ editForm.sub_module_name || "—" }}</span>
        </el-form-item>
        <el-form-item label="加分项名称">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="等级">
          <el-tag>{{ levelLabel(editForm.level) }}</el-tag>
        </el-form-item>
        <el-form-item label="该等级分值">
          <el-input-number v-model="editForm.level_score" :min="0" :step="0.5" />
        </el-form-item>
        <el-form-item label="单条上限">
          <el-input-number v-model="editForm.max_score" :min="0.5" :step="0.5" />
        </el-form-item>
        <el-form-item label="是否减分">
          <el-switch v-model="editForm.is_deduction" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { getAdminCategories, updateCategory } from "../../api/score";

const router = useRouter();
const categories = ref<any[]>([]);
const dialogVisible = ref(false);
const saving = ref(false);
const editForm = reactive({
  id: 0,
  module_name: "",
  sub_module_name: "",
  name: "",
  level: "none",
  level_score: 0,
  max_score: 0,
  is_deduction: false,
  description: "",
});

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

function goBack() {
  router.push("/admin/review");
}

async function loadCategories() {
  categories.value = await getAdminCategories();
}

function openEditDialog(row: any) {
  editForm.id = row.id;
  editForm.module_name = row.module_name;
  editForm.sub_module_name = row.sub_module_name;
  editForm.name = row.name;
  editForm.level = row.level;
  editForm.level_score = row.level_score;
  editForm.max_score = row.max_score;
  editForm.is_deduction = row.is_deduction;
  editForm.description = row.description ?? "";
  dialogVisible.value = true;
}

async function submitEdit() {
  saving.value = true;
  try {
    await updateCategory(editForm.id, {
      name: editForm.name,
      level_score: editForm.level_score,
      max_score: editForm.max_score,
      description: editForm.description,
      is_deduction: editForm.is_deduction,
    });
    ElMessage.success("修改成功");
    dialogVisible.value = false;
    await loadCategories();
  } catch {
    ElMessage.error("修改失败");
  } finally {
    saving.value = false;
  }
}

onMounted(loadCategories);
</script>

<style scoped>
.page {
  padding: 24px;
}
.hint {
  color: #909399;
  font-size: 13px;
}
.plus-text { color: #67c23a; font-weight: 600; }
.minus-text { color: #f56c6c; font-weight: 600; }
.categories-table { font-size: 13px; }
</style>
