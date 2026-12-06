import {useEffect,useState} from "react";
import {Link,useSearchParams} from "react-router";
import BasePage from "../layout/BasePage";
import {clangenRunner} from "../python/clangenRunner";
import type {OrganizationData,CatRef,FamilyNode} from "../python/organizationTypes";
type View="nursery"|"medicine"|"family"|"history"|"statistics"|"favorites";
const titles={nursery:"Nursery",medicine:"Medicine",family:"Family trees",history:"Clan history",statistics:"Population statistics",favorites:"Favorites"};
const link=(c:CatRef)=><Link to={`/cats/${c.id}`}>{c.name}</Link>;
const panel={border:"1px solid currentColor",borderRadius:8,padding:12,margin:"10px 0"};
function FamilyBranch({id,nodes,direction,depth,seen}:{id:string;nodes:FamilyNode[];direction:"parents"|"children";depth:number;seen:string[]}){
 const c=nodes.find(n=>n.id===id);
 if(!c)return <div>Unknown or faded cat (#{id})</div>;
 if(seen.includes(id))return <div>{link(c)} (already shown)</div>;
 const related=direction==="parents"?Array.from(new Set([...c.parents,...c.adoptive])):nodes.filter(n=>n.parents.includes(id)||n.adoptive.includes(id)).map(n=>n.id);
 return <div style={{margin:"6px 0",paddingLeft:8,borderLeft:"1px solid currentColor"}}>
 {link(c)} · {c.age} moons {c.dead?"· deceased":c.outside?"· outside":""}
 {depth>0&&related.length>0&&<details open={depth===3}><summary>{related.length} {direction}</summary>{related.map(r=><FamilyBranch key={r} id={r} nodes={nodes} direction={direction} depth={depth-1} seen={[...seen,id]}/>)}</details>}
 </div>;
}
export default function OrganizationPage({view}:{view:View}){
 const [data,setData]=useState<OrganizationData>();
 const [error,setError]=useState("");
 const [busy,setBusy]=useState(false);
 const [search,setSearch]=useState("");
 const [filter,setFilter]=useState("all");
 const [limit,setLimit]=useState(12);
 const [params]=useSearchParams();
 const [selected,setSelected]=useState(params.get("cat")??"");
 const [direction,setDirection]=useState<"parents"|"children">("children");
 const [depth,setDepth]=useState(3);
 async function refresh(){setError("");try{setData(await clangenRunner.getOrganization());}catch(e){console.error(e);setError("Unable to load Clan information.");}}
 useEffect(()=>{document.title=titles[view]+" | ClanGen Simulator";setSearch("");setFilter("all");setLimit(12);void refresh();},[view]);
 async function favorite(id:string){if(busy)return;setBusy(true);try{await clangenRunner.toggleFavorite(id);await refresh();}catch(e){console.error(e);setError("Could not save favorite.");}finally{setBusy(false);}}
 const matches=(s:string)=>s.toLowerCase().includes(search.trim().toLowerCase());
 const current=data?.family.find(c=>c.id===selected);
 return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/"+view,label:titles[view]}]}><h2>{titles[view]}</h2>
 {error&&<p role="alert">{error} <button onClick={refresh}>Retry</button></p>}
 {!data?<p>Loading…</p>:<>
 {view==="nursery"&&<>
 <p>{data.pregnancies.length} expecting cats · {data.litters.reduce((s,l)=>s+l.kits.length,0)} kits</p>
 <details open><summary>Pregnancies ({data.pregnancies.length})</summary>{data.pregnancies.map(p=><div key={p.cat.id} style={panel}><b>{link(p.cat)}</b><p>Other parent: {p.parent?link(p.parent):"Unknown"}</p><p>Pregnancy moon {p.moons} · Expected birth in {p.due} moons</p><p>{p.conditions.length?"Other recorded conditions: "+p.conditions.join(", "):"No other recorded conditions"}</p></div>)}{!data.pregnancies.length&&<p>No current pregnancies.</p>}</details>
 <details open><summary>Litters ({data.litters.length})</summary>{data.litters.map((l,i)=><div key={i} style={panel}><b>{l.kits.length} kits · {l.age} moons</b><p>Biological parents: {l.parents.length?l.parents.map(p=><span key={p.id}>{link(p)} </span>):"Unknown"}</p><p>Usual apprenticeship age in {Math.max(0,6-l.age)} moons.</p>{l.kits.map(k=><details key={k.id}><summary>{k.name}</summary>{link(k)}{k.adoptive.length>0&&<p>Adoptive parents: {k.adoptive.map(p=><span key={p.id}>{link(p)} </span>)}</p>}{["happiness","confidence","stress","loneliness"].map(e=><div key={e}>{e}: {k.emotions[e]}/100 <progress value={k.emotions[e]} max={100} style={{width:"100%"}}/></div>)}</details>)}</div>)}{!data.litters.length&&<p>No kits in the nursery.</p>}</details></>}
 {view==="medicine"&&<>
 <p>{data.patients.length} cats with recorded conditions · {data.healers.length} medicine cats and apprentices</p>
 {data.classic&&<p>Classic mode uses limited medical mechanics.</p>}
 <details open><summary>Medicine cats ({data.healers.length})</summary>{data.healers.map(c=><p key={c.id}>{link(c)} · {c.role}</p>)}</details>
 <label>Find patient <input value={search} onChange={e=>setSearch(e.target.value)}/></label> <select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All patients</option><option value="major">Major conditions</option><option value="infectious">Infectious</option><option value="unable">Unable to work</option></select>
 {data.patients.filter(p=>matches(p.name)&&(filter==="all"||filter==="unable"&&!p.canWork||filter==="major"&&p.conditions.some(c=>c.severity==="major")||filter==="infectious"&&p.conditions.some(c=>c.infectious))).sort((a,b)=>Number(a.canWork)-Number(b.canWork)).map(p=><details key={p.id} style={panel}><summary>{p.name} · {p.conditions.length} conditions {!p.canWork&&"· unable to work"}</summary><p>{link(p)}</p>{p.conditions.map(c=><div key={c.kind+c.name}><b>{c.name}</b> · {c.kind} · {c.severity}{c.infectious?" · infectious":""}<p>{c.moons===null?"Onset not recorded":c.moons+" moons with condition"}{c.remaining!==null?" · "+c.remaining+" estimated recovery moons":""}</p></div>)}</details>)}
 <details open><summary>Herb inventory</summary>{Object.entries(data.herbs).sort(([a],[b])=>a.localeCompare(b)).map(([h,n])=><div key={h} style={{display:"flex",justifyContent:"space-between",padding:4}}><span>{h}</span><b>{n}</b></div>)}{!Object.keys(data.herbs).length&&<p>No herbs recorded.</p>}</details></>}
 {view==="family"&&<>
 <label>Find cat <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Name"/></label>
 <select value={selected} onChange={e=>setSelected(e.target.value)} style={{width:"100%"}}><option value="">Choose a cat</option>{data.family.filter(c=>matches(c.name)||c.id===selected).sort((a,b)=>a.name.localeCompare(b.name)).map(c=><option key={c.id} value={c.id}>{c.name}{c.dead?" (deceased)":""}</option>)}</select>
 <label>Direction <select value={direction} onChange={e=>setDirection(e.target.value as "parents"|"children")}><option value="children">Descendants</option><option value="parents">Ancestors</option></select></label> <label>Generations <select value={depth} onChange={e=>setDepth(Number(e.target.value))}>{[1,2,3,4,5,6].map(n=><option key={n}>{n}</option>)}</select></label>
 {current&&<div style={panel}><FamilyBranch id={current.id} nodes={data.family} direction={direction} depth={depth} seen={[]}/><p>Biological parents: {current.parents.map(id=>data.family.find(c=>c.id===id)).filter((c):c is FamilyNode=>!!c).map(c=><span key={c.id}>{link(c)} </span>)}</p><p>Adoptive parents: {current.adoptive.map(id=>data.family.find(c=>c.id===id)).filter((c):c is FamilyNode=>!!c).map(c=><span key={c.id}>{link(c)} </span>)}</p></div>}<p>Includes recorded biological and adoptive links. Unknown ancestry cannot be reconstructed.</p></>}
 {view==="history"&&<>
 <p>Recorded from moon {data.started}. Earlier events may not be available.</p>
 <label>Search events <input value={search} onChange={e=>setSearch(e.target.value)}/></label> <label>Category <select value={filter} onChange={e=>setFilter(e.target.value)}>{["all","births/deaths","ceremony","health","relation","misc","other_clans"].map(t=><option key={t}>{t}</option>)}</select></label>
 {[...data.months].reverse().filter(m=>m.events.some(e=>matches(e.text)&&(filter==="all"||e.types.includes(filter)))||(!search&&filter==="all")).slice(0,limit).map(m=><details key={m.moon} open={m.moon===data.moon} style={panel}><summary>Moon {m.moon} · {m.population} cats</summary><p>Leader: {m.leader??"None"} · {m.war?"War with "+m.war+"Clan":"No active war recorded"}</p>{m.events.filter(e=>matches(e.text)&&(filter==="all"||e.types.includes(filter))).map((e,i)=><p key={i}>{e.text}</p>)}{!m.events.length&&<p>No events recorded.</p>}</details>)}<button onClick={()=>setLimit(n=>n+12)}>Show older moons</button></>}
 {view==="statistics"&&<>
 <p>Historical tracking began at moon {data.started}. Counts before this date are not reconstructed.</p><div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8}}>{[["Living Clan cats",data.living],["Known deceased members",data.knownDead],["Recorded births",data.births.length],["Recorded deaths",data.deaths.length],["Mean age at death (moons)",data.averageLifespan??"Not available"]].map(([label,value])=><div key={label} style={panel}><small>{label}</small><h3>{value}</h3></div>)}</div>
 <h3>Population over time</h3><div style={{overflowX:"auto"}}><svg viewBox="0 0 320 140" width="100%" role="img" aria-label="Population history line chart"><polyline fill="none" stroke="currentColor" strokeWidth="2" points={data.months.map((m,i)=>`${15+290*i/Math.max(1,data.months.length-1)},${120-100*m.population/Math.max(1,...data.months.map(x=>x.population))}`).join(" ")}/>{data.months.length===1&&<circle cx="15" cy="20" r="3" fill="currentColor"/>}<text x="15" y="136" fill="currentColor" fontSize="10">Moon {data.started}</text><text x="305" y="136" textAnchor="end" fill="currentColor" fontSize="10">Moon {data.moon}</text></svg></div>
 <details><summary>Monthly population records</summary>{[...data.months].reverse().slice(0,limit).map(m=><p key={m.moon}>Moon {m.moon}: {m.population} cats · {m.kits} kits · {m.apprentices} apprentices · {m.births} births · {m.deaths} deaths</p>)}<button onClick={()=>setLimit(n=>n+12)}>Show older records</button></details><p>Observed births per recorded completed moon: {(data.births.length/Math.max(1,data.moon-data.started)).toFixed(2)}</p></>}
 {view==="favorites"&&<>
 <p>Bookmark cats from their profiles or below. Favorites stay with the Clan save.</p><label>Find cat <input value={search} onChange={e=>setSearch(e.target.value)}/></label>
 <h3>Bookmarked cats ({data.favorites.length})</h3>{data.family.filter(c=>data.favorites.includes(c.id)&&matches(c.name)).map(c=><div key={c.id} style={panel}>{link(c)} · {c.role} {c.dead?"· deceased":""} <button disabled={busy} onClick={()=>favorite(c.id)}>Remove</button></div>)}
 <details><summary>Add favorites</summary>{data.family.filter(c=>!data.favorites.includes(c.id)&&matches(c.name)).slice(0,limit).map(c=><p key={c.id}>{link(c)} <button disabled={busy} onClick={()=>favorite(c.id)}>Add favorite</button></p>)}<button onClick={()=>setLimit(n=>n+12)}>Show more cats</button></details></>}
 </>}
 </BasePage>;
}
