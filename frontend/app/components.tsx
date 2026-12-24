"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { clearSession, getUser, type SessionUser } from "./lib";

export function Shell({ title, children }: { title: string; children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<SessionUser | null>(null);
  useEffect(() => {
    const current = getUser();
    if (!current) router.replace("/login");
    else setUser(current);
  }, [router]);
  useEffect(() => {
    function handleUnauthorized() {
      clearSession();
      router.replace("/login");
    }
    window.addEventListener("teamflow:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("teamflow:unauthorized", handleUnauthorized);
  }, [router]);
  function logout() {
    clearSession();
    router.replace("/login");
  }
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">T</span><b>TeamFlow</b></div>
        <nav>
          <a href="/dashboard">Dashboard</a>
          <a href="/projects">Projects</a>
          <a href="/tasks">Tasks</a>
          {user?.role === "admin" && <a href="/users">Users</a>}
          <a href="/profile">Profile</a>
        </nav>
        <button className="logout" onClick={logout}>Sign out</button>
      </aside>
      <main className="main">
        <header className="topbar"><h1>{title}</h1><div className="avatar">{user?.name?.[0] || "U"}</div></header>
        <section className="content">{children}</section>
      </main>
    </div>
  );
}

export function Card({ title, value, tone = "" }: { title: string; value: number; tone?: string }) {
  return <div className={`stat-card ${tone}`}><span>{title}</span><strong>{value}</strong></div>;
}

export function Loading() {
  return <div className="loading">Loading...</div>;
}

export function Empty({ text }: { text: string }) {
  return <div className="empty">{text}</div>;
}

export function ErrorMessage({ message }: { message: string }) {
  return message ? <div className="error">{message}</div> : null;
}
