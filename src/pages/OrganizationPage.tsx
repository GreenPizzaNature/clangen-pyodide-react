import {useEffect,useState} from "react";
import {Link} from "react-router";
import BasePage from "../layout/BasePage";
import {clangenRunner} from "../python/clangenRunner";
import type {OrganizationData,CatRef} from "../python/organizationTypes";
type View="nursery"|"medicine"|"history"|"statistics";
const titles={nursery:"Nursery",medicine:"Medicine",history:"Clan history",statistics:"Population statistics"};
const link=(c:CatRef)=><Link to={`/cats/${c.id}`}>{c.name}</Link>;
const panel={border:"1px solid currentColor",borderRadius:8,padding:12,margin:"10px 0"};
export default function OrganizationPage({view}:{view:View}){
 const [data,setData]=useState<OrganizationData>();
 const [error,setError]=useState("");
 const [quarantineBusy,setQuarantineBusy]=useState(false);
 async function quarantine(id:string,enabled:boolean){setQuarantineBusy(true);try{await clangenRunner.setQuarantine(id,enabled);await refresh();}catch(e){setError(String(e));}finally{setQuarantineBusy(false);}}
 const [search,setSearch]=useState("");
 const [filter,setFilter]=useState("all");
 const [limit,setLimit]=useState(12);
 async function refresh(){setError("");try{setData(await clangenRunner.getOrganization());}catch(e){console.error(e);setError("Unable to load Clan information.");}}
 useEffect(()=>{document.title=titles[view]+" | ClanGen Simulator";setSearch("");setFilter("all");setLimit(12);void refresh();},[view]);
 const matches=(s:string)=>s.toLowerCase().includes(search.trim().toLowerCase());
 return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/"+view,label:titles[view]}]}><h2>{titles[view]}</h2>
 {error&&<p role="alert">{error} <button onClick={refresh}>Retry</button></p>}
 {!data?<p>Loading…</p>:<>
 {view==="nursery"&&<>
 <p>{data.pregnancies.length} expecting cats · {data.litters.reduce((s,l)=>s+l.kits.length,0)} kits</p>
 <details className="manage-section" open><summary>Nursery staff ({data.queens?.length ?? 0})</summary>{data.queens?.map(c=><p key={c.id}>{link(c)} · {c.role}</p>)}{!data.queens?.length&&<p>No cats currently on nursery duty.</p>}</details>
 <details className="manage-section" open><summary>Pregnancies ({data.pregnancies.length})</summary>{data.pregnancies.map(p=><div key={p.cat.id} style={panel}><b>{link(p.cat)}</b><p>Other parent: {p.parent?link(p.parent):"Unknown"}</p>{p.parenthood&&<p>Pregnancy: {p.parenthood.kind}{p.parenthood.secret?" · secret":""}</p>}<p>Pregnancy moon {p.moons} · Expected birth in {p.due} moons</p><p>{p.conditions.length?"Other recorded conditions: "+p.conditions.join(", "):"No other recorded conditions"}</p></div>)}{!data.pregnancies.length&&<p>No current pregnancies.</p>}</details>
 {data.mateReport&&<details className="manage-section"><summary>Mate eligibility ({data.mateReport.singles.length} single adults)</summary>
 <p>{data.mateReport.adults} adults · {data.mateReport.tooYoung} cats under 14 moons · First cousin mates: {data.mateReport.firstCousins?"allowed":"blocked"}</p>
 <p>Ready means a partnership threshold is met, not that mates are guaranteed. Both cats must qualify. Widowed cats can form new partnerships.</p>
 {data.mateReport.singles.map(row=><details key={row.cat.id} style={panel}><summary>{row.cat.name} · {row.cat.age} moons{row.widowed?" · widowed":""} · {row.pairs.filter(p=>p.state==="ready"||p.state==="developing").length} possible mates</summary><p>{link(row.cat)}</p>{row.blockers.length>0&&<p>{row.blockers.join(" · ")}</p>}
 {row.pairs.map(p=><details key={p.cat.id} style={{padding:6}}><summary>{p.cat.name} · {p.state==="ready"?"Ready":p.state==="developing"?"Developing":p.state==="conflict"?"Conflict":"Blocked"}</summary><p>{link(p.cat)} · {p.cat.age} moons</p>{p.reasons.length>0&&<p>{p.reasons.join(" · ")}</p>}{p.motives.length>0&&<p>Possible reasons: {p.motives.join(", ")}</p>}<p>Mutual minimums: romance {p.stats.love}, liking {p.stats.like}, trust {p.stats.trust}, comfort {p.stats.comfort}, admiration {p.stats.admiration}. Highest dislike: {p.stats.dislike}.</p></details>)}{!row.pairs.length&&<p>No other adult Clan members.</p>}</details>)}
 {!data.mateReport.singles.length&&<p>No single adult cats currently.</p>}</details>}
 {data.readiness&&<details className="manage-section"><summary>Family planning ({data.readiness.pairs.filter(p=>!p.reasons.length).length} ready pairs)</summary><p>Readiness indicates known eligibility, not a guaranteed pregnancy. Single parentage: {data.readiness.singleParentage?"enabled":"disabled"} · Affairs: {data.readiness.affairs?"enabled":"disabled"}.</p>{data.readiness.pairs.map(p=><div key={p.a.id+":"+p.b.id} style={panel}><b>{link(p.a)} &amp; {link(p.b)}</b><p>{p.reasons.length?p.reasons.join(" · "):p.adoption?"Eligible for adoption":"Eligible for kits"}</p></div>)}{!data.readiness.pairs.length&&<p>No living mutual mate pairs.</p>}<details><summary>Unpaired adults ({data.readiness.singles.length})</summary>{data.readiness.singles.map(p=><p key={p.cat.id}>{link(p.cat)} — {p.reasons.length?p.reasons.join(" · "):"Single parentage eligible"}</p>)}</details></details>}
 <details className="manage-section" open><summary>Litters ({data.litters.length})</summary>{data.litters.map((l,i)=><div key={i} style={panel}><b>{l.kits.length} kits · {l.age} moons</b><p>Biological parents: {l.parents.length?l.parents.map(p=><span key={p.id}>{link(p)} </span>):"Unknown"}</p><p>Usual apprenticeship age in {Math.max(0,6-l.age)} moons.</p>{l.kits.map(k=><details key={k.id}><summary>{k.name}</summary>{link(k)}{k.adoptive.length>0&&<p>Adoptive parents: {k.adoptive.map(p=><span key={p.id}>{link(p)} </span>)}</p>}{["happiness","confidence","stress","loneliness"].map(e=><div key={e}>{e}: {k.emotions[e]}/100 <progress value={k.emotions[e]} max={100} style={{width:"100%"}}/></div>)}</details>)}</div>)}{!data.litters.length&&<p>No kits in the nursery.</p>}</details></>}
 {view==="medicine"&&<>
 {!data.classic&&<details className="manage-section" open><summary>Medicine den quarantine ({data.patients.filter(p=>p.quarantined).length} isolated)</summary><p>Isolation greatly reduces respiratory transmission and pauses duties until release or recovery. {data.respiratoryImmunity??0} cats have temporary immunity.</p>{data.patients.filter(p=>p.respiratory).map(p=><p key={p.id}>{link(p)} · {p.respiratory} · {p.quarantined?"Isolated":"In camp"} <button disabled={quarantineBusy} onClick={()=>void quarantine(p.id,!p.quarantined)}>{p.quarantined?"Release":"Quarantine"}</button></p>)}</details>}
 <p>{data.patients.length} cats with recorded conditions · {data.healers.length} medicine cats and apprentices</p>
 {data.classic&&<p>Classic mode uses limited medical mechanics.</p>}
 <details className="manage-section"><summary>Medicine cats ({data.healers.length})</summary>{data.healers.map(c=><p key={c.id}>{link(c)} · {c.role}</p>)}</details>
 <div className="manage-filters"><label>Find patient <input value={search} onChange={e=>{setSearch(e.target.value);setLimit(12);}}/></label> <select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All patients</option><option value="major">Major conditions</option><option value="infectious">Infectious</option><option value="unable">Unable to work</option></select></div>
 {data.patients.filter(p=>matches(p.name)&&(filter==="all"||filter==="unable"&&!p.canWork||filter==="major"&&p.conditions.some(c=>c.severity==="major")||filter==="infectious"&&p.conditions.some(c=>c.infectious))).sort((a,b)=>Number(a.canWork)-Number(b.canWork)).map(p=><details key={p.id} style={panel}><summary>{p.name} · {p.conditions.length} conditions {!p.canWork&&"· unable to work"}</summary><p>{link(p)}</p>{p.conditions.map(c=><div key={c.kind+c.name}><b>{c.name}</b> · {c.kind} · {c.severity}{c.infectious?" · infectious":""}<p>{c.moons===null?"Onset not recorded":c.moons+" "+(c.unit??"moons")+" with condition"}{c.remaining!==null?" · "+c.remaining+" estimated recovery "+(c.unit??"moons"):""}</p></div>)}</details>)}
 <details className="manage-section"><summary>Herb inventory</summary>{Object.entries(data.herbs).sort(([a],[b])=>a.localeCompare(b)).map(([h,n])=><div key={h} style={{display:"flex",justifyContent:"space-between",padding:4}}><span>{h}</span><b>{n}</b></div>)}{!Object.keys(data.herbs).length&&<p>No herbs recorded.</p>}</details></>}
 {view==="history"&&<>
 <p>Recorded from moon {data.started}. Earlier events may not be available.</p>
 <div className="manage-filters"><label>Search events <input value={search} onChange={e=>setSearch(e.target.value)}/></label> <label>Category <select value={filter} onChange={e=>setFilter(e.target.value)}>{["all","births/deaths","ceremony","health","relation","misc","other_clans"].map(t=><option key={t}>{t}</option>)}</select></label></div>
 {[...data.months].reverse().filter(m=>m.events.some(e=>matches(e.text)&&(filter==="all"||e.types.includes(filter)))||(!search&&filter==="all")).slice(0,limit).map(m=><details key={m.moon} open={m.moon===data.moon} style={panel}><summary>Moon {m.moon} · {m.population} cats</summary><p>Leader: {m.leader??"None"} · {m.war?"War with "+m.war+"Clan":"No active war recorded"}</p>{m.events.filter(e=>matches(e.text)&&(filter==="all"||e.types.includes(filter))).map((e,i)=><p key={i}>{e.text}</p>)}{!m.events.length&&<p>No events recorded.</p>}</details>)}<button onClick={()=>setLimit(n=>n+12)}>Show older moons</button></>}
 {view==="statistics"&&<>
 <p>Historical tracking began at moon {data.started}. Counts before this date are not reconstructed.</p><div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8}}>{[["Living Clan cats",data.living],["Known deceased members",data.knownDead],["Recorded births",data.births.length],["Recorded deaths",data.deaths.length],["Mean age at death (moons)",data.averageLifespan??"Not available"]].map(([label,value])=><div key={label} style={panel}><small>{label}</small><h3>{value}</h3></div>)}</div>
 <h3>Population over time</h3><div style={{overflowX:"auto"}}><svg viewBox="0 0 320 140" width="100%" role="img" aria-label="Population history line chart"><polyline fill="none" stroke="currentColor" strokeWidth="2" points={data.months.map((m,i)=>`${15+290*i/Math.max(1,data.months.length-1)},${120-100*m.population/Math.max(1,...data.months.map(x=>x.population))}`).join(" ")}/>{data.months.length===1&&<circle cx="15" cy="20" r="3" fill="currentColor"/>}<text x="15" y="136" fill="currentColor" fontSize="10">Moon {data.started}</text><text x="305" y="136" textAnchor="end" fill="currentColor" fontSize="10">Moon {data.moon}</text></svg></div>
 <details><summary>Monthly population records</summary>{[...data.months].reverse().slice(0,limit).map(m=><p key={m.moon}>Moon {m.moon}: {m.population} cats · {m.kits} kits · {m.apprentices} apprentices · {m.births} births · {m.deaths} deaths</p>)}<button onClick={()=>setLimit(n=>n+12)}>Show older records</button></details><p>Observed births per recorded completed moon: {(data.births.length/Math.max(1,data.moon-data.started)).toFixed(2)}</p></>}

 </>}
 </BasePage>;
}
