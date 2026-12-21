import {tr} from "../language";
import {useEffect,useState,useRef} from "react";
import {Link,useLocation} from "react-router";
import {clangenRunner} from "../python/clangenRunner";
import "../styles/woodland-navigation.css";
import CatDisplay from "../components/CatDisplay";
import type {Cat} from "../python/types";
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
 const [searchOpen,setSearchOpen]=useState(false);
 const [search,setSearch]=useState("");
 const [filter,setFilter]=useState("all");
 const [cats,setCats]=useState<Cat[]>([]);
 const [favorites,setFavorites]=useState<string[]>([]);
 const [recent,setRecent]=useState<string[]>([]);
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState("");
 useEffect(()=>{if(!searchOpen)return;let active=true;setLoading(true);setError("");try{setRecent(JSON.parse(localStorage.getItem("recent-cat-ids")||"[]"));}catch{setRecent([]);}Promise.all([clangenRunner.getCats(),clangenRunner.getFavorites()]).then(([c,f])=>{if(active){setCats(c);setFavorites(f);}}).catch(()=>{if(active)setError("Unable to load cats. Close and reopen search to retry.");}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[searchOpen]);
 const residence=(c:Cat)=>c.dead?(c.outside?"unknown":c.inDarkForest?"dark forest":"starclan"):c.outside||c.pendingRecruit||c.exiled?"outside":"living";
 const matches=cats.filter(c=>(filter==="all"||filter==="favorites"&&favorites.includes(c.ID)||filter==="recent"&&recent.includes(c.ID)||filter===residence(c))&&(c.name.display+" "+(c.careerRole??c.status)).toLowerCase().includes(search.trim().toLowerCase())).sort((a,b)=>filter==="recent"?recent.indexOf(a.ID)-recent.indexOf(b.ID):Number(favorites.includes(b.ID))-Number(favorites.includes(a.ID))||a.name.display.localeCompare(b.name.display));
 useEffect(()=>{if(!searchOpen)return;const key=(e:KeyboardEvent)=>{if(e.key==="Escape")setSearchOpen(false);};window.addEventListener("keydown",key);return()=>window.removeEventListener("keydown",key);},[searchOpen]);
 const trigger=useRef<HTMLButtonElement>(null);
 const close=useRef<HTMLButtonElement>(null);
 useEffect(()=>{if(localStorage.getItem("queueCatRefresh")){localStorage.removeItem("queueCatRefresh");clangenRunner.refreshCats();}},[]);
 useEffect(()=>{setOpen(false);setSearchOpen(false);},[location.key]);
 useEffect(()=>{if(!open)return;close.current?.focus();const onKey=(e:KeyboardEvent)=>{if(e.key==="Escape"){setOpen(false);trigger.current?.focus();}};window.addEventListener("keydown",onKey);return()=>window.removeEventListener("keydown",onKey);},[open]);
 const active=(path:string)=>{const [base,query]=path.split("?");return base==="/"?location.pathname==="/":query?location.pathname===base&&location.search==="?"+query:location.pathname===base||location.pathname.startsWith(base+"/");};
 return <>
 {searchOpen&&<><button className="woodland-scrim" aria-label="Close cat search" onClick={()=>setSearchOpen(false)}/><section className="woodland-more" aria-label="Find a cat"><header><h2>Find a cat</h2><button onClick={()=>setSearchOpen(false)}>Close ×</button></header><input autoFocus className="global-cat-input" aria-label="Search cats" placeholder="Name or role…" value={search} onChange={e=>setSearch(e.target.value)}/><div className="profile-tabs" role="group" aria-label="Cat search filters">{["all","living","starclan","dark forest","outside","unknown","favorites","recent"].map(f=><button key={f} aria-pressed={filter===f} onClick={()=>setFilter(f)}>{f}</button>)}</div>{loading?<p>Loading cats…</p>:error?<p role="alert">{error}</p>:<><p>{matches.length} matching cats{matches.length>60?" · showing first 60":""}</p>{matches.slice(0,60).map(c=><Link className="global-cat-result" key={c.ID} to={"/cats/"+c.ID} onClick={()=>setSearchOpen(false)}><CatDisplay cat={c} w="48px" h="48px"/><span><b>{c.name.display}{favorites.includes(c.ID)?" ★":""}</b><small>{c.careerRole??c.status} · {c.moons} moons · {residence(c)}</small></span>›</Link>)}</>}</section></>}

 {open&&<><button className="woodland-scrim" aria-label="Close menu" onClick={()=>{setOpen(false);trigger.current?.focus();}}/><section id="woodland-more" className="woodland-more" aria-label="More navigation"><header><h2>{tr("More")}</h2><button ref={close} onClick={()=>{setOpen(false);trigger.current?.focus();}}>× {tr("Close")}</button></header><button className="global-cat-input" onClick={()=>{setOpen(false);setSearchOpen(true);}}>⌕ Find any cat · Favorites · Recent</button>{groups.map(([label,items])=><section key={label}><h3>{tr(label)}</h3><div className="woodland-menu-grid">{items.map(([name,path])=><Link key={path} to={path} onClick={()=>setOpen(false)} aria-current={active(path)?"page":undefined}>{tr(name)}{active(path)?" ✓":""}</Link>)}</div></section>)}</section></>}
 <nav className="woodland-nav" aria-label="Main navigation">{primary.map(([icon,label,path])=><Link key={path} to={path} onClick={()=>setOpen(false)} aria-current={active(path)?"page":undefined}><span aria-hidden="true">{icon}</span><small>{tr(label)}</small></Link>)}<button ref={trigger} aria-expanded={open} aria-controls={open?"woodland-more":undefined} onClick={()=>setOpen(v=>!v)}><span aria-hidden="true">☰</span><small>{tr("More")}</small></button></nav></>;
}
export default Navbar;
