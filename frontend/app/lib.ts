"use client";

import { useEffect, useState } from "react";

export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type SessionUser = {
  id: string;
  name: string;
  email: string;
  role: "admin" | "project_manager" | "developer";
  is_active: boolean;
};

export function getToken() {
  return typeof window !== "undefined" ? localStorage.getItem("teamflow_token") : null;
}

export function getUser(): SessionUser | null {
  if (typeof window === "undefined") return null;
  const value = localStorage.getItem("teamflow_user");
  return value ? JSON.parse(value) as SessionUser : null;
}

export function clearSession() {
  localStorage.removeItem("teamflow_token");
  localStorage.removeItem("teamflow_user");
}

export function useSessionUser(): SessionUser | null {
  const [user, setUser] = useState<SessionUser | null>(null);
  useEffect(() => {
    setUser(getUser());
  }, []);
  return user;
}

export async function api(path: string, options: RequestInit = {}) {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  let data = null;
  const text = await response.text();
  if (text) data = JSON.parse(text);
  if (response.status === 401 && token && !path.startsWith("/api/auth/")) {
    window.dispatchEvent(new Event("teamflow:unauthorized"));
  }
  if (!response.ok) throw new Error(data?.detail || `Request failed (${response.status})`);
  return data;
}
