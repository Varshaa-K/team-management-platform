"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Shell, Loading, ErrorMessage } from "../../components";
import { api } from "../../lib";

export default function TaskDetail() {
  const {id}=useParams<{id:string}>();
  const [task,setTask]=useState<any>(null);
  const [comments,setComments]=useState<any[]>([]);
  const [activities,setActivities]=useState<any[]>([]);
  const [text,setText]=useState("");
  const [error,setError]=useState("");
  async function load(){
    try {
      const [t,c,a]=await Promise.all([api(`/api/tasks/${id}`),api(`/api/tasks/${id}/comments`),api(`/api/tasks/${id}/activities`)]);
      setTask(t);setComments(c);setActivities(a);
    } catch(e:any){setError(e.message)}
  }
  useEffect(()=>{load()},[id]);
  async function comment(e:React.FormEvent){e.preventDefault();try{await api(`/api/tasks/${id}/comments`,{method:"POST",body:JSON.stringify({content:text})});setText("");load()}catch(e:any){setError(e.message)}}
  async function statusChange(status:string){try{await api(`/api/tasks/${id}`,{method:"PATCH",body:JSON.stringify({status})});load()}catch(e:any){setError(e.message)}}
  return <Shell title="Task details"><ErrorMessage message={error}/>{!task?<Loading/>:<>
    <div className="detail-grid">
      <div className="panel task-detail"><div className="card-head"><h2>{task.title}</h2><span className={`badge ${task.status}`}>{task.status.replace("_"," ")}</span></div>
        <p>{task.description||"No description"}</p>
        <dl><dt>Project</dt><dd>{task.project_name}</dd><dt>Developer</dt><dd>{task.developer?.name||"-"}</dd><dt>Priority</dt><dd>{task.priority}</dd><dt>Due date</dt><dd>{task.due_date||"-"}</dd></dl>
        <label>Update status<select value={task.status} onChange={e=>statusChange(e.target.value)}><option value="pending">Pending</option><option value="in_progress">In progress</option><option value="in_review">In review</option><option value="completed">Completed</option></select></label>
      </div>
      <div className="panel"><h3>Activity history</h3>{activities.length===0?<p className="muted">No activity yet.</p>:<div className="timeline">{activities.map(a=><div key={a.id}><b>{a.action}</b><p>{a.details}</p><small>{a.actor.name} · {new Date(a.created_at).toLocaleString()}</small></div>)}</div>}</div>
    </div>
    <div className="panel comments"><h3>Comments</h3>{comments.map(c=><div className="comment" key={c.id}><div className="avatar small">{c.author.name[0]}</div><div><b>{c.author.name}</b><small>{new Date(c.created_at).toLocaleString()}</small><p>{c.content}</p></div></div>)}
      <form onSubmit={comment}><textarea required value={text} onChange={e=>setText(e.target.value)} placeholder="Add a comment or progress update..."/><button className="primary" type="submit">Post comment</button></form>
    </div>
  </>}</Shell>;
}
