"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "../lib";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ name:"", email:"", password:"", role:"developer" });
  const [error, setError] = useState("");
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const result = await api("/api/auth/register", { method:"POST", body:JSON.stringify(form) });
      localStorage.setItem("teamflow_token", result.token);
      localStorage.setItem("teamflow_user", JSON.stringify(result.user));
      router.push("/dashboard");
    } catch (e:any) { setError(e.message); }
  }
  return <main className="auth-page"><form className="auth-card" onSubmit={submit}>
    <div className="auth-brand"><span className="brand-mark">T</span><b>TeamFlow</b></div>
    <h2>Create account</h2><p>The first registered account becomes admin.</p>
    {error && <div className="error">{error}</div>}
    <label>Name<input required minLength={2} value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/></label>
    <label>Email<input type="email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label>
    <label>Password<input type="password" required minLength={8} value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label>
    <label>Role<select value={form.role} onChange={e=>setForm({...form,role:e.target.value})}><option value="developer">Developer</option><option value="project_manager">Project Manager</option></select></label>
    <button className="primary" type="submit">Create account</button>
    <div className="auth-link">Already registered? <a href="/login">Sign in</a></div>
  </form></main>;
}
