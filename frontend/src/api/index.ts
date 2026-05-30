import { api } from "./client";
import type { Profile } from "../types";

export async function getMe() {
  const res = await api.get<import("../types").User>("/auth/me");
  return res.data;
}

export async function logout() {
  return api.post("/auth/logout");
}

export async function login(email: string, password: string) {
  return api.post("/auth/login", { email, password });
}

export async function register(email: string, password: string, displayName: string) {
  return api.post("/auth/register", { email, password, display_name: displayName });
}

export async function getProfile() {
  const res = await api.get<Profile>("/me/profile");
  return res.data;
}

export async function updateProfile(payload: { target_level?: string; exam_date?: string | null }) {
  const res = await api.patch<Profile>("/me/profile", payload);
  return res.data;
}

export async function getWeakness() {
  const res = await api.get("/me/weakness");
  return res.data;
}

export async function startDiagnostic() {
  const res = await api.post("/diagnostic/start");
  return res.data;
}

export async function answerDiagnostic(sessionId: string, questionId: string, selectedIndex: number) {
  const res = await api.post(`/diagnostic/${sessionId}/answer`, {
    question_id: questionId,
    selected_index: selectedIndex,
  });
  return res.data;
}

export async function finishDiagnostic(sessionId: string) {
  const res = await api.post(`/diagnostic/${sessionId}/finish`);
  return res.data;
}

export async function getDiagnosticResult(sessionId: string) {
  const res = await api.get(`/diagnostic/${sessionId}/result`);
  return res.data;
}

export async function createPracticePlan(targetCount = 20) {
  const res = await api.post("/practice/plan", { target_count: targetCount });
  return res.data as { plan_id: string };
}

export async function getPlan(planId: string) {
  const res = await api.get(`/practice/plan/${planId}`);
  return res.data;
}

export async function finishPractice(planId: string) {
  const res = await api.post(`/practice/${planId}/finish`);
  return res.data as { message: string; next_plan_id: string | null };
}

export async function getPracticeResult(planId: string) {
  const res = await api.get(`/practice/${planId}/result`);
  return res.data;
}

export async function getHistory() {
  const res = await api.get("/me/history");
  return res.data;
}
