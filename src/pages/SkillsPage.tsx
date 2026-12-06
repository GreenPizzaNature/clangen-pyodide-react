import { useEffect, useState } from "react";
import { Link } from "react-router";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import { clangenRunner } from "../python/clangenRunner";
import { Cat } from "../python/types";

const groups=[
  {label:"Warriors & apprentices",skills:["hunting","combat","tracking","stealth","agility","endurance"]},
  {label:"Medicine cats",skills:["herbs","healing"]},
  {label:"Leaders & deputies",skills:["leadership","teaching"]},
  {label:"Mediators",skills:["diplomacy"]},
  {label:"Nursery & elders",skills:["parenting","teaching"]},
];
const roles=["all","leader","deputy","warrior","apprentice","medicine cat","medicine cat apprentice","mediator","mediator apprentice","elder","kitten","newborn"];
const specialistLevel=80;
const capital=(s:string)=>s.charAt(0).toUpperCase()+s.slice(1);
const format=(n:number)=>Number(n.toFixed(1)).toString();
type Mode="learned"|"mentor";
export default function SkillsPage(){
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
    const skills=cat.specializedSkills??[];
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
    <h2>Clan skills</h2>
    {error&&<p role="alert">{error} <button onClick={refresh}>Retry</button></p>}
    {loading?<p>Loading skills…</p>:<>
      <div style={{display:"grid",gap:10,margin:"12px 0"}}>
        <label style={{display:"grid",gap:4}}>Skill category
          <select value={skill} onChange={e=>setSkill(e.target.value)} style={{width:"100%",minHeight:36}}>
            <option value="overall">Overall skills</option>
            {groups.map(g=><optgroup key={g.label} label={g.label}>{g.skills.map(k=><option key={k} value={k}>{capital(k)}</option>)}</optgroup>)}
          </select>
        </label>
        <details><summary>More filters</summary>
          <div style={{display:"grid",gap:10,padding:"8px 0"}}>
            <label>Rank by <select value={mode} onChange={e=>setMode(e.target.value as Mode)}><option value="learned">Learned skill</option><option value="mentor">Potential mentors</option></select></label>
            <label>Role <select value={role} onChange={e=>setRole(e.target.value)}>{roles.map(r=><option key={r} value={r}>{capital(r)}</option>)}</select></label>
            {mode==="mentor"&&<label>Apprentice role <select value={mentorRole} onChange={e=>setMentorRole(e.target.value)}>{["apprentice","medicine cat apprentice","mediator apprentice"].map(r=><option key={r} value={r}>{capital(r)}</option>)}</select></label>}
            <label>Find cat <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Name"/></label>
            <label><input type="checkbox" checked={specialists} onChange={e=>setSpecialists(e.target.checked)}/> Specialists only (80+)</label>
          </div>
        </details>
      </div>
      <h3>{mode==="mentor"?"Top mentors":skill==="overall"?"Top cats overall":"Top "+skill+" cats"}</h3>
      <p style={{fontSize:".85em",margin:"4px 0 12px"}}>{mode==="mentor"?"Mentor score: 65% selected ability, 35% teaching.":skill==="overall"?"Average of all 12 learned skills.":"Learned skill out of 100."} Specialists have at least 80 in the relevant skill.</p>
      {mentorError&&mode==="mentor"&&<p role="alert">{mentorError}</p>}
      {mode==="mentor"&&mentorLoading?<p>Loading mentors…</p>:<>
        <div style={{fontSize:".85em",opacity:.8}}>Showing {Math.min(rows.length,limit)} of {rows.length} cats</div>
        {!rows.length&&<p>No matching cats.</p>}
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
            {x.specialist&&<div style={{fontSize:".8em",fontWeight:600}}>Specialist{skill==="overall"?": "+x.mastered.map(m=>capital(m.name)).join(", "):""}</div>}
            {mode==="mentor"&&<small>Skill {format(x.level)} · Teaching {format(x.teaching)}</small>}
          </div>
        </div>)}
        {rows.length>limit&&<button style={{marginTop:12}} onClick={()=>setLimit(n=>n+10)}>Show next 10</button>}
      </>}
    </>}
  </BasePage>;
}
