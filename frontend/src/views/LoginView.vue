<template>
  <div class="container">
    <el-card class="card">
      <h2>地理科学学院综合测评平台</h2>
      <el-tabs v-model="activeTab">
        <el-tab-pane label="登录" name="login">
          <el-form @submit.prevent="handleLogin">
            <el-form-item label="账号">
              <el-input v-model="loginForm.username" placeholder="学生用学号，管理员用 admin" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="loginForm.password" type="password" />
            </el-form-item>
            <el-button type="primary" @click="handleLogin" :loading="loading">登录</el-button>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="注册" name="register">
          <el-form @submit.prevent="handleRegister">
            <el-form-item label="学号/账号">
              <el-input v-model="registerForm.username" placeholder="例如：20250014" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="registerForm.password" type="password" />
            </el-form-item>
            <el-form-item label="姓名">
              <el-input v-model="registerForm.full_name" placeholder="真实姓名" />
            </el-form-item>
            <el-form-item label="班级">
              <el-input v-model="registerForm.class_name" placeholder="例如：2024级1班" />
            </el-form-item>
            <el-form-item label="专业">
              <el-input v-model="registerForm.major" placeholder="例如：所在专业全称" />
            </el-form-item>
            <el-button type="primary" @click="handleRegister" :loading="loading">注册并登录</el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <p class="tip">演示账号：admin/admin123 或 20250001/student123（演示学生不参与学期排行榜）</p>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { login, register } from "../api/auth";

const router = useRouter();

const loading = ref(false);
const activeTab = ref<"login" | "register">("login");

const loginForm = reactive({
  username: "",
  password: "",
});

const registerForm = reactive({
  username: "",
  password: "",
  full_name: "",
  class_name: "",
  major: "",
});

async function handleLogin() {
  loading.value = true;
  try {
    const data = await login({ username: loginForm.username, password: loginForm.password });
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("role", data.role);
    localStorage.setItem("fullName", data.full_name);
    if (data.role === "admin") {
      router.push("/admin/review");
    } else {
      router.push("/student");
    }
  } catch {
    ElMessage.error("登录失败，请检查账号密码");
  } finally {
    loading.value = false;
  }
}

async function handleRegister() {
  loading.value = true;
  try {
    if (!registerForm.username || !registerForm.password || !registerForm.full_name) {
      ElMessage.warning("请填写学号、密码和姓名");
      return;
    }
    const data = await register({
      username: registerForm.username,
      password: registerForm.password,
      full_name: registerForm.full_name,
      class_name: registerForm.class_name || null,
      major: registerForm.major || null,
    });
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("role", data.role);
    localStorage.setItem("fullName", data.full_name);
    router.push(data.role === "admin" ? "/admin/review" : "/student");
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? "注册失败");
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
}
.card {
  width: 480px;
}
.tip {
  margin-top: 12px;
  color: #909399;
  font-size: 13px;
}
</style>
