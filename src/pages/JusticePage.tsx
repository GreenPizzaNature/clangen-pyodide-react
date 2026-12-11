import {tr} from "../language";
import {useEffect,useState} from "react";
import {Link} from "react-router";
import BasePage from "../layout/BasePage";
import {clangenRunner} from "../python/clangenRunner";
import type {JusticeData} from "../python/justiceTypes";
const stages=["Stable","Dissatisfaction","Open opposition","Division","Resistance","Ultimatum","Leadership crisis"];
export default function JusticePage({view}:{view:"justice"|"politics"|"code"}){
 const [data,setData]=useState<JusticeData>();const [error,setError]=useState("");const [busy,setBusy]=useState(false);
 const [filter,setFilter]=useState("all");
 async function refresh(){try{setData(await clangenRunner.getJustice());setError("");}catch(e){setError(String(e));}}
 useEffect(()=>{void refresh();},[view]);
 async function action(fn:()=>Promise<void>){setBusy(true);try{await fn();await refresh();}catch(e){setError(String(e));}finally{setBusy(false);}}
 const title=view==="justice"?"Justice & investigations":view==="politics"?"Clan politics":"Warrior Code";
 return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/"+view,label:title}]}><h2>{title}</h2>
 {error&&<p role="alert">{error}<button onClick={refresh}>{tr("Retry")}</button></p>}
 {!data?<p>{tr("Loading…")}</p>:<>
 {view==="justice"&&<><label>{tr("Justice mode")}<select disabled={busy} value={data.mode} onChange={e=>{const value=e.target.value;void action(()=>clangenRunner.setJusticeMode(value));}}><option value="automatic">{tr("Automatic")}</option><option value="hybrid">{tr("Semi-automatic")}</option><option value="manual">{tr("Player-controlled")}</option></select></label><p>Secret and private cases are player knowledge only. Public cases influence Clan reputation. Judges weigh evidence, personality, relationships, loyalty and remorse. Clanmates can disagree with a verdict and build political opposition.</p>
 <label>{tr("Filter")}<select value={filter} onChange={e=>setFilter(e.target.value)}>{["all","secret","private","public","awaiting decision","sentenced","completed"].map(x=><option key={x}>{x}</option>)}</select></label>
 {data.cases.filter(c=>filter==="all"||c.visibility===filter||c.status===filter).slice().reverse().map(c=><details className="manage-section" key={c.id}><summary>{c.actorName} — {c.offense} · {c.visibility} · {c.status}</summary><p>Moon {c.moon} · Severity {c.severity}/4 · Evidence {c.evidence}/100</p><p><Link to={`/cats/${c.actor}`}>{c.actorName}</Link>{c.victim&&<> · Affected cat: <Link to={`/cats/${c.victim}`}>{c.victimName}</Link></>}</p><p>Player knowledge: {c.guilty?"Actual violation":"False accusation"} · Remorse: {c.remorse}</p>{c.reviewNote&&<p>{c.reviewNote}</p>}{c.rankAtOffense&&<p>Rank at incident: {c.rankAtOffense}</p>}<p>Punishment: {c.punishment||"None"}{c.until!=null&&" · ends moon "+c.until}</p>{c.previousSentences?.map((p,i)=><p key={i}>Previous verdict: {p.punishment||"None"} · reopened moon {p.reviewMoon} after Clan objections.</p>)}{c.murderGrudges&&<details><summary>{tr("Lasting murder grievances")}</summary>{Object.entries(c.murderGrudges).map(([id,g])=><p key={id}><Link to={`/cats/${id}`}>{data.politics.members.find(m=>m.cat.id===id)?.cat.name??"View cat"}</Link> · resentment {g.anger}/100{g.family?" · family or former mate":g.bond>=60?" · close bond":""}</p>)}</details>}{!!c.reactions?.length&&<details><summary>Clan reactions ({c.reactions.filter(r=>r.stance!=="accepts verdict").length} disagree)</summary>{c.reactions.map(r=><p key={r.cat.id}><Link to={`/cats/${r.cat.id}`}>{r.cat.name}</Link> · {r.stance}{r.anger>0&&` · disagreement ${r.anger}/100`}</p>)}</details>}{c.status==="awaiting decision"&&<div className="manage-actions">{(c.options||[]).map(x=><button key={x} disabled={busy} onClick={()=>void action(()=>clangenRunner.decideJustice(c.id,x))}>{x}</button>)}</div>}</details>)}
 {!data.cases.length&&<p>{tr("No recorded violations.")}</p>}</>}
 {view==="politics"&&<><h3>{data.politics.leader?.name||"No leader"}</h3><p>Approval: {data.politics.approval??"Unknown"}% · {stages[data.politics.stage]} · {data.politics.oppositionMoons} moons of opposition</p>{["supporter","neutral","opposition"].map(stance=><details className="manage-section" key={stance}><summary>{stance} ({data.politics.members.filter(x=>x.stance===stance).length})</summary>{data.politics.members.filter(x=>x.stance===stance).map(x=><p key={x.cat.id}><Link to={`/cats/${x.cat.id}`}>{x.cat.name}</Link> · {x.cat.role} · approval {x.approval}/100 {x.grievance?` · murder resentment ${x.grievance}/100`:""} <progress max={100} value={x.approval}/></p>)}</details>)}<p>Beliefs, loyalty, relationships and known misconduct affect approval. Rebellion requires sustained opposition.</p></>}
 {view==="code"&&data.code.map(c=><details className="manage-section" key={c.offense}><summary>{c.offense} · {["","Minor","Moderate","Serious","Severe"][c.severity]}</summary><p>Clan conduct rule: {c.offense} is a recognized violation.</p></details>)}
 </>}</BasePage>;
}
