import {tr} from "../language";
import {useEffect,useState,useRef} from "react";
import {Link,useLocation} from "react-router";
import {clangenRunner} from "../python/clangenRunner";
import "../styles/woodland-navigation.css";
const primary=[["⌂","Home","/"],["▤","Events","/events"],["♧","Patrols","/patrols"],["☆","Training","/training"],["♡","Mediate","/mediate"]];
const groups=[
["Clan members",[["Cats","/cats"],["Allegiances","/allegiances"],["Pending recruits","/cats?category=pending_recruits"],["Skills","/skills"],["Nursery","/nursery"],["Medicine","/medicine"]]],
["Management",[["Leader's Den","/dens/leaders-den"],["Deputy & assignments","/deputy"],["The Elites","/elites"],["Warrior's Den","/dens/warriors-den"],["Justice & investigations","/justice"],["Clan politics","/politics"],["Warrior Code","/code"]]],
["Outside world",[["Other Clans","/other-clans"]]],
["History & records",[["Family trees","/family-trees"],["Clan history","/history"],["Population statistics","/statistics"]]],
["Game",[["Settings","/settings"]]]
] as const;
function Navbar(){
 const location=useLocation();
 const [open,setOpen]=useState(false);
 const trigger=useRef<HTMLButtonElement>(null);
 const close=useRef<HTMLButtonElement>(null);
 useEffect(()=>{if(localStorage.getItem("queueCatRefresh")){localStorage.removeItem("queueCatRefresh");clangenRunner.refreshCats();}},[]);
 useEffect(()=>{setOpen(false);},[location.key]);
 useEffect(()=>{if(!open)return;close.current?.focus();const onKey=(e:KeyboardEvent)=>{if(e.key==="Escape"){setOpen(false);trigger.current?.focus();}};window.addEventListener("keydown",onKey);return()=>window.removeEventListener("keydown",onKey);},[open]);
 const active=(path:string)=>{const [base,query]=path.split("?");return base==="/"?location.pathname==="/":query?location.pathname===base&&location.search==="?"+query:location.pathname===base||location.pathname.startsWith(base+"/");};
 return <>
 {open&&<><button className="woodland-scrim" aria-label="Close menu" onClick={()=>{setOpen(false);trigger.current?.focus();}}/><section id="woodland-more" className="woodland-more" aria-label="More navigation"><header><h2>{tr("More")}</h2><button ref={close} onClick={()=>{setOpen(false);trigger.current?.focus();}}>× {tr("Close")}</button></header>{groups.map(([label,items])=><section key={label}><h3>{tr(label)}</h3><div className="woodland-menu-grid">{items.map(([name,path])=><Link key={path} to={path} onClick={()=>setOpen(false)} aria-current={active(path)?"page":undefined}>{tr(name)}{active(path)?" ✓":""}</Link>)}</div></section>)}</section></>}
 <nav className="woodland-nav" aria-label="Main navigation">{primary.map(([icon,label,path])=><Link key={path} to={path} onClick={()=>setOpen(false)} aria-current={active(path)?"page":undefined}><span aria-hidden="true">{icon}</span><small>{tr(label)}</small></Link>)}<button ref={trigger} aria-expanded={open} aria-controls={open?"woodland-more":undefined} onClick={()=>setOpen(v=>!v)}><span aria-hidden="true">☰</span><small>{tr("More")}</small></button></nav></>;
}
export default Navbar;
