<template>
  <div class="page">
    <el-page-header content="管理员端 - 综测统计与排行榜" @back="goBack" />

    <el-card class="block">
      <el-space>
        <el-select v-model="selectedTermId" placeholder="选择学期" style="width: 220px">
          <el-option
            v-for="t in terms"
            :key="t.id"
            :label="t.display_name"
            :value="t.id"
          />
        </el-select>
        <el-button type="primary" @click="loadStats">查询排行榜</el-button>
        <el-button @click="exportCsv" :disabled="rows.length === 0">导出 CSV</el-button>
      </el-space>
    </el-card>

    <el-card class="block">
      <h3 class="section-title">
        综测得分公式：
        <span class="formula">
          总分 = 思想品德 × <b>10%</b> + 专业学习 × <b>70%</b> + 身心素质 × <b>5%</b> + 能力素质 × <b>15%</b>
        </span>
      </h3>
      <p class="section-hint">
        排行榜按专业分开展示；「专业内排名」仅在同一专业内比较。演示账号（20250001～20250003）不参与排行。
      </p>

      <template v-if="leaderboardSections.length > 0">
        <div
          v-for="(sec, secIdx) in leaderboardSections"
          :key="sec.title + '-' + secIdx"
          class="major-section"
        >
          <el-card shadow="never" class="major-card">
            <template #header>
              <div class="major-card-header">
                <span class="major-title">{{ sec.title }}</span>
                <span class="major-count">共 {{ sec.rows.length }} 人</span>
              </div>
            </template>
            <el-table :data="sec.rows" border stripe>
              <el-table-column label="专业内排名" width="110" prop="major_rank">
                <template #default="{ row }">
                  <el-tag v-if="row.major_rank === 1" type="danger">🥇 {{ row.major_rank }}</el-tag>
                  <el-tag v-else-if="row.major_rank === 2" type="warning">🥈 {{ row.major_rank }}</el-tag>
                  <el-tag v-else-if="row.major_rank === 3" type="success">🥉 {{ row.major_rank }}</el-tag>
                  <span v-else>{{ row.major_rank }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="student_no" label="学号" width="110" />
              <el-table-column prop="student_name" label="姓名" width="100" />
              <el-table-column prop="class_name" label="班级" width="140" />
              <el-table-column prop="moral_score" label="思想品德" width="100">
                <template #default="{ row }">
                  <span class="moral-text">{{ row.moral_score }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="academic_score" label="专业学习" width="100">
                <template #default="{ row }">
                  <span class="academic-text">{{ row.academic_score }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="physical_score" label="身心素质" width="100">
                <template #default="{ row }">
                  <span class="physical-text">{{ row.physical_score }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="ability_score" label="能力素质" width="100">
                <template #default="{ row }">
                  <span class="ability-text">{{ row.ability_score }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="total_score" label="加权总分" width="120">
                <template #default="{ row }">
                  <span class="total-text">{{ row.total_score }}</span>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="100" fixed="right">
                <template #default="{ row }">
                  <el-button size="small" @click="viewDetail(row)">明细</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </template>
      <el-empty v-else description="暂无数据，请选择学期后查询" />
    </el-card>

    <!-- 学生详细分解弹窗 -->
    <el-dialog v-model="detailVisible" :title="detailTitle" width="800px">
      <div v-if="detailData">
        <div class="detail-total">
          <span>加权总分</span>
          <span class="big-num">{{ detailData.weighted_total }}</span>
        </div>
        <el-table :data="detailData.modules" border>
          <el-table-column prop="module_name" label="模块" width="100" />
          <el-table-column label="权重" width="80">
            <template #default="{ row }">
              {{ (row.weight * 100).toFixed(0) }}%
            </template>
          </el-table-column>
          <el-table-column prop="base_score" label="基础分" width="80" />
          <el-table-column prop="raw_add" label="加分" width="80">
            <template #default="{ row }">
              <span class="plus-text">+{{ row.raw_add.toFixed(1) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="raw_minus" label="扣分" width="80">
            <template #default="{ row }">
              <span class="minus-text">-{{ row.raw_minus.toFixed(1) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="final_score" label="模块得分" width="100">
            <template #default="{ row }">
              <b>{{ row.final_score.toFixed(2) }}</b>
            </template>
          </el-table-column>
          <el-table-column label="加权计入">
            <template #default="{ row }">
              {{ (row.final_score * row.weight).toFixed(2) }}
            </template>
          </el-table-column>
        </el-table>

        <div v-for="m in detailData.modules" :key="m.module_code">
          <div v-if="m.items.length > 0" class="items-section">
            <h4>{{ m.module_name }} 明细</h4>
            <el-table :data="m.items" border size="small">
              <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
              <el-table-column prop="category_name" label="加分项" min-width="160" show-overflow-tooltip />
              <el-table-column prop="sub_module_name" label="子模块" width="140" />
              <el-table-column prop="level" label="等级" width="80">
                <template #default="{ row }">
                  <el-tag size="small">{{ levelLabel(row.level) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="分值" width="90">
                <template #default="{ row }">
                  <span :class="row.is_deduction ? 'minus-text' : 'plus-text'">
                    {{ row.is_deduction ? '-' : '+' }}{{ row.score }}
                  </span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  getAdminTerms,
  getLeaderboard,
  getStudentBreakdown,
} from "../../api/score";

const router = useRouter();
const terms = ref<any[]>([]);
const rows = ref<any[]>([]);
const selectedTermId = ref<number>();

const detailVisible = ref(false);
const detailTitle = ref("");
const detailData = ref<any>(null);

/** 与后端分组展示一致：空专业归为「（未填写专业）」 */
function majorSectionTitle(r: { major?: string | null }): string {
  const m = r.major;
  if (m == null || (typeof m === "string" && !m.trim())) {
    return "（未填写专业）";
  }
  return String(m).trim();
}

/** 按接口返回顺序切分为「专业 → 行列表」 */
const leaderboardSections = computed(() => {
  const list = rows.value;
  if (!list.length) {
    return [] as { title: string; rows: any[] }[];
  }
  const sections: { title: string; rows: any[] }[] = [];
  let title = majorSectionTitle(list[0]);
  let buf: any[] = [list[0]];
  for (let i = 1; i < list.length; i++) {
    const r = list[i];
    const k = majorSectionTitle(r);
    if (k !== title) {
      sections.push({ title, rows: buf });
      title = k;
      buf = [r];
    } else {
      buf.push(r);
    }
  }
  sections.push({ title, rows: buf });
  return sections;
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

function goBack() {
  router.push("/admin/review");
}

async function loadStats() {
  if (!selectedTermId.value) {
    ElMessage.warning("请先选择学期");
    return;
  }
  rows.value = await getLeaderboard(selectedTermId.value);
}

async function viewDetail(row: any) {
  if (!selectedTermId.value) return;
  detailTitle.value = `${row.student_name}（${row.student_no}）综测明细`;
  detailData.value = await getStudentBreakdown(row.student_id, selectedTermId.value);
  detailVisible.value = true;
}

function exportCsv() {
  const headers = [
    "专业内排名",
    "专业",
    "学号",
    "姓名",
    "班级",
    "思想品德",
    "专业学习",
    "身心素质",
    "能力素质",
    "加权总分",
  ];
  const csv: string[] = [];
  leaderboardSections.value.forEach((sec, idx) => {
    if (idx > 0) {
      csv.push("");
    }
    csv.push(`【${sec.title}】`);
    csv.push(headers.join(","));
    sec.rows.forEach(r => {
      csv.push(
        [
          r.major_rank,
          sec.title,
          r.student_no || "",
          r.student_name,
          r.class_name || "",
          r.moral_score,
          r.academic_score,
          r.physical_score,
          r.ability_score,
          r.total_score,
        ].join(",")
      );
    });
  });
  const blob = new Blob(["\uFEFF" + csv.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  const term = terms.value.find(t => t.id === selectedTermId.value)?.display_name;
  link.href = url;
  link.download = `综测排行榜_${term}.csv`;
  link.click();
}

onMounted(async () => {
  terms.value = await getAdminTerms();
  if (terms.value.length > 0) {
    selectedTermId.value = terms.value[0].id;
    await loadStats();
  }
});
</script>

<style scoped>
.page {
  padding: 24px;
  background: #f5f7fa;
}
.block {
  margin-top: 16px;
}
.section-title {
  font-size: 14px;
  margin: 0 0 16px;
  font-weight: 500;
}
.formula {
  color: #606266;
}
.formula b {
  color: #409eff;
}
.section-hint {
  font-size: 13px;
  color: #909399;
  margin: 0 0 16px;
}
.major-section {
  margin-top: 16px;
}
.major-section:first-of-type {
  margin-top: 0;
}
.major-card {
  border: 1px solid #ebeef5;
}
.major-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.major-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.major-count {
  font-size: 13px;
  font-weight: normal;
  color: #909399;
  flex-shrink: 0;
}
.moral-text { color: #e6a23c; font-weight: 600; }
.academic-text { color: #409eff; font-weight: 600; }
.physical-text { color: #67c23a; font-weight: 600; }
.ability-text { color: #909399; font-weight: 600; }
.total-text { color: #f56c6c; font-weight: 700; font-size: 16px; }
.plus-text { color: #67c23a; }
.minus-text { color: #f56c6c; }
.detail-total {
  text-align: center;
  padding: 12px 0;
  background: linear-gradient(135deg, #1e3a8a, #3b82f6);
  color: white;
  border-radius: 6px;
  margin-bottom: 16px;
}
.detail-total .big-num {
  display: block;
  font-size: 36px;
  font-weight: 700;
}
.items-section {
  margin-top: 16px;
}
.items-section h4 {
  margin: 12px 0 8px;
  color: #303133;
}
</style>
