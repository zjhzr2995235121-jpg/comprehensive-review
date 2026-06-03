<template>
  <div class="page">
    <el-page-header content="自然语言查库" @back="goBack" />
    <el-result icon="info" title="已改用右下角浮动窗口">
      <template #sub-title>
        请点击页面右下角的「查库」按钮打开可拖动的小窗口；本页将自动返回审核中心。
      </template>
      <template #extra>
        <el-button type="primary" @click="openAndBack">打开查库窗口</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import { openNlQueryPanel } from "../../composables/nlQueryPanel";

const router = useRouter();

function goBack() {
  router.push("/admin/review");
}

function openAndBack() {
  openNlQueryPanel();
  router.push("/admin/review");
}

onMounted(() => {
  openNlQueryPanel();
  router.replace("/admin/review");
});
</script>

<style scoped>
.page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}
</style>
