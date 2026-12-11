import {tr} from "../language";
import {useEffect,useState} from "react";
import {Link} from "react-router";
import BasePage from "../layout/BasePage";
import {clangenRunner} from "../python/clangenRunner";
import type {TrainingRow,TrainingHistory} from "../python/trainingTypes";
const roles=[["apprentice","Warrior apprentices"],["medicine cat apprentice","Medicine cat apprentices"],["mediator apprentice","Mediator apprentices"]];
export default function TrainingPage(){
 const [mentors,setMentors]=useState<Awaited<ReturnType<typeof clangenRunner.getMentorship>>>([]);
 const [freeOnly,setFreeOnly]=useState(false);
 const [mentorChoices,setMentorChoices]=useState<Record<string,string>>({});
 const [rows,setRows]=useState<TrainingRow[]>([]);
 const [history,setHistory]=useState<TrainingHistory[]>([]);
 const [busy,setBusy]=useState(false);
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState("");
 const [results,setResults]=useState<string[]>([]);
 const [choices,setChoices]=useState<Record<string,string>>({});
 async function refresh(){const data=await clangenRunner.getTraining();setRows(data.rows);setHistory(data.history);setMentors(await clangenRunner.getMentorship());}
 useEffect(()=>{document.title="Training | ClanGen Simulator";refresh().catch(e=>setError(String(e))).finally(()=>setLoading(false));},[]);
 async function run(action:()=>Promise<string|string[]>){if(busy)return;setBusy(true);setError("");try{const out=await action();setResults(typeof out==="string"?[out]:out);await refresh();}catch(e){setError(String(e));try{await refresh();}catch{}}finally{setBusy(false);}}
 const ready=rows.filter(c=>!c.assessmentReason);
 const waiting=rows.filter(c=>c.passed);
 const needsLessons=rows.filter(c=>!c.skillsMet&&!c.passed);
 const fieldReady=rows.filter(c=>c.skillsMet&&!c.passed&&!!c.assessmentReason);
 const available=needsLessons.filter(c=>!c.trainingReason);
 const selectedLesson=(c:TrainingRow)=>c.lessons.includes(choices[c.id])?choices[c.id]:c.lessons[0];
 return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/training",label:"Training"}]}>
 <h2>Training</h2><details className="manage-section"><summary>Training &amp; graduation rules</summary><p>One lesson or patrol per cat each moon. Once standard skill targets are met, apprentices leave the lesson queue to gain experience through their normal duties. Endurance is not a required classroom skill. Early assessments still require higher skill levels. Graduation requires a formal assessment and a minimum age of 10 moons. Standard assessments start at 12 moons. Only exceptional learners may qualify at 10 moons; quick or exceptional learners at 11 moons. Early assessments require substantially higher skills. The target is graduation around 12 moons; supported reviews begin at 16 moons.</p></details>
 {error&&<p role="alert">{error} <button disabled={busy} onClick={()=>run(async()=>{await refresh();return [];})}>Refresh</button></p>}
 {loading?<p>Loading apprentices…</p>:<>
 <details className="manage-section" open={rows.some(c=>!c.mentorID||c.age===6)}><summary>{tr("Mentorship management")}</summary>
 <h3>Assign mentors</h3>
 <p>Unassigned apprentices appear first. Mentors without apprentices are listed first, then by mentoring skill.</p>
 <label><input type="checkbox" checked={freeOnly} onChange={e=>setFreeOnly(e.target.checked)}/> Show only mentors without other apprentices</label>
 <p>{rows.filter(c=>!c.mentorID).length} unassigned · {rows.filter(c=>!!c.mentorID).length} assigned</p>
 {[...rows].sort((a,b)=>Number(!!a.mentorID)-Number(!!b.mentorID)||a.name.localeCompare(b.name)).map(c=>{
 const load=(id:string)=>rows.filter(a=>a.mentorID===id&&a.id!==c.id);
 const options=mentors.filter(m=>m.eligible&&(c.role==="apprentice"?["warrior","leader","deputy"].includes(m.role):m.role===c.role.replace(" apprentice",""))&&(!freeOnly||load(m.id).length===0)).sort((a,b)=>load(a.id).length-load(b.id).length||b.skill-a.skill||a.name.localeCompare(b.name));
 const selected=options.find(m=>m.id===mentorChoices[c.id])?.id||"";
 const recommended=options.find(m=>m.id!==c.mentorID);
 return <div key={c.id} style={{margin:"12px 0",padding:"10px",border:"1px solid currentColor",borderRadius:8}}>
 <b><Link to={`/cats/${c.id}`}>{c.name}</Link></b> · {c.age} moons · {c.role}
 <p>Current mentor: {c.mentorID?<Link to={`/cats/${c.mentorID}`}>{c.mentor}</Link>:<strong>{tr("Unassigned")}</strong>}</p>
 <div style={{display:"flex",flexWrap:"wrap",gap:8}}><select style={{maxWidth:"100%",minWidth:0}} aria-label={`Mentor for ${c.name}`} value={selected} onChange={e=>setMentorChoices(old=>({...old,[c.id]:e.target.value}))}><option value="">Choose mentor</option>{options.map(m=><option key={m.id} value={m.id}>{m.name} · {load(m.id).length?load(m.id).length+" other apprentice(s)":"Free"} · Skill {Math.round(m.skill)}{m.id===c.mentorID?" · Current":""}</option>)}</select>
 <button disabled={busy||!selected||selected===c.mentorID} onClick={()=>run(()=>clangenRunner.assignTrainingMentor(c.id,selected))}>Assign</button>
 {!c.mentorID&&recommended&&<button disabled={busy} onClick={()=>run(()=>clangenRunner.assignTrainingMentor(c.id,recommended.id))}>Assign recommended: {recommended.name}</button>}</div>
 {selected&&load(selected).length>0&&<p>Already mentoring: {load(selected).map(a=>a.name).join(", ")}</p>}
 {!options.length&&<p>No eligible mentors match this filter.</p>}
 </div>;})}
 <h3>Mentor records</h3>{mentors.map(m=><details key={m.id}><summary>{m.name} · Mentoring {Math.round(m.skill)}/100 {m.blocked?"· Blacklisted":""}</summary><p>Current apprentices: {rows.filter(c=>c.mentorID===m.id).map(c=>c.name).join(", ")||"None"}</p><p>{m.sessions} lessons · {m.successful} successful · {m.reassigned} reassignments · {m.graduates} former apprentices graduated</p><button disabled={busy} onClick={()=>run(()=>clangenRunner.setMentorBlacklist(m.id,!m.blocked))}>{m.blocked?"Reinstate":"Blacklist"}</button>{m.history.map((h,i)=><p key={i}>Moon {h.moon}: {h.text}</p>)}</details>)}</details>
 <div className="manage-summary"><div>Need lessons<strong>{needsLessons.length}</strong></div><div>Field experience<strong>{fieldReady.length}</strong></div><div>Eligible for assessment<strong>{ready.length}</strong></div><div>Awaiting ceremony<strong>{waiting.length}</strong></div></div>
 <button disabled={busy||!available.length} onClick={()=>run(()=>clangenRunner.trainAllApprentices())}>Train all who need lessons ({available.length})</button>
 {results.length>0&&<details open><summary>Latest results ({results.length})</summary>{results.map((r,i)=><p key={i}>{r}</p>)}</details>}
 <details className="manage-section" open><summary>Promotion assessments ({ready.length})</summary>{ready.map(c=><div key={c.id} style={{padding:"10px 0",borderBottom:"1px solid currentColor"}}><b>{c.name}</b> · {c.age} moons {c.review&&"· supported review"} <button disabled={busy} onClick={()=>run(()=>clangenRunner.assessApprentice(c.id))}>Conduct assessment</button></div>)}{!ready.length&&<p>No eligible apprentices right now.</p>}</details>
 <p>Completed lesson requirements? Apprentices move out of the lesson queue automatically.</p>
 {roles.map(([role,label])=>{const group=needsLessons.filter(c=>c.role===role);return <details className="manage-section" key={role}><summary>{label} ({group.length})</summary>{group.map(c=><div key={c.id} style={{border:"1px solid currentColor",borderRadius:8,padding:10,margin:"10px 0"}}>
 <h3 style={{margin:0}}><Link to={`/cats/${c.id}`}>{c.name}</Link></h3>
 <p>{c.age} moons · Mentor: {c.mentorID?<Link to={`/cats/${c.mentorID}`}>{c.mentor}</Link>:"Unassigned"}</p>
 <p>Experience: {c.experience} {c.experienceReady?"(met)":"(needs practice)"}</p>
 {c.requirements.map(s=><div key={s.name}><div style={{display:"flex",justifyContent:"space-between"}}><span>{s.name}</span><span>{s.level}/{s.required} · {s.level>=s.required?"Met":"Training"}</span></div><progress value={Math.min(s.level,s.required)} max={s.required} style={{width:"100%"}}/></div>)}
 <label>Focused lesson <select value={selectedLesson(c)} onChange={e=>setChoices(old=>({...old,[c.id]:e.target.value}))}>{c.lessons.map(l=><option key={l}>{l}</option>)}</select></label>
 <button disabled={busy||!!c.trainingReason} onClick={()=>run(()=>clangenRunner.trainApprentice(c.id,selectedLesson(c)))}>Train with mentor</button>
 {c.trainingReason&&<p><small>{c.trainingReason}</small></p>}
 <p><b>{c.passed?"Awaiting ceremony":c.review?"Extended apprenticeship review":c.assessmentReason||"Eligible for promotion assessment"}</b></p>
 </div>)}</details>;})}
 <details className="manage-section"><summary>Field experience / waiting for assessment ({fieldReady.length})</summary>{fieldReady.map(c=><p key={c.id}><Link to={`/cats/${c.id}`}>{c.name}</Link> · {c.age} moons · {c.assessmentReason}{c.role!=="mediator apprentice"&&<> · <Link to="/patrols">{tr("Patrols")}</Link></>}</p>)}{!fieldReady.length&&<p>No apprentices waiting.</p>}</details>
 <details className="manage-section"><summary>Awaiting graduation ({waiting.length})</summary>{waiting.map(c=><p key={c.id}>{c.name} · passed assessment; ceremony may occur next moon.</p>)}</details>
 <details className="manage-section"><summary>Assessment history ({history.length})</summary>{history.map((h,i)=><p key={i}>Moon {h.moon} · <Link to={`/cats/${h.catID}`}>{h.catName}</Link> ({h.age} moons): {h.result} · Assessor: {h.assessor}</p>)}</details>
 </>}
 </BasePage>;
}
