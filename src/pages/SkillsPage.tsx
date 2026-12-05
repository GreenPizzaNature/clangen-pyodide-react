import { useEffect, useState } from "react";
import { Link } from "react-router";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import { clangenRunner } from "../python/clangenRunner";
import { Cat } from "../python/types";

const skills=["hunting","combat","herbs","healing","tracking","stealth","agility","endurance","teaching","leadership","diplomacy","kit care"];
const roles=["all","leader","deputy","warrior","apprentice","medicine cat","medicine cat apprentice","mediator","mediator apprentice","elder","kitten","newborn"];
type Mode="learned"|"aptitude"|"mentor";
export default function SkillsPage(){
  const [cats,setCats]=useState<Cat[]>([]);
  const [skill,setSkill]=useState("hunting");
  const [role,setRole]=useState("all");
  const [mode,setMode]=useState<Mode>("learned");
  const [search,setSearch]=useState("");
  const [working,setWorking]=useState(false);
  const [specialists,setSpecialists]=useState(false);
  const [mentorRole,setMentorRole]=useState("apprentice");
  const [eligible,setEligible]=useState<string[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [mentorLoading,setMentorLoading]=useState(false);
  const [mentorError,setMentorError]=useState("");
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
  const rows=cats.flatMap(c=>{
    const s=c.specializedSkills?.find(x=>x.name===skill);
    const teaching=c.specializedSkills?.find(x=>x.name==="teaching")?.level??0;
    return s?[{cat:c,s,teaching,mentorScore:(s.level*.65+teaching*.35)}]:[];
  }).filter(x=>(role==="all"||x.cat.status===role)&&(!working||x.cat.canWork)&&(!specialists||x.s.specialty)&&x.cat.name.display.toLowerCase().includes(search.trim().toLowerCase())&&(mode!=="mentor"||eligible.includes(x.cat.ID)&&x.cat.canWork));
  rows.sort((a,b)=>((mode==="aptitude"?b.s.multiplier-a.s.multiplier:mode==="mentor"?b.mentorScore-a.mentorScore:b.s.level-a.s.level)||b.s.level-a.s.level||a.cat.name.display.localeCompare(b.cat.name.display)));
  const members=cats.filter(c=>c.specializedSkills?.length);
  return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/skills",label:"Skills"}]}>
    <h2>Clan skill rankings</h2>
    <p>Compare learned ability, natural talent and potential mentors. Only living Clan members appear.</p>
    {error&&<p role="alert">{error} <button onClick={refresh}>Retry</button></p>}
    {loading?<p>Loading skills…</p>:<>
      <details><summary>Top cat for every skill</summary><div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(140px,1fr))",gap:8,margin:"8px 0"}}>
        {skills.map(k=>{const best=members.flatMap(c=>{const s=c.specializedSkills?.find(x=>x.name===k);return s?[{c,s}]:[]}).sort((a,b)=>b.s.level-a.s.level)[0];return <div key={k} style={{border:"1px solid currentColor",borderRadius:6,padding:8}}><button className="link-button" onClick={()=>{setSkill(k);setMode("learned");setRole("all");setSearch("");setWorking(false);setSpecialists(false);}}>{k}</button><div>{best?<><Link to={`/cats/${best.c.ID}`}>{best.c.name.display}</Link> · {best.s.level}/100</>:"—"}</div></div>})}
      </div></details>
      <div style={{display:"flex",flexWrap:"wrap",gap:8,margin:"12px 0"}}>
        <label>Skill <select value={skill} onChange={e=>setSkill(e.target.value)}>{skills.map(s=><option key={s} value={s}>{s}</option>)}</select></label>
        <label>Rank by <select value={mode} onChange={e=>setMode(e.target.value as Mode)}><option value="learned">Learned skill</option><option value="aptitude">Natural aptitude</option><option value="mentor">Potential mentors</option></select></label>
        <label>Role <select value={role} onChange={e=>setRole(e.target.value)}>{roles.map(r=><option key={r}>{r}</option>)}</select></label>
        {mode==="mentor"&&<label>Apprentice role <select value={mentorRole} onChange={e=>setMentorRole(e.target.value)}>{["apprentice","medicine cat apprentice","mediator apprentice"].map(r=><option key={r}>{r}</option>)}</select></label>}
        <label>Find cat <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Name"/></label>
      </div>
      <div style={{display:"flex",flexWrap:"wrap",gap:12}}><label><input type="checkbox" checked={working} onChange={e=>setWorking(e.target.checked)}/> Able to work</label><label><input type="checkbox" checked={specialists} onChange={e=>setSpecialists(e.target.checked)}/> Specialists only</label></div>
      {mode==="mentor"&&<p>Mentor comparison: 65% selected skill and 35% teaching. Uses the game's role eligibility list and excludes cats unable to work. This is a comparison score, not a guarantee of assignment.</p>}
      {mentorError&&mode==="mentor"&&<p role="alert">{mentorError}</p>}
      {mode==="mentor"&&mentorLoading?<p>Loading mentors…</p>:<><p>{rows.length} cats · {skill}</p>
      {!rows.length&&<p>No matching cats.</p>}
      {rows.map((x,i)=><div key={x.cat.ID} style={{display:"flex",alignItems:"center",gap:10,padding:"10px 0",borderBottom:"1px solid currentColor"}}>
        <b>#{i+1}</b><Link to={`/cats/${x.cat.ID}`}><CatDisplay cat={x.cat} w="54px" h="54px"/></Link><div style={{flex:1,minWidth:0}}>
          <Link to={`/cats/${x.cat.ID}`}><b>{x.cat.name.display}</b></Link>
          <div>{x.cat.status} · {x.cat.moons} moons</div>
          <div>{x.s.level}/100 · {x.s.aptitude} ({x.s.multiplier}×){x.s.specialty?" · Specialty":""}</div>
          <progress value={x.s.level} max={100} aria-label={skill+" level"} style={{width:"100%"}}/>
          <small>{x.cat.canWork?"Able to work":"Unable to work"}{mode==="mentor"?` · Teaching ${x.teaching}/100 · Mentor score ${x.mentorScore.toFixed(1)}`:""}</small>
        </div>
      </div>)}</>}
    </>}
  </BasePage>;
}
