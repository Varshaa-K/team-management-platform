"use client";
import { useEffect, useState } from "react";
import { Shell, Loading, Empty, ErrorMessage } from "../components";
import { api, useSessionUser } from "../lib";

type ProjectForm = {
  name: string;
  description: string;
  status: string;
  start_date: string;
  end_date: string;
  manager_id: string;
  developer_ids: string[];
};

const emptyProjectForm = (): ProjectForm => ({
  name: "",
  description: "",
  status: "planned",
  start_date: "",
  end_date: "",
  manager_id: "",
  developer_ids: [],
});

export default function ProjectsPage() {
  const [projects, setProjects] = useState<any[]>([]);
  const [managers, setManagers] = useState<any[]>([]);
  const [developers, setDevelopers] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [show, setShow] = useState(false);
  const [editingProjectId, setEditingProjectId] = useState<string | null>(null);
  const [form, setForm] = useState<ProjectForm>(emptyProjectForm);
  const user = useSessionUser();
  async function load() {
    setLoading(true);
    try {
      const data = await api(`/api/projects?search=${encodeURIComponent(search)}&status=${status}`);
      setProjects(data.items);
      if (user?.role === "admin") {
        const pm = await api("/api/users?role=project_manager&size=100");
        const dev = await api("/api/users?role=developer&size=100");
        setManagers(pm.items); setDevelopers(dev.items);
      }
    } catch(e:any) { setError(e.message); } finally { setLoading(false); }
  }
  useEffect(()=>{load()}, [search,status,user?.role]);
  function openCreateForm() {
    setEditingProjectId(null);
    setForm(emptyProjectForm());
    setShow(true);
  }
  function openEditForm(project: any) {
    setEditingProjectId(project.id);
    setForm({
      name: project.name,
      description: project.description || "",
      status: project.status,
      start_date: project.start_date || "",
      end_date: project.end_date || "",
      manager_id: project.manager_id || "",
      developer_ids: project.developers.map((developer: any) => developer.id),
    });
    setShow(true);
  }
  function closeForm() {
    setShow(false);
    setEditingProjectId(null);
  }
  async function saveProject(e:React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const payload = {...form,start_date:form.start_date||null,end_date:form.end_date||null};
      if (editingProjectId) {
        await api(`/api/projects/${editingProjectId}`,{method:"PATCH",body:JSON.stringify(payload)});
      } else {
        await api("/api/projects",{method:"POST",body:JSON.stringify(payload)});
      }
      closeForm();
      setForm(emptyProjectForm());
      await load();
    } catch(e:any){setError(e.message)}
  }
  async function remove(id:string) {
    if (!confirm("Delete this project and all of its tasks?")) return;
    try { await api(`/api/projects/${id}`,{method:"DELETE"}); load(); } catch(e:any){setError(e.message)}
  }
  return <Shell title="Projects">
    <ErrorMessage message={error}/>
    <div className="toolbar">
      <input placeholder="Search projects..." value={search} onChange={e=>setSearch(e.target.value)}/>
      <select value={status} onChange={e=>setStatus(e.target.value)}><option value="">All statuses</option><option value="planned">Planned</option><option value="active">Active</option><option value="completed">Completed</option><option value="on_hold">On hold</option></select>
      {user?.role==="admin" && <button className="primary" onClick={openCreateForm}>New project</button>}
    </div>
    {show && <form className="panel form-grid" onSubmit={saveProject}>
      <div className="form-heading" style={{gridColumn:"1 / -1",display:"flex",justifyContent:"space-between",alignItems:"center"}}><h3>{editingProjectId ? "Edit project" : "New project"}</h3><button className="secondary" type="button" onClick={closeForm}>Cancel</button></div>
      <label>Project name<input required value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/></label>
      <label>Description<textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label>
      <label>Status<select value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option value="planned">Planned</option><option value="active">Active</option><option value="completed">Completed</option><option value="on_hold">On hold</option></select></label>
      <label>Project manager<select required value={form.manager_id} onChange={e=>setForm({...form,manager_id:e.target.value})}><option value="">Select manager</option>{managers.map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</select></label>
      <label>Start date<input type="date" value={form.start_date} onChange={e=>setForm({...form,start_date:e.target.value})}/></label>
      <label>End date<input type="date" value={form.end_date} onChange={e=>setForm({...form,end_date:e.target.value})}/></label>
      <label>Developers<select multiple value={form.developer_ids} onChange={e=>setForm({...form,developer_ids:Array.from(e.target.selectedOptions,o=>o.value)})}>{developers.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
      <button className="primary" type="submit">{editingProjectId ? "Save changes" : "Create project"}</button>
    </form>}
    {loading?<Loading/>:projects.length===0?<Empty text="No projects found."/>:<div className="card-grid">{projects.map(p=><article className="project-card" key={p.id}>
      <div className="card-head"><h3>{p.name}</h3><span className={`badge ${p.status}`}>{p.status.replace("_"," ")}</span></div>
      <p>{p.description||"No description"}</p>
      <div className="meta"><span>{p.task_count} tasks</span><span>{p.developers.length} developers</span></div>
      {p.manager&&<small>Manager: {p.manager.name}</small>}
      {user?.role==="admin"&&<div className="project-actions" style={{display:"flex",gap:"8px",marginTop:"12px"}}><button className="secondary" onClick={()=>openEditForm(p)}>Edit</button><button className="danger" onClick={()=>remove(p.id)}>Delete</button></div>}
    </article>)}</div>}
  </Shell>;
}
