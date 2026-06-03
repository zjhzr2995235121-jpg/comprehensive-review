<template>
  <div class="page">
    <el-page-header content="管理员端 - 学分绩录入（专业学习模块）" @back="goBack" />

    <el-card class="block">
      <el-space>
        <el-select v-model="selectedTermId" placeholder="选择学期" style="width: 220px" @change="loadGpa">
          <el-option
            v-for="t in terms"
            :key="t.id"
            :label="t.display_name"
            :value="t.id"
          />
        </el-select>
        <el-button type="primary" @click="openAddDialog">录入/修改学分绩</el-button>
      </el-space>
      <p class="hint">
        💡 专业学习模块按平均学分绩计算，五级制换算：优 95 / 良 85 / 中 75 / 及格 65 / 不及格 50
      </p>
    </el-card>

    <el-card class="block">
      <h3>学分绩列表</h3>
      <el-table :data="gpaList" border stripe>
        <el-table-column prop="student_no" label="学号" width="120" />
        <el-table-column prop="student_name" label="姓名" width="120" />
        <el-table-column prop="class_name" label="班级" width="160" />
        <el-table-column prop="gpa" label="平均学分绩" width="120">
          <template #default="{ row }">
            <span class="gpa-value">{{ row.gpa }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_credits" label="总学分" width="100" />
        <el-table-column prop="remarks" label="备注" show-overflow-tooltip />
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form label-width="100px">
        <el-form-item label="学生">
          <el-select
            v-model="form.student_id"
            placeholder="选择学生"
            style="width: 320px"
            :disabled="isEdit"
            filterable
          >
            <el-option
              v-for="s in students"
              :key="s.id"
              :label="`${s.student_id} ${s.full_name} (${s.class_name})`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="学期">
          <el-tag>{{ termName }}</el-tag>
        </el-form-item>
        <el-form-item label="平均学分绩">
          <el-input-number v-model="form.gpa" :min="0" :max="100" :step="0.5" />
          <span class="hint" style="margin-left: 8px">范围 0-100</span>
        </el-form-item>
        <el-form-item label="总学分">
          <el-input-number v-model="form.total_credits" :min="0" :step="0.5" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remarks" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  getAdminStudents,
  getAdminTerms,
  getGpaForTerm,
  upsertGpa,
} from "../../api/score";

const router = useRouter();
const terms = ref<any[]>([]);
const students = ref<any[]>([]);
const gpaList = ref<any[]>([]);
const selectedTermId = ref<number>();

const dialogVisible = ref(false);
const isEdit = ref(false);
const saving = ref(false);
const form = reactive({
  student_id: undefined as number | undefined,
  gpa: 0,
  total_credits: 0,
  remarks: "",
});

const dialogTitle = computed(() => (isEdit.value ? "编辑学分绩" : "录入学分绩"));
const termName = computed(() =>
  terms.value.find(t => t.id === selectedTermId.value)?.display_name ?? ""
);

function goBack() {
  router.push("/admin/review");
}

function formatTime(t: string | null) {
  if (!t) return "-";
  return new Date(t).toLocaleString("zh-CN");
}

async function loadGpa() {
  if (!selectedTermId.value) return;
  gpaList.value = await getGpaForTerm(selectedTermId.value);
}

function openAddDialog() {
  if (!selectedTermId.value) {
    ElMessage.warning("请先选择学期");
    return;
  }
  isEdit.value = false;
  form.student_id = undefined;
  form.gpa = 0;
  form.total_credits = 0;
  form.remarks = "";
  dialogVisible.value = true;
}

function openEditDialog(row: any) {
  isEdit.value = true;
  form.student_id = row.student_id;
  form.gpa = row.gpa;
  form.total_credits = row.total_credits ?? 0;
  form.remarks = row.remarks ?? "";
  dialogVisible.value = true;
}

async function submit() {
  if (!selectedTermId.value || !form.student_id) {
    ElMessage.warning("请完整填写");
    return;
  }
  saving.value = true;
  try {
    await upsertGpa({
      student_id: form.student_id,
      term_id: selectedTermId.value,
      gpa: form.gpa,
      total_credits: form.total_credits || undefined,
      remarks: form.remarks || undefined,
    });
    ElMessage.success("保存成功");
    dialogVisible.value = false;
    await loadGpa();
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? "保存失败");
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  terms.value = await getAdminTerms();
  students.value = await getAdminStudents();
  if (terms.value.length > 0) {
    selectedTermId.value = terms.value[0].id;
    await loadGpa();
  }
});
</script>

<style scoped>
.page {
  padding: 24px;
  background: #f5f7fa;
}
.block { margin-top: 16px; }
.hint { color: #909399; font-size: 13px; }
.gpa-value { color: #409eff; font-weight: 600; }
</style>
