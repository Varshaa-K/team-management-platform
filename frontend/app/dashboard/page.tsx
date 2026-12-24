"use client";
import { useEffect, useState } from "react";
import { Shell, Card, Loading, ErrorMessage } from "../components";
import { api, useSessionUser } from "../lib";

export default function Dashboard() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/api/dashboard").then(setData).catch(e => setError(e.message)); }, []);
  const role = useSessionUser()?.role.replace("_", " ");
  return <Shell title={`${role || "Team"} dashboard`}>
    <ErrorMessage message={error}/>
    {!data ? <Loading/> : <>
      <div className="stats">
        <Card title="Total projects" value={data.total_projects}/>
        <Card title="Assigned tasks" value={data.total_tasks}/>
        <Card title="Completed" value={data.completed} tone="green"/>
        <Card title="Overdue" value={data.overdue} tone="red"/>
        <Card title="Completion" value={data.completion_percentage} tone="blue"/>
      </div>
      <div className="chart-grid">
        <Chart title="Task status" rows={data.status_chart}/>
        <Chart title="Tasks by priority" rows={data.priority_chart}/>
      </div>
    </>}
  </Shell>;
}

function Chart({title, rows}: {title:string; rows:any[]}) {
  const max = Math.max(...rows.map(r => r.value), 1);
  return <div className="panel"><h3>{title}</h3>{rows.map(row =>
    <div className="bar-row" key={row.name}><div className="bar-label"><span>{row.name}</span><b>{row.value}</b></div>
      <div className="bar-track"><div className="bar-fill" style={{width:`${row.value/max*100}%`}}/></div>
    </div>)}</div>;
}
