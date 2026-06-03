import { createRouter, createWebHistory } from "vue-router";

import LoginView from "../views/LoginView.vue";
import StudentDashboard from "../views/student/StudentDashboard.vue";
import AdminReview from "../views/admin/AdminReview.vue";
import AdminStats from "../views/admin/AdminStats.vue";
import AdminCategories from "../views/admin/AdminCategories.vue";
import AdminGpa from "../views/admin/AdminGpa.vue";
import AdminNlQuery from "../views/admin/AdminNlQuery.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/login" },
    { path: "/login", component: LoginView },
    { path: "/student", component: StudentDashboard },
    { path: "/admin/review", component: AdminReview },
    { path: "/admin/stats", component: AdminStats },
    { path: "/admin/categories", component: AdminCategories },
    { path: "/admin/gpa", component: AdminGpa },
    { path: "/admin/nl-query", component: AdminNlQuery },
  ]
});

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem("token");
  if (to.path !== "/login" && !token) {
    next("/login");
    return;
  }
  next();
});

export default router;
