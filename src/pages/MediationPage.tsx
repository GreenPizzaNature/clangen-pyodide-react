import {tr} from "../language";
import { useEffect, useState } from "react";
import { Cat, MediationConflict } from "../python/types";
import { clangenRunner } from "../python/clangenRunner";
import Select from "../components/generic/Select";
import { SelectOption } from "../components/generic/Select";
import Checkbox from "../components/generic/Checkbox";
import CatDisplay from "../components/CatDisplay";
import BasePage from "../layout/BasePage";
import { Link } from "react-router";



const specialties: Record<string,string> = {"general mediator":"Everyday relationships","matchmaker":"Romance and potential mates","conflict mediator":"Arguments and grudges","therapist":"Grief, trauma and emotional care","family therapist":"Family counseling and parenting","diplomat":"Diplomacy and relationship support"};
const specialtyOf=(c:Cat)=>c.careerRole&&c.careerRole in specialties?c.careerRole:"general mediator";
const crumbs = [
  {
    url: "/",
    label: "Home",
  },
  {
    url: "/mediate",
    label: "Mediate",
  },
];

function haveMediated(
  cat1: string,
  cat2: string,
  mediatedPairs: [string, string][],
) {
  for (const pair of mediatedPairs) {
    if (pair.includes(cat1) && pair.includes(cat2)) {
      return true;
    }
  }
  return false;
}

