import http from "./http";

export interface LoginPayload {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  role: string;
  full_name: string;
}

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  const { data } = await http.post("/auth/login", payload);
  return data;
}

export interface RegisterPayload {
  username: string;
  password: string;
  full_name: string;
  // 可选：不填则默认等于 username
  student_id?: string | null;
  class_name?: string | null;
  major?: string | null;
}

export async function register(payload: RegisterPayload): Promise<LoginResponse> {
  const { data } = await http.post("/auth/register", payload);
  return data;
}
