<template>
  <router-view />
  <AdminNlQueryFloat v-if="showAdminNlFloat" />
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AdminNlQueryFloat from "./components/AdminNlQueryFloat.vue";

const route = useRoute();

const showAdminNlFloat = computed(
  () =>
    route.path.startsWith("/admin") && localStorage.getItem("role") === "admin"
);
</script>
