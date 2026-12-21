import {tr} from "../language";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Cat, PatrolAction, PatrolType, ClanInfo } from "../python/types";
import { clangenRunner } from "../python/clangenRunner";
import BasePage from "../layout/BasePage";

import "../styles/patrol-page.css";

import confusedCat from "../assets/images/gen_med_newmed.png";
import { formatText } from "../utils";
import CatDisplay from "../components/CatDisplay";
import CatSearch from "../components/CatSearch";

type ScreenState = "start" | "in-progress" | "wrap-up";
const crumbs = [
  {
    url: "/",
    label: "Home",
  },
  {
    url: "/patrols",
    label: "Territory & Patrols",
  },
];

function getPatrolArtPath(type: PatrolType | null, path: string | undefined) {
  if (path) {
    return `patrol_art/${path}.png`;
  }
  let name: string = "bord";

  if (type == "hunting") {
    name = "hunt";
  } else if (type == "border") {
    name = "bord";
  } else if (type == "training") {
    name = "train";
  } else if (type == "med") {
    name = "med";
  }

  return `patrol_art/${name}_general_intro.png`;
}

// TODO: switch to reducer
function PatrolsPage() {
  const [patrolText, setPatrolText] = useState("");
  const [canAntagonize, setCanAntagonize] = useState(false);
  const [resultText, setResultText] = useState("");

  const [destination,setDestination]=useState<string>();
  const [patrolType, setPatrolType] = useState<PatrolType>("hunting");

  const [possibleCats, setPossibleCats] = useState<Cat[]>([]);

  const [selectedCats, setSelectedCats] = useState<string[]>([]);

  const [patrolUuid, setPatrolUuid] = useState("");

  const [clanInfo, setClanInfo] = useState<ClanInfo | null>();

  const [patrolArtUrl, setPatrolArtUrl] = useState("");

  const [screenState, setScreenState] = useState<ScreenState>("start");

  const [busy,setBusy]=useState(false);
  const [patrolError,setPatrolError]=useState("");
  const [declined,setDeclined]=useState(false);
  const disabled = screenState !== "start" || busy;
  const pairs=possibleCats.flatMap(c=>{const m=possibleCats.find(m=>m.ID===c.mentor?.ID);return m?[{cat:c,mentor:m,temporary:false}]:[];});
  const reserved=new Set<string>();
  const substitutes=possibleCats.filter(c=>c.mentorUnwell).sort((a,b)=>b.moons-a.moons||a.ID.localeCompare(b.ID)).flatMap(c=>{const m=c.patrolSubstitutes?.find(id=>!reserved.has(id)&&possibleCats.some(p=>p.ID===id));if(!m)return [];reserved.add(m);return [{cat:c,mentor:possibleCats.find(p=>p.ID===m)!,temporary:true}];});
  const allPairs=[...pairs,...substitutes];

  const effectiveType=possibleCats.some(c=>selectedCats.includes(c.ID)&&c.status.startsWith("medicine cat"))?"med":patrolType;
  const relevant=effectiveType==="med"?/herb|heal|medicine/:effectiveType==="hunting"?/hunt|track|stealth/:effectiveType==="border"?/combat|fight|track|protect/:/teach|combat|hunt/;
  const skillScore=(c:Cat)=>{const skills=(c.specializedSkills??[]).filter(s=>relevant.test(s.name.toLowerCase()));return skills.length?skills.reduce((n,s)=>n+s.level,0)/skills.length:0;};
  const recommended=[...possibleCats].filter(c=>effectiveType==="med"?c.status.startsWith("medicine cat"):!c.status.startsWith("medicine cat")).sort((a,b)=>skillScore(b)-skillScore(a)).filter(c=>skillScore(c)>0).slice(0,3);
  const site=clanInfo?.territorySites?.find(s=>s.id===destination);
  const [isFirstLoad, setIsFirstLoad] = useState<boolean>(true);

  async function reset() {
    setSelectedCats([]);
    setDestination(undefined);
    setPatrolError("");
    setDeclined(false);
    setResultText("");
    setPatrolText("");
    setScreenState("start");
    setPatrolArtUrl("");

    await clangenRunner.cancelPendingPatrols();
    const cats = await clangenRunner.getPatrollableCats();
    const info = await clangenRunner.getClanInfo();

    setPossibleCats(cats);
    setClanInfo(info);
    const preset=sessionStorage.getItem("deputy-next-patrol");
    if(preset){sessionStorage.removeItem("deputy-next-patrol");try{const p=JSON.parse(preset);setSelectedCats(p.members.filter((id:string)=>cats.some(c=>c.ID===id)).slice(0,6));setPatrolType(p.type);}catch(e){console.error(e);}}
  }

  useEffect(() => {
    reset().catch(e=>setPatrolError(String(e))).finally(()=>setIsFirstLoad(false));
  }, []);

  useEffect(() => {
    document.title = "Patrols | ClanGen Simulator";
  }, []);

  async function startPatrol() {
    if(busy)return;
    setBusy(true);
    try {
      const p = await clangenRunner.startPatrol(selectedCats, patrolType, destination);
      setPatrolArtUrl(getPatrolArtPath(patrolType, p.patrolArt));
      setPatrolText(p.text);
      setCanAntagonize(p.canAntagonize);
      setPatrolUuid(p.uuid);
      setResultText("");
      setScreenState("in-progress");
    } catch (exception) {
      await reset();
      setPatrolError("Could not start patrol: "+String(exception));
    } finally {setBusy(false);}
  }

  async function endPatrol(action: PatrolAction) {
    if(busy)return;
    setBusy(true);
    try {
      const [outcomeText, outcomeResult, art] =
        await clangenRunner.finishPatrol(patrolUuid, action);
      // outcome art is used rarely
      if (art) {
        setPatrolArtUrl(getPatrolArtPath(null, art));
      }
      setPatrolText(outcomeText);
      setResultText(outcomeResult);
      setDeclined(action==="decline");
      setScreenState("wrap-up");
      setPatrolError("");
      try {setClanInfo(await clangenRunner.getClanInfo());} catch(e) {console.error(e);}
    } catch (exception: any) {
      setPatrolError("Could not finish the patrol: "+String(exception)+". Return to patrol selection to refresh available cats.");
    } finally {setBusy(false);}
  }

  if (isFirstLoad) {
    return (
      <BasePage crumbs={crumbs}>
        <p style={{ height: "500px" }}>{tr("Loading...")}</p>
      </BasePage>
    );
  }

  if (possibleCats.length <= 0 && screenState==="start") {
    return (
      <BasePage crumbs={crumbs}>
        {patrolError&&<p role="alert">{patrolError} <button onClick={()=>reset().catch(e=>setPatrolError(String(e)))}>{tr("Retry")}</button></p>}
        <img style={{ imageRendering: "pixelated" }} src={confusedCat}></img>

        <p>{tr("No cats in the Clan can currently patrol. Cats without major injuries or illnesses can patrol once every moon.")}</p>
      </BasePage>
    );
  }

  return (
    <BasePage crumbs={crumbs}>
      <h2>Territory &amp; Patrols</h2><p><Link to="/deputy">{tr("Deputy assignments & presets")}</Link></p>
      {clanInfo && clanInfo.gameMode !== "classic" && <div className="manage-summary"><div>{tr("Current food")}<strong>{clanInfo.freshkill}</strong></div><div>{tr(clanInfo.gameMode==="dawn"?"Daily food required":"Required food")}<strong>{clanInfo.requiredFreshkill}</strong></div>{clanInfo.gameMode==="dawn"&&<><div>{tr("Weekly requirement")}<strong>{(clanInfo.requiredFreshkill??0)*7}</strong></div><div>{tr("Moon requirement")}<strong>{(clanInfo.requiredFreshkill??0)*30}</strong></div></>}</div>}
      {screenState==="start" && <>
      <section className="manage-section" style={{padding:12,borderRadius:12,background:"#293e32",color:"#f0eedc"}}>
        <h3 style={{marginTop:0}}>Clan territory · {clanInfo?.territorySites?.filter(s=>s.known).length??0}/{clanInfo?.territorySites?.length??0} discovered</h3>
        <div style={{position:"relative",width:"100%",aspectRatio:"4 / 5",maxWidth:560,margin:"auto",overflow:"hidden",borderRadius:12,border:"2px solid #89916a",background:"#687c4d"}}>
          <svg viewBox="0 0 360 450" aria-hidden="true" style={{position:"absolute",inset:0,width:"100%",height:"100%"}}>
            <rect width="360" height="450" fill="#687c4d"/>
            <path d="M0 0H190L165 100 80 180 0 150Z" fill="#405c3b"/>
            <path d="M230 0H360V155L300 120Z" fill="#8d8c72"/>
            <path d="M0 285Q110 230 165 320T360 360V450H0Z" fill="#82945a"/>
            <path d="M300 -20Q220 65 285 130T260 260Q205 330 290 470" stroke="#3f6970" strokeWidth="29" fill="none"/>
            <path d="M300 -20Q220 65 285 130T260 260Q205 330 290 470" stroke="#83b0b1" strokeWidth="17" fill="none"/>
            <path d="M180 225L65 60M180 225L170 48M180 225L310 70M180 225L65 160M180 225L300 175M180 225L65 290M180 225L170 345M180 225L305 300M180 225L65 405M180 225L300 405" stroke="#c2b48a" strokeWidth="4" strokeDasharray="7 5" fill="none" opacity=".7"/>
            {Array.from({length:95},(_,i)=>{const x=9+(i*71)%342,y=10+(i*53)%430;return <g key={i} opacity=".65"><rect x={x-1} y={y+3} width="3" height="7" fill="#66543a"/><path d={`M${x} ${y-11}l-7 15h14Z`} fill={i%3===0?"#2c4934":"#49643c"}/></g>;})}
            <ellipse cx="180" cy="225" rx="40" ry="30" fill="#b4a77b" stroke="#43543b" strokeWidth="5"/>
            <path d="M158 229l12-20 12 20zM181 235l13-23 13 23z" fill="#765b3d" stroke="#4d4933"/>
          </svg>
          <div style={{position:"absolute",left:"50%",top:"50%",transform:"translate(-50%,-50%)",textAlign:"center",fontWeight:700,color:"#fff",textShadow:"0 1px 4px #000",pointerEvents:"none"}}>🏕️<br/>Camp</div>
          {clanInfo?.territorySites?.map((site,i)=>{const positions=[[18,13],[83,39],[18,64],[47,11],[86,15],[18,36],[47,77],[18,90],[84,67],[83,90]];const [x,y]=positions[i]??[50,50];return <button key={site.id} disabled={busy||clanInfo.gameMode==="dawn"} aria-label={site.name+" "+site.kind} aria-pressed={destination===site.id} onClick={()=>{setDestination(site.id);setPatrolType(site.kind as PatrolType);}} style={{position:"absolute",left:x+"%",top:y+"%",transform:"translate(-50%,-50%)",width:"29%",minHeight:48,padding:3,whiteSpace:"normal",fontSize:"clamp(10px,2.7vw,13px)",lineHeight:1.15,background:destination===site.id?"#d6e7a5":site.known?"#314a35e8":"#26352de8",color:destination===site.id?"#17251b":"#fff",border:destination===site.id?"2px solid #fff":"1px solid #a4ad83",borderRadius:site.known?10:22,boxShadow:"0 2px 5px #17251b88"}}><span style={{fontSize:19}}>{site.known?({woodland:"🌲",riverbank:"🌊",meadow:"🌿",barn:"🏚️",cliffs:"⛰️",foxden:"🦊",oak:"🌳",thicket:"🌱",hollow:"🍂",spring:"💧"} as Record<string,string>)[site.id]:"❔"}</span><br/>{site.known?site.name:"Unknown"}<br/><small>{site.known?`${site.visits??0} visits`:site.kind==="med"?"Herbs":site.kind}</small></button>;})}
        </div>
        <div className="patrol-site-info"><strong>{site?(site.known?site.name:"Unexplored location"):"General patrol"}</strong><p>{site?`${site.kind==="med"?"Herb gathering":site.kind} · ${site.known?`${site.visits??0} visits`:"Not yet discovered"}`:"Choose a site or send a general patrol."}</p>{site?.known&&site.lastVisit!=null&&<small>Last visit: Moon {site.lastVisit}</small>}</div>
        <button disabled={busy} onClick={()=>setDestination(undefined)}>General patrol</button>
      </section>
      <details className="manage-section"><summary>{tr("Patrol information")}</summary><p>{tr("Medicine cats and their apprentices automatically turn a patrol into a herb gathering patrol. Editing a participating cat ends its patrol.")}</p><p><Link to="/skills">{tr("Skill rankings")}</Link> · <Link to="/training">{tr("Apprentice training")}</Link></p></details>
      <details className="manage-section"><summary>{tr("Mentor & apprentice pairs")} ({allPairs.length})</summary>
      <fieldset disabled={disabled}>
        <legend>{tr("Mentor & apprentice pairs")}</legend>
        {allPairs.map(({cat:c,mentor:m,temporary})=>{
          const both=selectedCats.includes(c.ID)&&selectedCats.includes(m.ID);
          const next=Array.from(new Set([...selectedCats,c.ID,m.ID]));
          return <div key={c.ID} style={{display:"flex",alignItems:"center",justifyContent:"space-between",gap:8,padding:"6px 0"}}>
            <span>{m.name.display} &amp; {c.name.display}{temporary&&<><br/><small>{tr("Substitute mentor")} · {c.mentor?.name.display} {tr("unwell")}</small></>}</span>
            <button disabled={!both&&next.length>6} onClick={()=>setSelectedCats(both?selectedCats.filter(id=>id!==c.ID&&id!==m.ID):next)}>{tr(both?"Remove pair":"Add pair")}</button>
          </div>;
        })}
        {!allPairs.length&&<p>{tr("No available pairs. See Training for unavailable apprentices.")}</p>}
        {possibleCats.filter(c=>c.mentorUnwell&&!substitutes.some(p=>p.cat.ID===c.ID)).map(c=><p key={c.ID}><small>{c.name.display}: {tr("mentor unwell; no free substitute available.")}</small></p>)}
      </fieldset></details>
      <section className="manage-section patrol-recommendations"><h3>Suggested patrol members</h3><small>Ranked by recorded relevant skills, not guaranteed success.</small>{recommended.map(c=><div className="patrol-suggestion" key={c.ID}><Link to={"/cats/"+c.ID}><CatDisplay cat={c} w="40px" h="40px"/>{c.name.display}</Link><small>Skill average {Math.round(skillScore(c))}</small><button disabled={busy||(!selectedCats.includes(c.ID)&&selectedCats.length>=6)} onClick={()=>setSelectedCats(old=>old.includes(c.ID)?old.filter(id=>id!==c.ID):[...old,c.ID])}>{selectedCats.includes(c.ID)?"Remove":"Add"}</button></div>)}{!recommended.length&&<p>No recorded matching skills available.</p>}<button disabled={busy||selectedCats.length>=6||!allPairs.some(p=>new Set([...selectedCats,p.cat.ID,p.mentor.ID]).size<=6&&(!selectedCats.includes(p.cat.ID)||!selectedCats.includes(p.mentor.ID)))} onClick={()=>{const p=allPairs.find(p=>new Set([...selectedCats,p.cat.ID,p.mentor.ID]).size<=6&&(!selectedCats.includes(p.cat.ID)||!selectedCats.includes(p.mentor.ID)));if(p)setSelectedCats(old=>Array.from(new Set([...old,p.cat.ID,p.mentor.ID])));}}>Add available mentor pair</button></section>
      <details className="manage-section" open><summary>{tr("Choose cats")} ({selectedCats.length}/6)</summary><fieldset disabled={disabled}>
        <legend>{tr("Cats")}</legend>
        <CatSearch
          catsToSearch={possibleCats}
          catsPerPage={16}
          maxSelection={6}
          selectedCats={selectedCats}
          setSelectedCats={setSelectedCats}
        />
      </fieldset></details>

      <fieldset>
        <legend>{tr("Patrol Group")}</legend>
        {selectedCats.length === 0 && <>{tr("This patrol group is empty.")}</>}
        {selectedCats.length !== 0 && (
          <div className="selected-cats-list">
            {possibleCats
              .filter((cat) => cat && selectedCats.find((id) => id == cat.ID)) // sometimes cat doesn't exist?
              .map((cat, index) => {
                return (
                  <div className="cat" key={index}>
                    <CatDisplay cat={cat} w="50px" h="50px" />
                    <Link to={"/cats/"+cat.ID}>{cat.name.display}</Link><small>{(cat.specializedSkills??[]).filter(s=>relevant.test(s.name.toLowerCase())).map(s=>s.name+" "+s.level).join(" · ")}</small><button onClick={()=>setSelectedCats(old=>old.filter(id=>id!==cat.ID))}>Remove</button>{(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy!=null&&<div><progress max={100} value={(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy}/><small> {tr("Energy")} {(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy}/100</small><div><small>{Object.entries({hunting:2,border:2,training:1,med:2}).filter(([k])=>cat.status.startsWith("medicine cat")?k==="med":k!=="med").map(([k,n])=>tr(k)+": "+(n-((cat as typeof cat & {dawnPatrols?:Record<string,number>}).dawnPatrols?.[k]||0))+"/"+n).join(" · ")}</small></div></div>}
                    <div className="cat-search-select-status">{tr(cat.status)}</div>
                  </div>
                );
              })}
          </div>
        )}
      </fieldset>

      <fieldset>
        <legend>{tr("Patrol Type")}</legend>
        <div className="radio-row">
          <input
            tabIndex={0}
            id="hunt-radio"
            name="patrol-type"
            type="radio"
            disabled={disabled}
            checked={patrolType === "hunting"}
            onChange={() => {setDestination(undefined);setPatrolType("hunting");}}
          />
          <label htmlFor="hunt-radio">{tr("Hunting")}</label>
        </div>

        <div className="radio-row">
          <input
            tabIndex={0}
            id="bord-radio"
            name="patrol-type"
            type="radio"
            disabled={disabled}
            checked={patrolType === "border"}
            onChange={() => {setDestination(undefined);setPatrolType("border");}}
          />
          <label htmlFor="bord-radio">{tr("Border")}</label>
        </div>

        <div className="radio-row">
          <input
            tabIndex={0}
            id="train-radio"
            name="patrol-type"
            type="radio"
            disabled={disabled}
            checked={patrolType === "training"}
            onChange={() => {setDestination(undefined);setPatrolType("training");}}
          />
          <label htmlFor="train-radio">{tr("Training")}</label>
        </div>
      </fieldset>

      </>}
      {screenState!=="start"&&<p><b>{tr("Patrol group:")}</b> {possibleCats.filter(c=>selectedCats.includes(c.ID)).map(c=>c.name.display).join(", ")}</p>}

      {patrolArtUrl && (
        <img
          height={300}
          style={{ imageRendering: "pixelated" }}
          src={patrolArtUrl}
        ></img>
      )}

      {patrolError&&<p role="alert">{patrolError} <button disabled={busy} onClick={()=>reset().catch(e=>setPatrolError(String(e)))}>{tr("Return to patrol selection")}</button></p>}
      {declined&&<h3>{tr("Patrol declined")}</h3>}
      <p>{formatText(patrolText)}</p>

      {resultText&&<section className="manage-section patrol-result"><h3>Patrol outcome</h3><div style={{whiteSpace:"pre-wrap"}}>{formatText(resultText)}</div></section>}

      {screenState === "start" && (
        <div className="patrol-launch"><p><strong>{selectedCats.length}/6 cats</strong> · {effectiveType==="med"?"Herb gathering":effectiveType} · {site?(site.known?site.name:"Unexplored location"):"General patrol"}</p>
          <button
            tabIndex={0}
            disabled={busy || selectedCats.length == 0}
            onClick={startPatrol}
          >{tr("Start Patrol")}</button>
        </div>
      )}

      {screenState === "in-progress" && !patrolError && (
        <div className="button-row">
          <button tabIndex={0} disabled={busy} onClick={() => endPatrol("proceed")}>{tr("Proceed")}</button>
          <button tabIndex={0} disabled={busy} onClick={() => endPatrol("decline")}>{tr("Decline")}</button>
          {canAntagonize && (
            <button tabIndex={0} disabled={busy} onClick={() => endPatrol("antag")}>{tr("Antagonize")}</button>
          )}
        </div>
      )}

      {screenState === "wrap-up" && (
        <>
          <button tabIndex={0} onClick={()=>reset().catch(e=>setPatrolError(String(e)))}>
            {tr(declined?"Return to patrol selection":"New Patrol")}
          </button>
        </>
      )}
    </BasePage>
  );
}

export default PatrolsPage;
