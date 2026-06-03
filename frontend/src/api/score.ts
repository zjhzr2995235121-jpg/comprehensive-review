import http from "./http";

// ============================================================================
// 学生端
// ============================================================================
export async function getCategories() {
  const { data } = await http.get("/student/categories");
  return data;
}

export async function getCategoryTree() {
  const { data } = await http.get("/student/category-tree");
  return data;
}

export async function getTerms() {
  const { data } = await http.get("/student/terms");
  return data;
}

export async function createSubmission(payload: Record<string, unknown>) {
  const { data } = await http.post("/student/submissions", payload);
  return data;
}

export async function uploadProofFile(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await http.post("/student/upload-proof", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function getMySubmissions() {
  const { data } = await http.get("/student/submissions");
  return data;
}

// ============================================================================
// 管理员端
// ============================================================================
export async function getAdminTerms() {
  const { data } = await http.get("/admin/terms");
  return data;
}

export async function getPendingSubmissions() {
  const { data } = await http.get("/admin/reviews/pending");
  return data;
}

export async function reviewSubmission(
  submissionId: number,
  payload: { action: string; comment?: string }
) {
  const { data } = await http.post(`/admin/reviews/${submissionId}`, payload);
  return data;
}

export async function getAdminCategories() {
  const { data } = await http.get("/admin/categories");
  return data;
}

export async function updateCategory(
  categoryId: number,
  payload: {
    name?: string;
    level_score?: number;
    max_score?: number;
    description?: string;
    is_deduction?: boolean;
  }
) {
  const { data } = await http.put(`/admin/categories/${categoryId}`, payload);
  return data;
}

export async function getAdminStudents() {
  const { data } = await http.get("/admin/students");
  return data;
}

export async function getGpaForTerm(termId: number) {
  const { data } = await http.get(`/admin/gpa/${termId}`);
  return data;
}

export async function upsertGpa(payload: {
  student_id: number;
  term_id: number;
  gpa: number;
  total_credits?: number;
  remarks?: string;
}) {
  const { data } = await http.post("/admin/gpa", payload);
  return data;
}

export interface NlQueryResult {
  generated_sql: string;
  validated_sql: string;
  executed_sql: string;
  columns: string[] | null;
  rows: Record<string, unknown>[] | null;
  row_count: number | null;
  /** 根据查询结果生成的中文回答 */
  answer: string | null;
}

/** 自然语言 → 只读 SQL（LLM 可能较慢，单独加长超时） */
export async function adminNlQuery(payload: { question: string; dry_run?: boolean }) {
  const { data } = await http.post<NlQueryResult>("/admin/nl-query", payload, {
    timeout: 180_000,
  });
  return data;
}

// ============================================================================
// 统计 / 排行榜
// ============================================================================
export async function getLeaderboard(termId: number) {
  const { data } = await http.get(`/stats/term/${termId}/leaderboard`);
  return data;
}

export async function getMyScore(termId: number) {
  const { data } = await http.get(`/stats/my/${termId}`);
  return data;
}

export async function getMyBreakdown(termId: number) {
  const { data } = await http.get(`/stats/my/${termId}/breakdown`);
  return data;
}

export async function getStudentBreakdown(studentId: number, termId: number) {
  const { data } = await http.get(`/stats/admin/${studentId}/${termId}/breakdown`);
  return data;
}
