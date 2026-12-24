"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "../lib";

export default function LoginPage() {
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const result = await api("/api/auth/login", { method: "POST", body: JSON.stringify(form) });
      localStorage.setItem("teamflow_token", result.token);
      localStorage.setItem("teamflow_user", JSON.stringify(result.user));
      router.push("/dashboard");
    } catch (e: any) { setError(e.message); }
  }
  return <main className="auth-page"><form className="auth-card" onSubmit={submit}>
    <div className="auth-brand"><span className="brand-mark">T</span><b>TeamFlow</b></div>
    <h2>Welcome back</h2><p>Sign in to manage your work.</p>
    {error && <div className="error">{error}</div>}
    <label>Email<input type="email" required value={form.email} onChange={e => setForm({...form, email:e.target.value})} /></label>
    <label>Password<input type="password" required value={form.password} onChange={e => setForm({...form, password:e.target.value})} /></label>
    <button className="primary" type="submit">Sign in</button>
    <div className="auth-link">New here? <a href="/register">Create an account</a></div>
  </form></main>;
}
