"use client";
import { useEffect, useState } from "react";
import { Shell, Loading, Empty, ErrorMessage } from "../components";
import { api, useSessionUser } from "../lib";

export default function TasksPage() {
  const [tasks,setTasks]=useState<any[]>([]);
  const [projects,setProjects]=useState<any[]>([]);
  const [search,setSearch]=useState("");
  const [status,setStatus]=useState("");
  const [priority,setPriority]=useState("");
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [show,setShow]=useState(false);
  const [projectUsers,setProjectUsers]=useState<any[]>([]);
  const [form,setForm]=useState({title:"",description:"",project_id:"",assigned_developer_id:"",priority:"medium",status:"pending",start_date:"",due_date:""});
  const user=useSessionUser();
  async function load() {
    setLoading(true);
    try {
      const data=await api(`/api/tasks?search=${encodeURIComponent(search)}&status=${status}&priority=${priority}&sort=due_date`);
      setTasks(data.items);
      const ps=await api("/api/projects?size=100"); setProjects(ps.items);
    } catch(e:any){setError(e.message)} finally{setLoading(false)}
  }
  useEffect(()=>{load()},[search,status,priority]);
  async function projectChanged(projectId:string) {
    setForm({...form,project_id:projectId,assigned_developer_id:""});
    if(projectId){const p=await api(`/api/projects/${projectId}`);setProjectUsers(p.developers)}
  }
  async function create(e:React.FormEvent) {
    e.preventDefault(); setError("");
    try {await api("/api/tasks",{method:"POST",body:JSON.stringify({...form,start_date:form.start_date||null,due_date:form.due_date||null})});setShow(false);load()}
    catch(e:any){setError(e.message)}
  }
  return <Shell title="Tasks">
    <ErrorMessage message={error}/>
    <div className="toolbar">
      <input placeholder="Search tasks..." value={search} onChange={e=>setSearch(e.target.value)}/>
      <select value={status} onChange={e=>setStatus(e.target.value)}><option value="">All statuses</option><option value="pending">Pending</option><option value="in_progress">In progress</option><option value="in_review">In review</option><option value="completed">Completed</option></select>
      <select value={priority} onChange={e=>setPriority(e.target.value)}><option value="">All priorities</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select>
      {(user?.role==="admin"||user?.role==="project_manager")&&<button className="primary" onClick={()=>setShow(!show)}>New task</button>}
    </div>
    {show&&<form className="panel form-grid" onSubmit={create}>
      <label>Title<input required value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/></label>
      <label>Description<textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label>
      <label>Project<select required value={form.project_id} onChange={e=>projectChanged(e.target.value)}><option value="">Select project</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
      <label>Developer<select required value={form.assigned_developer_id} onChange={e=>setForm({...form,assigned_developer_id:e.target.value})}><option value="">Select developer</option>{projectUsers.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
      <label>Priority<select value={form.priority} onChange={e=>setForm({...form,priority:e.target.value})}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label>
      <label>Start date<input type="date" value={form.start_date} onChange={e=>setForm({...form,start_date:e.target.value})}/></label>
      <label>Due date<input type="date" value={form.due_date} onChange={e=>setForm({...form,due_date:e.target.value})}/></label>
      <button className="primary" type="submit">Create task</button>
    </form>}
    {loading?<Loading/>:tasks.length===0?<Empty text="No tasks found."/>:<div className="table-wrap"><table><thead><tr><th>Task</th><th>Project</th><th>Developer</th><th>Priority</th><th>Status</th><th>Due</th></tr></thead><tbody>
      {tasks.map(t=><tr key={t.id}><td><a href={`/tasks/${t.id}`}>{t.title}</a>{t.overdue&&<span className="overdue"> Overdue</span>}</td><td>{t.project_name}</td><td>{t.developer?.name||"-"}</td><td><span className={`badge ${t.priority}`}>{t.priority}</span></td><td><span className={`badge ${t.status}`}>{t.status.replace("_"," ")}</span></td><td>{t.due_date||"-"}</td></tr>)}
    </tbody></table></div>}
  </Shell>;
}
