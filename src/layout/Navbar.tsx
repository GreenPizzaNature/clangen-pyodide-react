import {tr} from "../language";
import { useEffect } from "react";
import { Link, useLocation } from "react-router";
import { clangenRunner } from "../python/clangenRunner";
import { Menu, MenuButton, MenuItem, MenuItems } from "@headlessui/react";
const groups=[
 {label:"Clan",items:[["Cats","/cats"],["Family trees","/family-trees"],["Allegiances","/allegiances"],["Skills","/skills"],["Pending recruits","/cats?category=pending_recruits"]]},
 {label:"Duties",items:[["Patrol","/patrols"],["Training","/training"],["Mediate","/mediate"]]},
 {label:"Care",items:[["Nursery","/nursery"],["Medicine","/medicine"]]},
 {label:"Leadership",items:[["Leader's Den","/dens/leaders-den"],["Deputy & assignments","/deputy"],["The Elites","/elites"],["Warrior's Den","/dens/warriors-den"],["Justice & investigations","/justice"],["Clan politics","/politics"],["Warrior Code","/code"],["Other Clans","/other-clans"]]},
 {label:"Records",items:[["Clan history","/history"],["Population statistics","/statistics"]]},
];
function Navbar(){
 const location=useLocation();
 useEffect(()=>{if(localStorage.getItem("queueCatRefresh")){localStorage.removeItem("queueCatRefresh");clangenRunner.refreshCats();}},[]);
 const active=(path:string)=>{const [base,query]=path.split("?");return base==="/"?location.pathname==="/":query?location.pathname===base&&location.search==="?"+query:location.pathname===base||location.pathname.startsWith(base+"/");};
 return <nav className="navbar organized-nav" aria-label="Main navigation">
 <Link className="nav-item" aria-current={active("/")?"page":undefined} to="/">{tr("Home")}</Link>
 <Link className="nav-item" aria-current={active("/events")?"page":undefined} to="/events">{tr("Events")}</Link>
 {groups.map(g=><Menu key={g.label}><MenuButton className="nav-item" data-section-active={g.items.some(([,p])=>active(p))?"true":undefined}>{tr(g.label)} <span aria-hidden="true">▾</span></MenuButton><MenuItems anchor="bottom start" className="nav-sublist organized-sublist">{g.items.map(([label,path])=><MenuItem key={path}><Link to={path} aria-current={active(path)?"page":undefined}>{tr(label)}</Link></MenuItem>)}</MenuItems></Menu>)}
 <Link className="nav-item" aria-current={active("/settings")?"page":undefined} to="/settings">{tr("Settings")}</Link>
 </nav>;
}
export default Navbar;
