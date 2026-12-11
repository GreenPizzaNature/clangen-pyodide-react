import {tr} from "../language";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import { clangenRunner } from "../python/clangenRunner";
import { Cat } from "../python/types";

const groups=[{"label":"Hunting","skills":["hunting","tracking","fishing","stealth"]},{"label":"Combat","skills":["combat","defense","ambush","evasion"]},{"label":"Physical","skills":["agility","endurance","climbing","swimming"]},{"label":"Medicine","skills":["herbs","healing","diagnosis","emergency care","midwifery"]},{"label":"Leadership","skills":["leadership","teaching","organization","strategy"]},{"label":"Social","skills":["diplomacy","persuasion","emotional support","patience"]},{"label":"Survival & family","skills":["navigation","foraging","shelter building","parenting","kit protection"]}];
const roles=["all","leader","deputy","warrior","apprentice","medicine cat","medicine cat apprentice","mediator","mediator apprentice","elder","kitten","newborn"];
const specialistLevel=80;
const capital=(s:string)=>s.charAt(0).toUpperCase()+s.slice(1);
const format=(n:number)=>Number(n.toFixed(1)).toString();
type Mode="learned"|"mentor";
export default function SkillsPage(){
  const [view,setView]=useState("Overview");
  const [cats,setCats]=useState<Cat[]>([]);
  const [skill,setSkill]=useState("overall");
  const [role,setRole]=useState("all");
  const [mode,setMode]=useState<Mode>("learned");
  const [search,setSearch]=useState("");
  const [specialists,setSpecialists]=useState(false);
  const [mentorRole,setMentorRole]=useState("apprentice");
  const [eligible,setEligible]=useState<string[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [mentorLoading,setMentorLoading]=useState(false);
  const [mentorError,setMentorError]=useState("");
  const [limit,setLimit]=useState(10);
  function refresh(){
    setLoading(true);setError("");
    clangenRunner.getCats().then(c=>setCats(c.filter(x=>!x.dead&&!x.outside&&!x.exiled&&!x.pendingRecruit&&!x.prisonerClan))).catch(e=>{console.error(e);setError("Could not load skills. Try again.");}).finally(()=>setLoading(false));
  }
  useEffect(()=>{document.title="Clan Skills | ClanGen Simulator";refresh();},[]);
  useEffect(()=>{
    if(mode!=="mentor")return;
    let cancelled=false;
    setMentorLoading(true);setEligible([]);setMentorError("");
    clangenRunner.getPotentialMentors(mentorRole).then(c=>{if(!cancelled)setEligible(c.map(x=>x.ID));}).catch(e=>{console.error(e);if(!cancelled)setMentorError("Could not load eligible mentors.");}).finally(()=>{if(!cancelled)setMentorLoading(false);});
    return ()=>{cancelled=true;};
  },[mode,mentorRole]);
  useEffect(()=>setLimit(10),[skill,role,mode,search,specialists,mentorRole]);
  const rows=cats.flatMap(cat=>{
    const skills=(cat.specializedSkills??[]).filter(s=>s.level>0);
    if(!skills.length)return [];
    const selected=skills.find(x=>x.name===skill);
    if(skill!=="overall"&&!selected)return [];
    const overall=skills.reduce((sum,x)=>sum+x.level,0)/skills.length;
    const best=[...skills].sort((a,b)=>b.level-a.level)[0];
    const teaching=skills.find(x=>x.name==="teaching")?.level??0;
    const level=skill==="overall"?overall:selected!.level;
    const mastered=skills.filter(x=>x.level>=specialistLevel);
    const specialist=skill==="overall"?mastered.length>0:level>=specialistLevel;
    return [{cat,level,best,teaching,mastered,specialist,score:mode==="mentor"?level*.65+teaching*.35:level}];
  }).filter(x=>(role==="all"||x.cat.status===role)&&(!specialists||x.specialist)&&x.cat.name.display.toLowerCase().includes(search.trim().toLowerCase())&&(mode!=="mentor"||eligible.includes(x.cat.ID)&&x.cat.canWork));
  rows.sort((a,b)=>b.score-a.score||b.level-a.level||a.cat.name.display.localeCompare(b.cat.name.display));
  return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/skills",label:"Skills"}]}>
    <h2>{tr("Clan skills")}</h2>
    {error&&<p role="alert">{error} <button onClick={refresh}>{tr("Retry")}</button></p>}
    {loading?<p>{tr("Loading skills…")}</p>:<>
      <div style={{display:"flex",flexWrap:"wrap",gap:6,margin:"12px 0"}}>{["Overview","Specialists","Rankings"].map(v=><button key={v} className={view===v?"btn-primary":"btn-secondary"} onClick={()=>{setView(v);setSpecialists(v==="Specialists");setSkill("overall");setMode("learned");}}>{v}</button>)}</div>
      {view==="Overview"?<><div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8}}>{[["Cats",cats.length],["Skills",groups.reduce((n,g)=>n+g.skills.length,0)],["Specialists",cats.filter(c=>c.specializedSkills?.some(s=>s.level>=80)).length],["Mastered skills",cats.reduce((n,c)=>n+(c.specializedSkills||[]).filter(s=>s.level>=95).length,0)]] .map(([label,value])=><div key={label} style={{border:"1px solid currentColor",borderRadius:8,padding:10}}><small>{label}</small><h3 style={{margin:4}}>{value}</h3></div>)}</div><h3>{tr("Clan strengths")}</h3>{groups.map(g=>{const values=cats.flatMap(c=>(c.specializedSkills||[]).filter(s=>g.skills.includes(s.name)).map(s=>s.level));const avg=values.length?values.reduce((a,b)=>a+b,0)/values.length:0;return <details key={g.label} style={{padding:"8px 0",borderBottom:"1px solid currentColor"}}><summary>{g.label} · {format(avg)}/100</summary><progress max={100} value={avg} style={{width:"100%"}}/>{g.skills.map(k=>{const best=[...cats].sort((a,b)=>(b.specializedSkills?.find(s=>s.name===k)?.level||0)-(a.specializedSkills?.find(s=>s.name===k)?.level||0))[0];return <p key={k}>{capital(k)}: {best?<Link to={"/cats/"+best.ID}>{best.name.display} · {format(best.specializedSkills?.find(s=>s.name===k)?.level||0)}</Link>:"—"}</p>})}</details>})}</>:<>
      <div style={{display:"grid",gap:10,margin:"12px 0"}}>
        <label style={{display:"grid",gap:4}}>Skill category
          <select value={skill} onChange={e=>setSkill(e.target.value)} style={{width:"100%",minHeight:36}}>
            <option value="overall">{tr("Overall skills")}</option>
            {groups.map(g=><optgroup key={g.label} label={g.label}>{g.skills.map(k=><option key={k} value={k}>{capital(k)}</option>)}</optgroup>)}
          </select>
        </label>
        <details><summary>{tr("More filters")}</summary>
          <div style={{display:"grid",gap:10,padding:"8px 0"}}>
            <label>{tr("Rank by")}<select value={mode} onChange={e=>setMode(e.target.value as Mode)}><option value="learned">{tr("Learned skill")}</option><option value="mentor">{tr("Potential mentors")}</option></select></label>
            <label>{tr("Role")}<select value={role} onChange={e=>setRole(e.target.value)}>{roles.map(r=><option key={r} value={r}>{capital(r)}</option>)}</select></label>
            {mode==="mentor"&&<label>{tr("Apprentice role")}<select value={mentorRole} onChange={e=>setMentorRole(e.target.value)}>{["apprentice","medicine cat apprentice","mediator apprentice"].map(r=><option key={r} value={r}>{capital(r)}</option>)}</select></label>}
            <label>{tr("Find cat")}<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Name"/></label>
            <label><input type="checkbox" checked={specialists} onChange={e=>setSpecialists(e.target.checked)}/> Specialists only (80+)</label>
          </div>
        </details>
      </div>
      <h3>{mode==="mentor"?"Top mentors":skill==="overall"?"Top cats overall":"Top "+skill+" cats"}</h3>
      <p style={{fontSize:".85em",margin:"4px 0 12px"}}>{mode==="mentor"?"Mentor score: 65% selected ability, 35% teaching.":skill==="overall"?"Average of all learned skills.":"Learned skill out of 100."} Specialists have at least 80 in the relevant skill.</p>
      {mentorError&&mode==="mentor"&&<p role="alert">{mentorError}</p>}
      {mode==="mentor"&&mentorLoading?<p>{tr("Loading mentors…")}</p>:<>
        <div style={{fontSize:".85em",opacity:.8}}>Showing {Math.min(rows.length,limit)} of {rows.length} cats</div>
        {!rows.length&&<p>{tr("No matching cats.")}</p>}
        {rows.slice(0,limit).map((x,i)=><div key={x.cat.ID} style={{display:"flex",alignItems:"center",gap:8,padding:"10px 0",borderBottom:"1px solid currentColor"}}>
          <b style={{minWidth:"2ch",fontSize:".9em"}}>#{i+1}</b>
          <Link to={`/cats/${x.cat.ID}`}><CatDisplay cat={x.cat} w="48px" h="48px"/></Link>
          <div style={{flex:1,minWidth:0}}>
            <div style={{display:"flex",alignItems:"baseline",justifyContent:"space-between",gap:6,flexWrap:"wrap"}}>
              <Link to={`/cats/${x.cat.ID}`}><b>{x.cat.name.display}</b></Link><b>{format(x.score)}/100</b>
            </div>
            <div style={{fontSize:".8em",opacity:.85}}>{capital(x.cat.status)} · {x.cat.moons} moons</div>
            <progress value={x.score} max={100} aria-label="Skill ranking score" style={{width:"100%",height:10}}/>
            {skill==="overall"&&<div style={{fontSize:".8em"}}>Best: {capital(x.best.name)} {format(x.best.level)}</div>}
            <small>{x.level>=95?"Master":x.level>=80?"Specialist":x.level>=60?"Advanced":x.level>=40?"Competent":x.level>=20?"Learning":"Beginner"}</small>
            {x.specialist&&<div style={{fontSize:".8em",fontWeight:600}}>Specialist{skill==="overall"?": "+x.mastered.map(m=>capital(m.name)).join(", "):""}</div>}
            {mode==="mentor"&&<small>Skill {format(x.level)} · Teaching {format(x.teaching)}</small>}
          </div>
        </div>)}
        {rows.length>limit&&<button style={{marginTop:12}} onClick={()=>setLimit(n=>n+10)}>{tr("Show next 10")}</button>}
      </>}
      </>}
    </>}
  </BasePage>;
}