// TODO: switch to reducer
function MediationPage() {
  const [mediationText, setMediationText] = useState("");
  const [conflicts,setConflicts]=useState<MediationConflict[]>([]);
  const [conflictError,setConflictError]=useState("");
  const [workloads,setWorkloads]=useState<Awaited<ReturnType<typeof clangenRunner.getMediatorWorkloads>>>([]);
  const [specialtyFilter,setSpecialtyFilter]=useState("all");
  const [autoCare,setAutoCare]=useState(false);
  const [workError,setWorkError]=useState("");
  const [workBusy,setWorkBusy]=useState(false);
  async function refreshWork(){try{const [w,a]=await Promise.all([clangenRunner.getMediatorWorkloads(),clangenRunner.getMediatorAuto()]);setWorkloads(w);setAutoCare(a);}catch(e){setWorkError(String(e));}}
  const [familyCases,setFamilyCases]=useState<Awaited<ReturnType<typeof clangenRunner.getFamilyCases>>>([]);
  const [familyMembers,setFamilyMembers]=useState<string[]>([]);
  const [familyFocus,setFamilyFocus]=useState("Family conflict");
  const [familySearch,setFamilySearch]=useState("");
  const [familyMediator,setFamilyMediator]=useState("");
  const [familyResult,setFamilyResult]=useState("");
  const [familyBusy,setFamilyBusy]=useState(false);
  const [careMediator,setCareMediator]=useState("");
  const [careFocus,setCareFocus]=useState("Supportive listening");
  const [careBusy,setCareBusy]=useState(false);
  const [careResult,setCareResult]=useState("");
  const [category,setCategory]=useState("conflict");
  const [sort,setSort]=useState("priority");
  const [search,setSearch]=useState("");
  const [showDone,setShowDone]=useState(false);
  const [limit,setLimit]=useState(15);
  const [conflictLoading,setConflictLoading]=useState(true);

  const [possibleMediators, setPossibleMediators] = useState<Cat[]>([]);
  const [possibleCats, setPossibleCats] = useState<Cat[]>([]);
  const [mediatedPairs, setMediatedPairs] = useState<[string, string][]>([]);

  const [allowRomantic, setAllowRomantic] = useState<boolean>(false);

  const [selectedCat1, setSelectedCat1] = useState("");
  const [selectedCat2, setSelectedCat2] = useState("");
  const [selectedCat3, setSelectedCat3] = useState("");

  const alreadyMediated = haveMediated(
    selectedCat3,
    selectedCat2,
    mediatedPairs,
  );

  // non-empty cats only
  const selectedCats = [selectedCat1, selectedCat2, selectedCat3].filter(
    (elem) => elem !== "",
  );

  const byId=new Map([...possibleCats,...possibleMediators].map(c=>[c.ID,c]));
  const roster=[...byId.values()].filter(c=>["mediator","mediator apprentice"].includes(c.status));
  const ranked=(role:string)=>[...possibleMediators].sort((a,b)=>Number(specialtyOf(b)===role)-Number(specialtyOf(a)===role)||a.name.display.localeCompare(b.name.display));
  function jump(id:string){const el=document.getElementById(id);if(el instanceof HTMLDetailsElement)el.open=true;el?.scrollIntoView({behavior:"smooth",block:"start"});}
  const family=(f:MediationConflict)=>!!(f.ab?.family||f.ba?.family);
  const mutual=(f:MediationConflict,k:"like"|"romance")=>Math.min(f.ab?.[k]??0,f.ba?.[k]??0);
  const romance=(f:MediationConflict)=>{const a=byId.get(f.a),b=byId.get(f.b);return !!(a&&b&&a.moons>=12&&b.moons>=12&&!a.status.includes("apprentice")&&!b.status.includes("apprentice")&&!a.status.includes("medicine cat")&&!b.status.includes("medicine cat")&&!family(f)&&!f.ab?.mates&&!f.ba?.mates&&!a.mates?.length&&!b.mates?.length&&!a.toggles?.preventMates&&!b.toggles?.preventMates&&mutual(f,"romance")>=20&&f.score<40);};
  const inCategory=(f:MediationConflict,k:string)=>k==="romance"?romance(f):k==="friends"?mutual(f,"like")>=40&&mutual(f,"like")<85&&f.score<20&&!family(f):k==="family"?family(f)&&f.score>0:f.score>0;
  const mediatorOptions: SelectOption[] = ranked(category==="romance"?"matchmaker":category==="conflict"?"conflict mediator":category==="family"?"family therapist":"general mediator").map((cat) => {
    return {
      label: `${cat.name.display} - ${cat.careerRole??cat.status}`,
      value: cat.ID,
    };
  });

  const catOptions: SelectOption[] = possibleCats.map((cat) => {
    return {
      label: `${cat.name.display} - ${cat.status}`,
      value: cat.ID,
    };
  });

  const [screenState, setScreenState] = useState("start");

  const disabled = screenState !== "start" || conflictLoading || !!conflictError || familyBusy || careBusy || workBusy;

  const [isFirstLoad, setIsFirstLoad] = useState<boolean>(true);

  function reset() {
    setSelectedCat1("");
    setSelectedCat2("");
    setSelectedCat3("");
    setMediationText("");
    setScreenState("start");

    setConflictLoading(true);setConflictError("");
    Promise.all([clangenRunner.getPossibleMediators(),clangenRunner.getPossibleMediated(),clangenRunner.getMediatedPairs(),clangenRunner.getMediationConflicts()]).then(([m,c,p,f])=>{setPossibleMediators(m);setPossibleCats(c);setMediatedPairs(p);setConflicts(f);}).catch(e=>{console.error(e);setConflictError("Could not load mediation information. Try refreshing.");}).finally(()=>{setIsFirstLoad(false);setConflictLoading(false);});
  }

  useEffect(() => {
    reset();
    clangenRunner.getFamilyCases().then(setFamilyCases).catch(e=>setFamilyResult(String(e)));
  }, []);

  useEffect(()=>{void refreshWork();},[possibleMediators]);
  useEffect(() => {
    document.title = "Mediation | ClanGen Simulator";
  }, []);

  function doMediate(kind: "sabotage" | "mediate", allowRomantic: boolean) {
    if(disabled||alreadyMediated||new Set(selectedCats).size!==3)return;
    setScreenState("in-progress");
    let doSabotage;
    if (kind == "sabotage") {
      doSabotage = true;
    } else {
      doSabotage = false;
    }
    clangenRunner
      .mediate(
        selectedCat1,
        selectedCat2,
        selectedCat3,
        doSabotage,
        allowRomantic,
      )
      .then(async (m) => {setMediationText(m);setScreenState("complete");try{const [f,p,ms,c]=await Promise.all([clangenRunner.getMediationConflicts(),clangenRunner.getMediatedPairs(),clangenRunner.getPossibleMediators(),clangenRunner.getPossibleMediated()]);setConflicts(f);setMediatedPairs(p);setPossibleMediators(ms);setPossibleCats(c);}catch(e){console.error(e);setConflictError("Mediation saved, but the conflict list could not refresh. Retry to reload.");}})
      .catch((exception) => {
        alert(exception);
        reset();
      });
  }

  if (isFirstLoad) {
    return (
      <BasePage crumbs={crumbs}>
        <p>{tr("Loading...")}</p>
      </BasePage>
    );
  }

  return (
    <BasePage crumbs={crumbs}>
      <h2>{tr("Mediation")}</h2><details className="manage-section"><summary>{tr("How mediation works")}</summary><p>Mediators have individual monthly capacity. Family sessions cost two slots; other sessions cost one. Each pair can be mediated once per moon.</p></details>
      <div className="manage-actions" aria-label="Mediation shortcuts">{[["relationship-opportunities","Relationships"],["emotional-care","Therapy"],["family-care","Family care"],["mediator-directory","Mediators"],["mediator-workload","Workload"],["mediation-form","Manual session"]].map(([id,label])=><button key={id} onClick={()=>jump(id)}>{label}</button>)}</div><details id="mediator-directory" className="manage-section"><summary>Mediator directory ({roster.length})</summary><label>Specialty <select value={specialtyFilter} onChange={e=>setSpecialtyFilter(e.target.value)}><option value="all">All specialties ({roster.length})</option>{Object.keys(specialties).map(x=><option key={x} value={x}>{x} ({roster.filter(c=>specialtyOf(c)===x).length})</option>)}</select></label>
      {roster.filter(c=>specialtyFilter==="all"||specialtyOf(c)===specialtyFilter).map(c=>{const w=workloads.find(x=>x.id===c.ID);const role=specialtyOf(c);const available=possibleMediators.some(m=>m.ID===c.ID)&&!w?.rest;return <div key={c.ID} style={{padding:"10px 0",borderBottom:"1px solid currentColor"}}><div style={{display:"flex",alignItems:"center",gap:10}}><CatDisplay cat={c} w="56px" h="56px"/><div><Link to={"/cats/"+c.ID}><strong>{c.name.display}</strong></Link><div style={{textTransform:"capitalize",fontWeight:600}}>{role}{c.status==="mediator apprentice"?" · Apprentice":""}</div><small>{specialties[role]}</small><div><small>{w?.rest?"Resting":available?"Available":"Unavailable"}{w?" · "+w.used+"/"+w.capacity+" slots · Burnout "+w.burnout+"%":""}</small></div></div></div><button disabled={disabled||!available||(role==="therapist"||role==="family therapist")&&c.status!=="mediator"||role==="family therapist"&&!!w&&w.capacity-w.used<2} onClick={()=>{if(role==="therapist"){setCareMediator(c.ID);jump("emotional-care");}else if(role==="family therapist"){setFamilyMediator(c.ID);jump("family-care");}else{setSelectedCat1(c.ID);setCategory(role==="matchmaker"?"romance":"conflict");setAllowRomantic(role==="matchmaker");jump("mediation-form");}}}> {role==="therapist"?"Choose for therapy":role==="family therapist"?"Choose for family care":"Choose for mediation"}</button></div>})}
      {!roster.some(c=>specialtyFilter==="all"||specialtyOf(c)===specialtyFilter)&&<p>No mediators in this specialty.</p>}
      <button onClick={()=>jump("family-care")}>Family counseling</button> <button onClick={()=>jump("emotional-care")}>Emotional care</button> <button onClick={()=>jump("mediation-form")}>Manual mediation</button></details>
      <details id="mediator-workload" className="manage-section"><summary>Mediator workload · {workloads.filter(w=>w.available).length} available</summary>
        <label><input type="checkbox" checked={autoCare} disabled={workBusy||disabled} onChange={async e=>{setWorkBusy(true);try{await clangenRunner.setMediatorAuto(e.target.checked);await refreshWork();}catch(err){setWorkError(String(err));}finally{setWorkBusy(false);}}}/> Automatically handle requested therapy and family follow-ups</label>
        {workError&&<p role="alert">{workError}</p>}
        {workloads.map(w=><div key={w.id} style={{padding:"8px 0",borderBottom:"1px solid currentColor"}}><div style={{display:"flex",alignItems:"center",gap:8}}>{byId.get(w.id)&&<CatDisplay cat={byId.get(w.id)!} w="40px" h="40px"/>}<Link to={"/cats/"+w.id}>{byId.get(w.id)?.name.display??w.id}</Link><small>{w.rest?"Resting":w.available?"Available":"Unavailable"}</small></div><small>Workload {w.used}/{w.capacity} · Burnout {w.burnout}%</small><progress style={{width:"100%"}} value={w.used} max={w.capacity}/><button disabled={workBusy||disabled} onClick={async()=>{setWorkBusy(true);try{await clangenRunner.setMediatorRest(w.id,!w.rest);setPossibleMediators(await clangenRunner.getPossibleMediators());await refreshWork();}catch(e){setWorkError(String(e));}finally{setWorkBusy(false);}}}>{w.rest?"Resume duties":"Rest this moon"}</button><details><summary>Session history</summary>{[...w.history].reverse().slice(0,10).map((h,i)=><div key={i}><small>Moon {h.moon} · {h.text} · {h.cost} slot(s)</small></div>)}</details></div>)}
      </details>
      {possibleMediators.length===0&&<p>No mediator is available this moon. You can still inspect conflicts.</p>}
      <div id="relationship-opportunities" className="dashboard-stats" style={{gridTemplateColumns:"repeat(2,minmax(0,1fr))",margin:"12px 0"}}>{[["conflict","Conflicts"],["romance","Potential mates"],["friends","Friendships"],["family","Family tensions"]].map(([id,label])=><button key={id} aria-pressed={category===id} className="btn" style={{minHeight:64,border:category===id?"2px solid currentColor":"1px solid currentColor",borderRadius:10}} onClick={()=>{setCategory(id);setLimit(15);}}><strong>{conflicts.filter(f=>!f.done&&inCategory(f,id)).length}</strong><br/>{label}</button>)}</div><details className="manage-section" open><summary>Relationship opportunities</summary>
        <h3>{category==="romance"?"Potential mates":category==="friends"?"Friendship opportunities":category==="family"?"Family tensions":"Conflicts needing mediation"}</h3>
        <p>Compare each cat’s feelings. Scores are out of 100; — means unknown.</p>
        {conflictError&&<p role="alert">{conflictError} <button onClick={reset}>{tr("Retry")}</button></p>}
        <div style={{display:"flex",flexWrap:"wrap",gap:10}}>
          <label>{tr("Sort by")}<select value={sort} onChange={e=>{setSort(e.target.value);setLimit(15);}}><option value="priority">{tr("Conflict priority")}</option><option value="dislike">{tr("Highest dislike")}</option><option value="mutual">{tr("Mutual dislike")}</option><option value="jealousy">{tr("Highest jealousy")}</option><option value="trust">{tr("Lowest trust")}</option></select></label>
          <label>{tr("Find cat")}<input value={search} onChange={e=>{setSearch(e.target.value);setLimit(15);}} placeholder="Name"/></label>
          <label><input type="checkbox" checked={showDone} onChange={e=>setShowDone(e.target.checked)}/> Include already mediated</label>
        </div>
        {conflictLoading?<p>Loading conflicts…</p>:(()=>{
          const names=new Map(possibleCats.map(c=>[c.ID,c.name.display]));
          const max=(f:MediationConflict,k:"dislike"|"jealousy")=>Math.max(f.ab?.[k]??0,f.ba?.[k]??0);
          const minTrust=(f:MediationConflict)=>Math.min(f.ab?.trust??100,f.ba?.trust??100);
          const rows=conflicts.filter(f=>inCategory(f,category)&&(showDone||!f.done)&&names.has(f.a)&&names.has(f.b)&&[names.get(f.a),names.get(f.b)].some(n=>n?.toLowerCase().includes(search.trim().toLowerCase())));
          rows.sort((a,b)=>category==="romance"?mutual(b,"romance")-mutual(a,"romance"):category==="friends"?mutual(b,"like")-mutual(a,"like"):(sort==="dislike"?max(b,"dislike")-max(a,"dislike"):sort==="jealousy"?max(b,"jealousy")-max(a,"jealousy"):sort==="mutual"?Math.min(b.ab?.dislike??0,b.ba?.dislike??0)-Math.min(a.ab?.dislike??0,a.ba?.dislike??0):sort==="trust"?minTrust(a)-minTrust(b):b.score-a.score)||b.score-a.score);
          const counts=new Map<string,{count:number;total:number;received:number}>();
          for(const f of conflicts.filter(f=>!f.done&&f.score>0)){
            for(const [id,received] of [[f.a,f.ba?.dislike??0],[f.b,f.ab?.dislike??0]] as [string,number][]){
              const x=counts.get(id)??{count:0,total:0,received:0};x.count++;x.total+=f.score;x.received+=received;counts.set(id,x);
            }
          }
          const most=[...counts.entries()].sort((a,b)=>b[1].total-a[1].total).slice(0,5);
          const disliked=[...counts.entries()].sort((a,b)=>b[1].received-a[1].received).filter(x=>x[1].received>0).slice(0,5);
          return <>
            <details hidden={category!=="conflict"&&category!=="family"}><summary>{tr("Cats with the most conflict")}</summary>{most.length?most.map(([id,x])=><p key={id}><button className="link-button" onClick={()=>setSearch(names.get(id)??"")}>{names.get(id)}</button> — {x.count} unresolved pairs · combined priority {x.total.toFixed(1)}</p>):<p>{tr("No unresolved conflicts.")}</p>}</details>
            <details hidden={category!=="conflict"&&category!=="family"}><summary>{tr("Most disliked cats")}</summary>{disliked.length?disliked.map(([id,x])=><p key={id}><button className="link-button" onClick={()=>setSearch(names.get(id)??"")}>{names.get(id)}</button> — {x.received} total incoming dislike points across unresolved pairs</p>):<p>No recorded dislike in unresolved conflicts.</p>}</details>
            <p>{rows.length} matching pairs</p>
            {!rows.length&&<p>{tr("No matching disputes.")}</p>}
            {rows.slice(0,limit).map(f=><div key={f.a+":"+f.b} style={{padding:"12px 0",borderBottom:"1px solid currentColor"}}>
              <div className="dashboard-leaders" style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8,textAlign:"center"}}>{[f.a,f.b].map(id=><Link key={id} to={`/cats/${id}`}>{byId.get(id)&&<CatDisplay cat={byId.get(id)!} w="48px" h="48px"/>}<b>{names.get(id)}</b></Link>)}</div>
              <div style={{fontSize:".9em",margin:"4px 0 10px"}}>{category==="romance"?"Mutual romantic interest":category==="friends"?"Developing friendship":f.score>=65?"Severe conflict":f.score>=40?"High conflict":f.score>=20?"Moderate conflict":"Mild conflict"}{f.done?" · Already mediated":""}</div>
              <div style={{display:"grid",gridTemplateColumns:"28px minmax(0,1fr) 76px minmax(0,1fr) 28px",gap:5,alignItems:"center",fontSize:".8em",marginBottom:12}}>
                <span/><span style={{textAlign:"center"}}>→</span><span/><span style={{textAlign:"center"}}>←</span><span/>
                {([["Romance","romance"],["Friendship","like"],["Trust","trust"],["Comfort","comfort"],["Dislike","dislike"],["Jealousy","jealousy"]] as const).map(([label,k])=>{
                  const left=f.ab?.[k],right=f.ba?.[k];
                  return <div key={k} style={{display:"contents"}}><span style={{textAlign:"right"}}>{left??"—"}</span><div style={{height:8,background:"rgba(128,128,128,.22)",borderRadius:5,display:"flex",justifyContent:"flex-end",overflow:"hidden"}}><div style={{width:Math.max(0,Math.min(100,left??0))+"%",background:"#91a781",borderRadius:5}}/></div><span style={{textAlign:"center"}}>{label}</span><div style={{height:8,background:"rgba(128,128,128,.22)",borderRadius:5,overflow:"hidden"}}><div style={{width:Math.max(0,Math.min(100,right??0))+"%",background:"#b8a078",borderRadius:5}}/></div><span>{right??"—"}</span></div>;
                })}
              </div>
              <details style={{margin:"8px 0"}}><summary>{f.grudgeAB||f.grudgeBA?"Active grudge · View reasons":"Relationship history"}</summary>{([ [f.a,f.historyAB,f.grudgeAB],[f.b,f.historyBA,f.grudgeBA] ] as const).map(([id,history,grudge])=><div key={id}><strong>{names.get(id)}’s perspective</strong>{grudge&&<p>Active {grudge.severity} grudge: {grudge.text}</p>}{history?.length?[...history].reverse().slice(0,8).map((h,i)=><p key={i} style={{fontSize:".85em"}}>Moon {h.moon} · {h.text}<br/>{Object.entries(h.changes).map(([k,v])=>k.replace(/_/g," ")+" "+(v>0?"+":"")+v).join(" · ")}</p>):<p>{f.score>0?"Cause unknown":"No recorded history yet"}</p>}</div>)}</details><button disabled={disabled||f.done||!possibleMediators.some(m=>m.ID!==f.a&&m.ID!==f.b)} onClick={()=>{if(selectedCat1===f.a||selectedCat1===f.b)setSelectedCat1("");setSelectedCat2(f.a);setSelectedCat3(f.b);setAllowRomantic(category==="romance");requestAnimationFrame(()=>document.getElementById("mediation-form")?.scrollIntoView({behavior:"smooth",block:"start"}));}}>Select pair</button>
            </div>)}
            {rows.length>limit&&<button onClick={()=>setLimit(x=>x+15)}>{tr("Show more conflicts")}</button>}
          </>;
        })()}
      </details>

      <details id="family-care" className="manage-section"><summary>Family counseling ({familyCases.filter(x=>x.status==="ongoing").length} ongoing)</summary>
        <label>Mediator<select value={familyMediator} onChange={e=>setFamilyMediator(e.target.value)}><option value="">Choose mediator</option>{ranked("family therapist").filter(c=>c.status==="mediator").map(c=><option key={c.ID} value={c.ID}>{c.name.display} · {c.careerRole??c.status}</option>)}</select></label>
        <label>Focus<select value={familyFocus} onChange={e=>setFamilyFocus(e.target.value)}>{["Family conflict","Parenting support","Shared grief","Adoption support"].map(x=><option key={x}>{x}</option>)}</select></label>
        <details><summary>Choose family members ({familyMembers.length}/5)</summary><input placeholder="Search cats" value={familySearch} onChange={e=>setFamilySearch(e.target.value)}/>{[...possibleCats].sort((a,b)=>Number(familyMembers.includes(b.ID))-Number(familyMembers.includes(a.ID))).filter(c=>familyMembers.includes(c.ID)||c.name.display.toLowerCase().includes(familySearch.toLowerCase())).slice(0,40).map(c=><label key={c.ID} style={{display:"flex",alignItems:"center",gap:6}}><input type="checkbox" checked={familyMembers.includes(c.ID)} disabled={!familyMembers.includes(c.ID)&&familyMembers.length>=5} onChange={e=>setFamilyMembers(old=>e.target.checked?[...old,c.ID]:old.filter(id=>id!==c.ID))}/><CatDisplay cat={c} w="32px" h="32px"/>{c.name.display}</label>)}</details>
        <small>{familyMembers.map(id=>byId.get(id)?.name.display??id).join(" · ")}</small>
        <button disabled={disabled||familyMembers.length<2||!possibleMediators.some(c=>c.ID===familyMediator)||familyMembers.includes(familyMediator)} onClick={async()=>{setFamilyBusy(true);try{setFamilyResult(await clangenRunner.familySession(familyMediator,familyMembers,familyFocus));const [rows,m,p,f]=await Promise.all([clangenRunner.getFamilyCases(),clangenRunner.getPossibleMediators(),clangenRunner.getPossibleMediated(),clangenRunner.getMediationConflicts()]);setFamilyCases(rows);setPossibleMediators(m);setPossibleCats(p);setConflicts(f);}catch(e){setFamilyResult(String(e));}finally{setFamilyBusy(false);}}}>Conduct family session</button>
        {familyResult&&<p role="status">{familyResult}</p>}
        <details><summary>Suggested family conflicts</summary>{conflicts.filter(f=>family(f)&&f.score>0).slice(0,10).map(f=><div key={f.a+":"+f.b}><button onClick={()=>{setFamilyMembers([f.a,f.b]);setFamilyFocus("Family conflict");}}>{byId.get(f.a)?.name.display} &amp; {byId.get(f.b)?.name.display}</button></div>)}</details>
        {familyCases.map(x=><div key={x.id} style={{padding:"10px 0",borderBottom:"1px solid currentColor"}}><strong>{x.focus}</strong> · {x.status}{x.requested?" · Follow-up due":""}<div style={{display:"flex",flexWrap:"wrap",gap:8}}>{x.members.map(id=><Link key={id} to={"/cats/"+id}>{byId.get(id)&&<CatDisplay cat={byId.get(id)!} w="36px" h="36px"/>}{byId.get(id)?.name.display??id}</Link>)}</div><small>{x.progress}% · {x.sessions} sessions</small><progress value={x.progress} max={100} style={{width:"100%"}}/>{x.status==="ongoing"&&<button onClick={()=>{setFamilyMembers(x.members);setFamilyFocus(x.focus);}}>Select follow-up</button>}<details><summary>Session history</summary>{[...x.history].reverse().map((h,i)=><div key={i}><small>Moon {h.moon} · {h.text}</small><div>{h.participants.map(p=>(byId.get(p.id)?.name.display??p.id)+": "+(p.engaged?"Engaged":"Not ready")).join(" · ")}</div></div>)}</details></div>)}
      </details>
      <details id="emotional-care" className="manage-section"><summary>Emotional care ({possibleCats.reduce((n,c)=>n+(c.emotionalCare??[]).filter(x=>x.recovery<100).length,0)} active cases)</summary>
        <label>Therapist<select value={careMediator} onChange={e=>setCareMediator(e.target.value)}><option value="">Choose mediator</option>{possibleMediators.filter(c=>c.status==="mediator").map(c=><option key={c.ID} value={c.ID}>{c.name.display} · {c.careerRole??c.status}</option>)}</select></label>
        <label>Session focus<select value={careFocus} onChange={e=>setCareFocus(e.target.value)}>{["Supportive listening","Grief counseling","Trauma support","Emotional regulation","Confidence building"].map(x=><option key={x}>{x}</option>)}</select></label>
        {possibleCats.flatMap(c=>(c.emotionalCare??[]).map((x,index)=>({c,x,index}))).filter(({x})=>x.recovery<100).sort((a,b)=>a.x.recovery-b.x.recovery).map(({c,x,index})=><div key={c.ID+":"+index} style={{padding:10,borderBottom:"1px solid currentColor"}}><div style={{display:"flex",alignItems:"center",gap:8}}><CatDisplay cat={c} w="48px" h="48px"/><div><Link to={"/cats/"+c.ID}>{c.name.display}</Link><div>{x.kind}{x.requested?" · Requested support":""}</div></div></div><small>Recovery {x.recovery}% · {x.sessions} sessions</small><progress style={{width:"100%"}} value={x.recovery} max={100}/><details><summary>Cause</summary>{x.cause}</details><button disabled={disabled||!careMediator||careMediator===c.ID||!possibleMediators.some(m=>m.ID===careMediator)} onClick={async()=>{setCareBusy(true);try{setCareResult(await clangenRunner.therapySession(careMediator,c.ID,index,careFocus));const [m,p]=await Promise.all([clangenRunner.getPossibleMediators(),clangenRunner.getPossibleMediated()]);setPossibleMediators(m);setPossibleCats(p);}catch(e){setCareResult(String(e));}finally{setCareBusy(false);}}}>Conduct session</button></div>)}
        {careResult&&<p role="status">{careResult}</p>}
        <details><summary>Mediator specialties</summary>{possibleCats.filter(c=>["mediator","mediator apprentice"].includes(c.status)).map(c=><label key={c.ID}>{c.name.display}<select disabled={familyBusy||careBusy} value={["general mediator","matchmaker","conflict mediator","therapist","family therapist","diplomat"].includes(c.careerRole??"")?c.careerRole:""} onChange={async e=>{setCareBusy(true);try{setCareResult(await clangenRunner.setMediatorSpecialty(c.ID,e.target.value));const [m,p]=await Promise.all([clangenRunner.getPossibleMediators(),clangenRunner.getPossibleMediated()]);setPossibleMediators(m);setPossibleCats(p);}catch(e){setCareResult(String(e));}finally{setCareBusy(false);}}}><option value="" disabled>Choose specialty</option>{["general mediator","matchmaker","conflict mediator","therapist","family therapist","diplomat"].map(x=><option key={x}>{x}</option>)}</select></label>)}</details>
      </details>
      <fieldset id="mediation-form">
        <legend>{tr("Mediator")}</legend><p>{possibleMediators.length} available this moon</p>{possibleMediators.map(c=><div key={c.ID} className="training-overview-row"><CatDisplay cat={c} w="40px" h="40px"/><div><Link to={`/cats/${c.ID}`}>{c.name.display}</Link><small>{c.careerRole??c.status} · {(c.specializedSkills??[]).filter(s=>/mediat|diplom|emotional|conflict|romance/i.test(s.name)).map(s=>s.name+" "+s.level).join(" · ")}</small></div></div>)}
        <div>
          <Select
            value={selectedCat1}
            onChange={setSelectedCat1}
            disabled={disabled}
            options={mediatorOptions.filter(
              (cat) =>
                cat.value === selectedCat1 || !selectedCats.includes(cat.value),
            )}
          />
        </div>
      </fieldset>

      <fieldset>
        <legend>{tr("Mediated")}</legend>
        <div>
          <Select
            value={selectedCat2}
            onChange={setSelectedCat2}
            disabled={disabled}
            options={catOptions.filter(
              (cat) =>
                cat.value === selectedCat2 || !selectedCats.includes(cat.value),
            )}
          />
        </div>
        <div>
          <Select
            value={selectedCat3}
            onChange={setSelectedCat3}
            disabled={disabled}
            options={catOptions.filter(
              (cat) =>
                cat.value === selectedCat3 || !selectedCats.includes(cat.value),
            )}
          />
        </div>
      </fieldset>

      <fieldset>
        <legend>{tr("Options")}</legend>
        <Checkbox
          label="Allow effects on romantic like, if possible"
          checked={allowRomantic}
          onChange={() => setAllowRomantic(!allowRomantic)}
        />
      </fieldset>

      {alreadyMediated && (
        <p>This pair of cats has already been mediated together this moon.</p>
      )}

      {mediationText&&<section style={{border:"1px solid currentColor",borderRadius:8,padding:12,margin:"12px 0"}}><h3>{tr("Mediation results")}</h3>{mediationText.split("\n").map((line,i)=><p key={i} style={{overflowWrap:"anywhere"}}>{line}</p>)}</section>}

      {screenState === "start" && (
        <div className="button-row">
          <button
            tabIndex={0}
            disabled={disabled || new Set(selectedCats).size !== 3 || alreadyMediated || !possibleMediators.some(c=>c.ID===selectedCat1)}
            onClick={() => doMediate("mediate", allowRomantic)}
          >
            Mediate
          </button>
          <button
            tabIndex={0}
            disabled={disabled || new Set(selectedCats).size !== 3 || alreadyMediated || !possibleMediators.some(c=>c.ID===selectedCat1)}
            onClick={() => doMediate("sabotage", allowRomantic)}
          >
            Sabotage
          </button>
        </div>
      )}

      {screenState === "in-progress" && <p>{tr("Processing mediation…")}</p>}
      {screenState === "complete" && (
        <>
          <button tabIndex={0} onClick={reset}>
            Mediate Again
          </button>
        </>
      )}
    </BasePage>
  );
}

export default MediationPage;
