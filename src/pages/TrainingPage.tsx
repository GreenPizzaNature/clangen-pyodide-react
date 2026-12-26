import CatDisplay from "../components/CatDisplay";
import type {Cat} from "../python/types";
import {tr} from "../language";
import {useEffect,useRef,useState} from "react";
import {Link} from "react-router";
import BasePage from "../layout/BasePage";
import {clangenRunner} from "../python/clangenRunner";
import type {TrainingRow,TrainingHistory} from "../python/trainingTypes";
const roles=[["nursery apprentice","Nursery apprentices"],["apprentice","Warrior apprentices"],["medicine cat apprentice","Medicine cat apprentices"],["mediator apprentice","Mediator apprentices"]];
export default function TrainingPage(){
 const [cats,setCats]=useState<Record<string,Cat>>({});
 const sprite=(id:string)=><CatDisplay cat={cats[id]} fuzzy w="48px" h="48px"/>;
 const [mentors,setMentors]=useState<Awaited<ReturnType<typeof clangenRunner.getMentorship>>>([]);
 const [freeOnly,setFreeOnly]=useState(false);
 const [section,setSection]=useState(()=>{try{return localStorage.getItem("training-section")||"overview";}catch{return "overview";}});
 const [roleFilter,setRoleFilter]=useState("");
 useEffect(()=>{try{localStorage.setItem("training-section",section);}catch{}},[section]);
 const [search,setSearch]=useState("");
 const [aptitude,setAptitude]=useState("");
 const tiers=["Needs extra practice","Slow learner","Average learner","Quick learner","Exceptional"];
 const matches=(c:TrainingRow)=>c.name.toLowerCase().includes(search.trim().toLowerCase())&&(!aptitude||c.learning===aptitude)&&(!roleFilter||(cats[c.id]?.careerRole==="nursery apprentice"?"nursery apprentice":c.role)===roleFilter);
 const priority=(a:TrainingRow,b:TrainingRow)=>Number(!!a.mentorID)-Number(!!b.mentorID)||b.age-a.age||tiers.indexOf(a.learning||"")-tiers.indexOf(b.learning||"");
 const [mentorChoices,setMentorChoices]=useState<Record<string,string>>({});
 const [rows,setRows]=useState<TrainingRow[]>([]);
 const [history,setHistory]=useState<TrainingHistory[]>([]);
 const [busy,setBusy]=useState(false);
 const actionLock=useRef(false);
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState("");
 const [results,setResults]=useState<string[]>([]);
 const [choices,setChoices]=useState<Record<string,string>>({});
 async function refresh(){const data=await clangenRunner.getTraining();setRows(data.rows);setHistory(data.history);setMentors(await clangenRunner.getMentorship());const list=await clangenRunner.getCats();setCats(Object.fromEntries(list.map(c=>[c.ID,c])));}
 useEffect(()=>{document.title="Training | ClanGen Simulator";refresh().then(()=>{}).catch(e=>setError(String(e))).finally(()=>setLoading(false));},[]);
 async function run(action:()=>Promise<string|string[]>){if(actionLock.current)return;actionLock.current=true;setBusy(true);setError("");try{const out=await action();setResults(typeof out==="string"?[out]:out);await refresh();}catch(e){setError(String(e));try{await refresh();}catch{}}finally{actionLock.current=false;setBusy(false);}}
 const unassigned=rows.filter(c=>!c.mentorID&&!c.passed);
 const ready=rows.filter(c=>!c.assessmentReason&&!c.passed);
 const waiting=rows.filter(c=>c.passed);
 const needsLessons=rows.filter(c=>!c.skillsMet&&!c.passed).sort(priority);
 const fieldReady=rows.filter(c=>c.skillsMet&&!c.passed&&!!c.assessmentReason);
 const available=needsLessons.filter(c=>!c.trainingReason);
 const selectedLesson=(c:TrainingRow)=>c.lessons.includes(choices[c.id])?choices[c.id]:c.lessons[0];
 return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/training",label:"Training"}]}>
 <h2>{tr("Apprentice training")}</h2><details className="manage-section"><summary>Training &amp; graduation rules</summary><p>One lesson or patrol per cat each moon. Once standard skill targets are met, apprentices leave the lesson queue to gain experience through their normal duties. Endurance is not a required classroom skill. Graduation requires a formal assessment. Generations mode targets six moons of training on average, with four to eight moons depending on aptitude and a minimum graduation age of six moons. Other modes use standard assessments at 12 moons, with exceptional early graduates from eight moons. Individual eligibility is shown below.</p></details>
 {error&&<p role="alert">{error} <button disabled={busy} onClick={()=>run(async()=>{await refresh();return [];})}>Refresh</button></p>}
 {loading?<p>Loading apprentices…</p>:<>
 <div className="manage-actions"><button disabled={busy||!available.length} onClick={()=>run(()=>clangenRunner.trainAllApprentices())}>Train all available ({available.length})</button><button disabled={busy||!ready.length} onClick={()=>run(async()=>{const results:string[]=[];for(const c of ready){try{results.push(await clangenRunner.assessApprentice(c.id));}catch(e){results.push(`${c.name}: ${String(e)}`);}}return results;})}>Assess all eligible ({ready.length})</button></div><small>Bulk actions include all eligible apprentices, regardless of filters.</small>
 <div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8,margin:"12px 0"}}>{[["overview","Overview",rows.length],["lessons","Lessons",needsLessons.length],["assess","Assessments",ready.length],["mentors","Mentorship management",rows.filter(c=>!c.mentorID).length],["history","Assessment history",history.length]].map(([key,label,count])=><button key={key} aria-pressed={section===key} style={{padding:12,border:section===key?"2px solid currentColor":"1px solid currentColor",opacity:section===key?1:.8,borderRadius:10}} onClick={()=>setSection(String(key))}>{tr(String(label))} · {count}</button>)}</div><input style={{width:"100%",boxSizing:"border-box",marginBottom:12,fontSize:16,minHeight:44}} placeholder={tr("Search by name...")} value={search} onChange={e=>setSearch(e.target.value)}/>
 <label>Career <select value={roleFilter} onChange={e=>setRoleFilter(e.target.value)}><option value="">All careers</option>{roles.map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
 <details className="manage-section"><summary>Learning aptitude filters {aptitude&&"· "+aptitude}</summary><div style={{display:"flex",flexWrap:"wrap",gap:6,marginBottom:12}}>{["",...tiers].map(t=><button key={t} aria-pressed={aptitude===t} onClick={()=>setAptitude(t)}>{tr(t||"All learners")} ({rows.filter(c=>!t||c.learning===t).length})</button>)}</div></details>
 {section==="overview"&&<><h3>Needs attention</h3>{[["Ready for assessment",ready,"assess"],["Needs a mentor",unassigned,"mentors"],["Available for lessons",available,"lessons"],["Awaiting ceremony",waiting,"assess"],["Field experience / waiting",fieldReady,"lessons"]].map(([label,list,target])=>{const group=(list as TrainingRow[]).filter(matches);return <details className="manage-section" key={String(label)} open={group.length>0&&(target==="assess"||target==="mentors")}><summary>{String(label)} ({group.length})</summary>{group.map(c=><div className="training-overview-row" key={c.id}>{sprite(c.id)}<div><Link to={`/cats/${c.id}`}><b>{c.name}</b></Link><small>{c.age} moons · {cats[c.id]?.careerRole??c.role} · {c.learning||"Unknown aptitude"}</small><small>{c.requirements.filter(s=>s.level>=s.required).length}/{c.requirements.length} skills met · {c.mentor||"No mentor"}</small></div></div>)}<button onClick={()=>setSection(String(target))}>Open {String(target)==="assess"?"assessments":String(target)}</button></details>;})}</>}
 {section==="mentors"&&<details className="manage-section" open><summary>{tr("Mentorship management")}</summary>
 <h3>Assign mentors</h3>
 <p>Unassigned apprentices appear first. Mentors are ranked by teaching skill first, then by lighter workload.</p>
 <label><input type="checkbox" checked={freeOnly} onChange={e=>setFreeOnly(e.target.checked)}/> Show only mentors without other apprentices</label>
 <p>{rows.filter(c=>!c.mentorID).length} unassigned · {rows.filter(c=>!!c.mentorID).length} assigned</p>
 {rows.filter(matches).sort((a,b)=>Number(!!a.mentorID)-Number(!!b.mentorID)||a.name.localeCompare(b.name)).map(c=>{
 const load=(id:string)=>rows.filter(a=>a.mentorID===id&&a.id!==c.id);
 const options=mentors.filter(m=>m.eligible&&(c.role==="apprentice"?["warrior","leader","deputy"].includes(m.role):m.role===c.role.replace(" apprentice",""))&&(!freeOnly||load(m.id).length===0)).sort((a,b)=>b.skill-a.skill||load(a.id).length-load(b.id).length||a.name.localeCompare(b.name));
 const selected=options.find(m=>m.id===(mentorChoices[c.id]??c.mentorID))?.id||"";
 const recommended=options[0];
 return <div key={c.id} style={{margin:"12px 0",padding:"10px",border:"1px solid currentColor",borderRadius:8}}>
 <span style={{display:"inline-flex",alignItems:"center",gap:8}}>{sprite(c.id)}<b><Link to={`/cats/${c.id}`}>{c.name}</Link></b></span> · {c.age} moons · {cats[c.id]?.careerRole??c.role} · {tr(c.learning||"Unknown aptitude")}
 <p>Current mentor: {c.mentorID?<Link to={`/cats/${c.mentorID}`}>{c.mentor}</Link>:<strong>{tr("Unassigned")}</strong>}</p>
 <div style={{display:"flex",flexWrap:"wrap",gap:8}}><select style={{maxWidth:"100%",minWidth:0}} aria-label={`Mentor for ${c.name}`} value={selected} onChange={e=>setMentorChoices(old=>({...old,[c.id]:e.target.value}))}><option value="">Choose mentor</option>{options.map((m,i)=><option key={m.id} value={m.id}>{i===0?"★ Best available · ":""}{m.name} · {load(m.id).length?load(m.id).length+" other apprentice(s)":"Free"} · Skill {Math.round(m.skill)}{m.id===c.mentorID?" · Current":""}</option>)}</select>
 <button disabled={busy||!selected||selected===c.mentorID} onClick={()=>run(()=>clangenRunner.assignTrainingMentor(c.id,selected))}>Assign</button>
 {!c.mentorID&&recommended&&<button disabled={busy} onClick={()=>run(()=>clangenRunner.assignTrainingMentor(c.id,recommended.id))}>Assign recommended: {recommended.name}</button>}</div>
 {selected&&load(selected).length>0&&<p>Already mentoring: {load(selected).map(a=>a.name).join(", ")}</p>}
 {!options.length&&<p>No eligible mentors match this filter.</p>}
 </div>;})}
 <details className="manage-section"><summary>Mentor records ({mentors.length})</summary>{[...mentors].sort((a,b)=>Number(b.eligible)-Number(a.eligible)||b.skill-a.skill||a.name.localeCompare(b.name)).map(m=><details key={m.id}><summary><span style={{display:"inline-flex",alignItems:"center",gap:8}}>{sprite(m.id)}{m.name}</span> · Mentoring {Math.round(m.skill)}/100 {m.blocked?"· Blacklisted":""}</summary><p>Current apprentices: {rows.filter(c=>c.mentorID===m.id).map(c=>c.name).join(", ")||"None"}</p><p>{m.sessions} lessons · {m.successful} successful · {m.reassigned} reassignments · {m.graduates} former apprentices graduated</p><button disabled={busy} onClick={()=>run(()=>clangenRunner.setMentorBlacklist(m.id,!m.blocked))}>{m.blocked?"Reinstate":"Blacklist"}</button>{m.history.map((h,i)=><p key={i}>Moon {h.moon}: {h.text}</p>)}</details>)}</details></details>}
 <div className="manage-summary" style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8}}><div>Need lessons<strong>{needsLessons.length}</strong></div><div>Field experience<strong>{fieldReady.length}</strong></div><div>Eligible for assessment<strong>{ready.length}</strong></div><div>Awaiting ceremony<strong>{waiting.length}</strong></div></div>

 {results.length>0&&<details open><summary>Latest results ({results.length})</summary>{results.map((r,i)=><p key={i}>{r}</p>)}</details>}
 {section==="assess"&&<details className="manage-section" open><summary>Promotion assessments ({ready.length})</summary>{ready.filter(matches).map(c=><div key={c.id} style={{padding:"10px 0",borderBottom:"1px solid currentColor"}}><span style={{display:"inline-flex",alignItems:"center",gap:8}}>{sprite(c.id)}<b><Link to={`/cats/${c.id}`}>{c.name}</Link></b></span> · {c.age} moons · {tr(c.learning||"Unknown aptitude")} {c.review&&"· supported review"} <div>{c.requirements.map(s=><p key={s.name}><small>{s.name}: {s.level}/{s.required} · {s.level>=s.required?"Met":"Below target"}</small></p>)}</div><button disabled={busy} onClick={()=>run(()=>clangenRunner.assessApprentice(c.id))}>Conduct assessment</button></div>)}{!ready.length&&<p>No eligible apprentices right now.</p>}</details>}
 {section==="lessons"&&<><p>Completed lesson requirements? Apprentices move out of the lesson queue automatically.</p>
 {roles.map(([role,label])=>{const group=needsLessons.filter(c=>(cats[c.id]?.careerRole==="nursery apprentice"?"nursery apprentice":c.role)===role&&matches(c));return <details className="manage-section" key={role} open={group.length>0}><summary>{tr(label)} ({group.length})</summary>{group.map(c=><div key={c.id} style={{border:"1px solid currentColor",borderRadius:12,padding:14,margin:"10px 0",background:"rgba(128,128,128,.07)"}}>
 <div style={{display:"flex",alignItems:"center",gap:10}}>{sprite(c.id)}<div><h3 style={{margin:0}}><Link to={`/cats/${c.id}`}>{c.name}</Link></h3><small>{c.requirements.filter(s=>s.level>=s.required).length}/{c.requirements.length} skills completed</small></div></div>
 <p>{c.age} moons · <strong>{tr(c.learning||"Unknown aptitude")}</strong> · Mentor: {c.mentorID?<Link to={`/cats/${c.mentorID}`}>{c.mentor}</Link>:"Unassigned"}</p>
 <p>Experience: {c.experience} {c.experienceReady?"(met)":"(needs practice)"}</p>
 <details><summary>Skill breakdown</summary>{c.requirements.map(s=><div key={s.name}><div style={{display:"flex",justifyContent:"space-between"}}><span>{tr(s.name)}</span><span>{s.level}/{s.required} · {s.level>=s.required?"Met":"Training"}</span></div><progress value={Math.min(s.level,s.required)} max={s.required} style={{width:"100%",height:12,accentColor:"#9b925f"}}/></div>)}</details>
 <label>Focused lesson <select value={selectedLesson(c)} onChange={e=>setChoices(old=>({...old,[c.id]:e.target.value}))}>{c.lessons.map(l=><option key={l}>{l}</option>)}</select></label>
 <button disabled={busy||!!c.trainingReason} onClick={()=>run(()=>clangenRunner.trainApprentice(c.id,selectedLesson(c)))}>Train with mentor</button>
 {c.trainingReason&&<p><small>{c.trainingReason}</small></p>}
 <p><b>{c.passed?"Awaiting ceremony":c.review?"Extended apprenticeship review":c.assessmentReason||"Eligible for promotion assessment"}</b></p>
 </div>)}</details>;})}
 <details className="manage-section"><summary>Field experience / waiting for assessment ({fieldReady.length})</summary>{fieldReady.filter(matches).map(c=><p key={c.id}><Link to={`/cats/${c.id}`}>{c.name}</Link> · {c.age} moons · {tr(c.learning||"Unknown aptitude")} · {c.assessmentReason}{c.role!=="mediator apprentice"&&<> · <Link to="/patrols">{tr("Patrols")}</Link></>}</p>)}{!fieldReady.length&&<p>No apprentices waiting.</p>}</details></>}
 {section==="assess"&&<details className="manage-section" open><summary>Awaiting graduation ({waiting.length})</summary>{waiting.filter(matches).map(c=><p key={c.id}><Link to={`/cats/${c.id}`}>{c.name}</Link> · passed assessment; ceremony may occur next moon.</p>)}</details>}
 {section==="history"&&<details className="manage-section" open><summary>Assessment history ({history.length})</summary>{history.filter(h=>(h.catName||"").toLowerCase().includes(search.trim().toLowerCase())).map((h,i)=><p key={i}>Moon {h.moon} · <Link to={`/cats/${h.catID}`}>{h.catName}</Link> ({h.age} moons): {h.result} · Assessor: {h.assessor}</p>)}</details>}
 </>}
 </BasePage>;
}
