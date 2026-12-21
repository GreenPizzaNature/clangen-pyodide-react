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
        <div style={{display:"grid",gridTemplateColumns:"repeat(3,minmax(0,1fr))",gap:8}}>
          <div style={{padding:8,textAlign:"center",border:"1px solid #849675",borderRadius:8}}>🏕️<br/>Camp</div>
          {clanInfo?.territorySites?.map(site=><button key={site.id} disabled={busy||clanInfo.gameMode==="dawn"} aria-pressed={destination===site.id} onClick={()=>{setDestination(site.id);setPatrolType(site.kind as PatrolType);}} style={{minHeight:78,padding:6,whiteSpace:"normal",background:destination===site.id?"#b9d49a":site.known?"#50684b":"#34473e",color:destination===site.id?"#17251b":"#fff",border:"1px solid #849675",borderRadius:8}}>{site.known?({woodland:"🌲",riverbank:"🌊",meadow:"🌿",barn:"🏚️",cliffs:"⛰️",foxden:"🦊",oak:"🌳",thicket:"🌱",hollow:"🍂",spring:"💧"} as Record<string,string>)[site.id]:"❔"}<br/>{site.name}<br/><small>{site.known?`${site.visits??0} visits`:site.kind==="med"?"Herb exploration":site.kind+" exploration"}</small></button>)}
        </div>
        <p><small>{destination?`Destination: ${clanInfo?.territorySites?.find(s=>s.id===destination)?.name}`:"Choose a site or send a general patrol."}</small></p>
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
                    <div>{cat.name.display}</div>{(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy!=null&&<div><progress max={100} value={(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy}/><small> {tr("Energy")} {(cat as typeof cat & {dawnEnergy?:number}).dawnEnergy}/100</small><div><small>{Object.entries({hunting:2,border:2,training:1,med:2}).filter(([k])=>cat.status.startsWith("medicine cat")?k==="med":k!=="med").map(([k,n])=>tr(k)+": "+(n-((cat as typeof cat & {dawnPatrols?:Record<string,number>}).dawnPatrols?.[k]||0))+"/"+n).join(" · ")}</small></div></div>}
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

      <p>{formatText(resultText)}</p>

      {screenState === "start" && (
        <div>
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
