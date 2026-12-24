"use client";
import { Shell } from "../components";
import { useSessionUser } from "../lib";

export default function Profile(){
  const user=useSessionUser();
  return <Shell title="Profile"><div className="panel profile"><div className="avatar large">{user?.name?.[0]||"U"}</div><h2>{user?.name}</h2><p>{user?.email}</p><span className="badge completed">{user?.role?.replace("_"," ")}</span></div></Shell>;
}
