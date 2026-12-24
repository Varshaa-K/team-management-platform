"use client";
import { useEffect, useState } from "react";
import { Shell, Loading, Empty, ErrorMessage } from "../components";
import { api, useSessionUser } from "../lib";

export default function UsersPage(){
  const [users,setUsers]=useState<any[]>([]);
  const [search,setSearch]=useState("");
  const [role,setRole]=useState("");
  const [error,setError]=useState("");
  const [loading,setLoading]=useState(true);
  const current=useSessionUser();
  async function load(){setLoading(true);try{const d=await api(`/api/users?search=${encodeURIComponent(search)}&role=${role}&size=100`);setUsers(d.items)}catch(e:any){setError(e.message)}finally{setLoading(false)}}
  useEffect(()=>{load()},[search,role]);
  async function toggle(u:any){try{await api(`/api/users/${u.id}`,{method:"PATCH",body:JSON.stringify({is_active:!u.is_active})});load()}catch(e:any){setError(e.message)}}
  if(current?.role!=="admin") return <Shell title="Users"><Empty text="Administrator access required."/></Shell>;
  return <Shell title="User management"><ErrorMessage message={error}/><div className="toolbar"><input placeholder="Search users..." value={search} onChange={e=>setSearch(e.target.value)}/><select value={role} onChange={e=>setRole(e.target.value)}><option value="">All roles</option><option value="admin">Admin</option><option value="project_manager">Project Manager</option><option value="developer">Developer</option></select></div>
  {loading?<Loading/>:users.length===0?<Empty text="No users found."/>:<div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.map(u=><tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.role.replace("_"," ")}</td><td><span className={`badge ${u.is_active?"completed":"pending"}`}>{u.is_active?"Active":"Inactive"}</span></td><td><button className="secondary" onClick={()=>toggle(u)}>{u.is_active?"Deactivate":"Activate"}</button></td></tr>)}</tbody></table></div>}
  </Shell>;
}
