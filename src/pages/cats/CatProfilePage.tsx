import {tr} from "../../language";
import { Cat, Relationship, Condition, Family } from "../../python/types";
import { clangenRunner } from "../../python/clangenRunner";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { TbExclamationCircleFilled, TbPencil } from "react-icons/tb";
import { TbFileAlert } from "react-icons/tb";
import { TbCaretRightFilled, TbCaretLeftFilled } from "react-icons/tb";
import CatDisplay from "../../components/CatDisplay";
const tabs=["Overview","Skills","Family","Social","Personality","History","Management"];
import BasePage from "../../layout/BasePage";

import "../../styles/cat-profile-page.css";
import RelationshipsDisplay from "../../components/RelationshipDisplay";
import ConditionsDisplay from "../../components/ConditionsDisplay";
import FamilyDisplay from "../../components/FamilyDisplay";
import { getCatLocationBreadcrumb } from "../../utils";
import useClanInfo from "../../hooks/useClanInfo";

function CatProfilePage() {
  const [tab,setTab]=useState(()=>{const v=localStorage.getItem("profile-tab")||"Overview";return tabs.includes(v)?v:"Overview";});
  const [favorites,setFavorites]=useState<string[]>([]);
  const [favoriteBusy,setFavoriteBusy]=useState(false);
  const [favoriteError,setFavoriteError]=useState("");
  const [cat, setCat] = useState<Cat>();
  const [relationships, setRelationships] = useState<Relationship[]>();
  const [conditions, setConditions] = useState<Condition[]>();
  const [neighbourCats, setNeighbourCats] = useState<[string, string]>([
    "-1",
    "-1",
  ]);
  const [ceremony, setCeremony] = useState<string>();
  const [notes, setNotes] = useState<string>();
  const [family, setFamily] = useState<Family>();
  const showExp=typeof localStorage!=="undefined"&&localStorage.getItem("show-exp-value")!==null;

  const query = useClanInfo();
  const clanInfo = query.data;

  const params = useParams();
  const catID = params.id as string;

  useEffect(()=>{void clangenRunner.getFavorites().then(setFavorites).catch(console.error);try{const old=JSON.parse(localStorage.getItem("recent-cat-ids")||"[]") as string[];localStorage.setItem("recent-cat-ids",JSON.stringify([catID,...old.filter(x=>x!==catID)].slice(0,12)));}catch{}},[catID]);
  useEffect(() => {
    let current=true;
    setCat(undefined);setRelationships(undefined);setConditions(undefined);setFamily(undefined);setNotes(undefined);setCeremony(undefined);setNeighbourCats(["-1","-1"]);
    clangenRunner.getCat(catID).then(c=>{if(!current)return;setCat(c);if(c){document.title=`${c.name.display} | ClanGen Simulator`;if(!c.dead&&c.status==="leader")clangenRunner.getLeaderCeremony().then(v=>{if(current)setCeremony(v);}).catch(console.error);}}).catch(console.error);
    clangenRunner.getRelationships(catID).then(v=>{if(current)setRelationships(v);}).catch(console.error);
    clangenRunner.getConditions(catID).then(v=>{if(current)setConditions(v);}).catch(console.error);
    clangenRunner.getPrevAndNextCats(catID).then(v=>{if(current)setNeighbourCats(v);}).catch(console.error);
    clangenRunner.getCatNotes(catID).then(v=>{if(current)setNotes(v);}).catch(console.error);
    clangenRunner.getFamily(catID).then(v=>{if(current)setFamily(v);}).catch(console.error);
    return ()=>{current=false;};
  }, [catID]);

  let crumbs = undefined;
  if (cat) {
    let location = "???";
    let href = "/cats";
    if (cat.dead) {
      location = "StarClan";
      href = "/cats?category=starclan";
      if (cat.inDarkForest) {
        location = "Dark Forest";
        href = "/cats?category=dark_forest";
      }
      if (cat.outside) {
        location = "Unknown";
        href = "/cats?category=unknown_residence";
      }
    } else if (cat.outside) {
      location = "Cats Outside the Clan";
      href = "/cats?category=outside_cats";
    } else {
      if (clanInfo) {
        location = clanInfo.name;
      }
    }

    crumbs = [
      {
        url: "/",
        label: "Home",
      },
      {
        url: "/cats",
        label: "Cats",
      },
      getCatLocationBreadcrumb(cat, clanInfo),
      {
        url: `/cats/${catID}`,
        label: cat.name.display,
      },
    ];
  }

  return (
    <BasePage crumbs={crumbs}>
      {cat && (
        <>
          <div>
            <h2 className="cat-profile__header">{cat.name.display}</h2> #
            {cat.ID}
            <Link
              to={`/cats/${catID}/edit`}
              className="icon-button"
              tabIndex={0}
            >
              <TbPencil size={25} />
            </Link>
            <Link
              to={`/cats/${catID}/edit/dangerous`}
              className="icon-button"
              tabIndex={0}
            >
              <TbFileAlert size={25} />
            </Link>
            <div>{cat.thought}</div>
            {cat.prisonerClan && <p>Prisoner of {cat.prisonerClan}Clan — <Link to="/other-clans">Review prisoner</Link></p>}
            {cat.pendingRecruit && <p>Temporary visitor — awaiting approval. <Link to="/cats?category=pending_recruits">Review recruitment</Link></p>}
          </div>
          <div className="cat-identity-row">
            <CatDisplay cat={cat} w="100px" h="100px" />
            <div className="cat-identity"><strong>{cat.careerRole??(cat.queenDuty?"queen":cat.status)}</strong><div>{cat.moons} moons · {cat.gender} · {cat.trait}</div><div>{cat.dead?(cat.outside?"Deceased · Unknown residence":cat.inDarkForest?"Deceased · Dark Forest":"Deceased · StarClan"):conditions===undefined?"Checking health…":conditions.length?conditions.length+" recorded conditions":"No recorded conditions"}</div>{cat.lives!=null&&<div>{cat.lives} lives remaining</div>}<button disabled={favoriteBusy} aria-pressed={favorites.includes(catID)} onClick={async()=>{setFavoriteBusy(true);setFavoriteError("");try{await clangenRunner.toggleFavorite(catID);setFavorites(await clangenRunner.getFavorites());}catch{setFavoriteError("Could not update favorite.");}finally{setFavoriteBusy(false);}}}>{favorites.includes(catID)?"★ Favorited":"☆ Favorite"}</button>{favoriteError&&<p role="alert">{favoriteError}</p>}</div>
          </div>

          <div
            className="next-prev"
            style={{
              display:
                neighbourCats[0] === "-1" && neighbourCats[1] === "-1"
                  ? "none"
                  : "flex",
              height: "auto",
            }}
          >
            <div
              style={{
                marginRight: "auto",
                visibility: neighbourCats[0] === "-1" ? "hidden" : "visible",
              }}
            >
              <Link
                tabIndex={0}
                style={{ display: "inline-block" }}
                className="btn next-prev__button"
                to={`/cats/${neighbourCats[0]}`}
              >
                <TbCaretLeftFilled />
              </Link>
            </div>
            <div
              style={{
                marginLeft: "auto",
                visibility: neighbourCats[1] === "-1" ? "hidden" : "visible",
              }}
            >
              <Link
                tabIndex={0}
                style={{ display: "inline-block" }}
                className="btn next-prev__button"
                to={`/cats/${neighbourCats[1]}`}
              >
                <TbCaretRightFilled />
              </Link>
            </div>
          </div>
          <div className="profile-tabs" role="group" aria-label="Profile sections">{tabs.map(t=><button key={t} aria-pressed={tab===t} onClick={()=>{setTab(t);localStorage.setItem("profile-tab",t);}}>{t}</button>)}</div><div className="cat-profile-sections" key={catID}>
<details className="profile-group" hidden={tab!=="Overview"}><summary>Emotional care ({(cat.emotionalCare??[]).filter(x=>x.recovery<100).length} active)</summary><div className="profile-group-content">{(cat.emotionalCare??[]).length?(cat.emotionalCare??[]).map((x,i)=><div key={i}><strong>{x.kind}</strong> · {x.recovery===100?"Recovered":x.recovery+"% recovery"}<progress value={x.recovery} max={100} style={{width:"100%"}}/><small>{x.sessions} sessions · Moon {x.moon}</small><details><summary>Cause</summary>{x.cause}</details></div>):<p>No recorded emotional care cases.</p>}</div></details><details className="profile-group" open hidden={tab!=="Overview"}><summary>Health & wellbeing{!!conditions?.length&&<span className="profile-condition-count"> · {conditions.length} active</span>}</summary><div className="profile-group-content">
          <div>
            <details className="manage-section" open>
              <summary>
                Conditions
                {conditions && conditions.length > 0 && (
                  <TbExclamationCircleFilled />
                )}
              </summary>

              <div className="details-content">
                <ConditionsDisplay conditions={conditions} />
              </div>
            </details>
          </div>
</div></details>
<details className="profile-group" open hidden={tab!=="Skills"}><summary>Skills & duties</summary><div className="profile-group-content">
          <div><details className="manage-section" open>
        <summary>Skills &amp; natural aptitude</summary>
        <div className="details-content" style={{minWidth:0}}>
          <p><b>Experience:</b> {cat.experienceLevel}{showExp&&" ("+cat.experience+")"}</p><p><b>Natural skills:</b> {cat.skillString}</p>
          {!!cat.specializedSkills?.length&&<small>Learned skill (0–100) is separate from natural learning speed.</small>}
          {cat.specializedSkills?.filter(s=>s.level>0).map(s=><div key={s.name} style={{marginTop:".65em"}}><b>{s.name}{s.level>=80 ? " — specialist" : s.specialty ? " — training focus" : ""}</b><div>{s.level}/100 · {s.aptitude} ({s.multiplier}×)</div><progress aria-label={s.name+" skill"} value={s.level} max={100} style={{width:"100%"}}/></div>)}
        </div>
      </details></div>
          {(cat.mentor||cat.apprentices.length>0||cat.formerApprentices.length>0)&&<details className="manage-section"><summary>Mentorship &amp; apprentices</summary><div className="details-content">
            {cat.mentor&&<p><b>Mentor:</b> <Link to={`/cats/${cat.mentor.ID}`}>{cat.mentor.name.display}</Link></p>}
            {[[ "Current apprentices",cat.apprentices] as const,["Former apprentices",cat.formerApprentices] as const].map(([label,list])=>list.length>0&&<p key={label}><b>{label} ({list.length}):</b> {list.map((c,i)=><span key={c.ID}>{i>0?", ":""}<Link to={`/cats/${c.ID}`}>{c.name.display}</Link></span>)}</p>)}
          </div></details>}
          {cat.development?.assessmentDetails && <div><details className="manage-section" key={catID+"-assessment"}><summary>Apprentice assessment</summary><div className="details-content"><p>{cat.development.assessmentDetails.ready?"Skill requirements met":"Still training"} · Minimum age 10 moons; native experience requirements also apply.</p>{cat.development.assessmentDetails.requirements.map(s=><p key={s.name}>{s.name}: {s.level}/{s.required} — {s.level>=s.required?"Met":"Needs practice"}</p>)}{cat.development.assessmentDetails.last&&<p>Last assessment: {cat.development.assessmentDetails.last.result} (Moon {cat.development.assessmentDetails.last.moon})</p>}</div></details></div>}
</div></details>
<details className="profile-group" open hidden={tab!=="Social"&&tab!=="Family"}><summary>{tab==="Family"?"Family":"Social relationships"}</summary><div className="profile-group-content">
          <div>
            <details className="manage-section" open hidden={tab!=="Social"}>
              <summary>{tr("Relationships")}</summary>
              <div className="details-content">
                <RelationshipsDisplay key={catID} relationships={relationships} cat={cat} />
              </div>
            </details>
          </div>
          <div>
            <details className="manage-section" open hidden={tab!=="Family"}>
              <summary>Family &amp; mates{cat.generation!=null?` · Gen ${cat.generation}`:""}</summary>
              <div className="details-content">
                {cat.parenthood&&<p>Desire for kits: {cat.parenthood.desire}/100 · Preferred family: {cat.parenthood.preference} · Children: {cat.parenthood.children}</p>}<p><b>Mates:</b> {cat.mates.length?cat.mates.map((c,i)=><span key={c.ID}>{i>0?", ":""}<Link to={`/cats/${c.ID}`}>{c.name.display}</Link></span>):"None"}</p>
                {cat.fertility&&<p><b>Fertility:</b> {cat.fertility} ({cat.fertilityMultiplier}×)</p>}
                {!!cat.parents.length&&<p><b>Parents:</b> {cat.parents.map((c,i)=><span key={c.ID}>{i>0?", ":""}<Link to={`/cats/${c.ID}`}>{c.name.display}</Link></span>)}</p>}
                {family && <FamilyDisplay key={catID} family={family} cat={cat} />}
              </div>
            </details>
          </div>
</div></details>
<details className="profile-group" open hidden={tab!=="Personality"}><summary>Personality & background</summary><div className="profile-group-content">
          {cat.development && <div><details className="manage-section" key={catID+"-development"}>
            <summary>Life &amp; personality</summary>
            <div className="details-content">
              {cat.individuality&&<><h4>Individual traits</h4><p>{cat.individuality.secondary.join(", ")}</p>{Object.entries(cat.individuality.axes).map(([k,v])=><p key={k}>{k}: {v}/100</p>)}<h4>Personal beliefs</h4>{Object.entries(cat.individuality.beliefs).map(([k,v])=><p key={k}>{k}: {v}/100</p>)}</>}<h4>Emotions</h4>
              {Object.entries(cat.development.emotions).map(([k,v])=><div key={k}>{k}: {v}/100<progress value={v} max={100} aria-label={k} style={{width:"100%"}}/></div>)}
              <h4>Work preferences &amp; career</h4>
              <p>Enjoys: {cat.development.enjoys} · Dislikes: {cat.development.dislikes}</p>
              <p>Career ambition: {cat.development.career??"not yet chosen"}{cat.development.career&&(" · "+(cat.development.careerAchieved?"achieved":cat.development.careerProgress+"/85"))}</p>
              <h4>{tr("Parenting")}</h4><p>Parenting style: {cat.development.parenting}</p>
              <p>Upbringing: {cat.development.upbringing.support} supportive, {cat.development.upbringing.pressure} pressured, {cat.development.upbringing.neglect} neglected parent-moons</p>
              <h4>Fears</h4>{Object.keys(cat.development.fears).length?Object.entries(cat.development.fears).map(([k,v])=><p key={k}>{k}: {v}/100</p>):<p>No recorded fears.</p>}
            </div></details></div>}
          <details className="manage-section"><summary>Background &amp; ambitions</summary><div className="details-content">
            <p><b>Backstory:</b> {cat.backstory}</p>
            <p><b>Generation:</b> {cat.generation!=null?`Generation ${cat.generation}`:"Unknown / not established"}</p>
            <p><b>Life ambition:</b> {cat.ambition||"Not yet assigned"}{cat.ambitionProgress&&" — "+cat.ambitionProgress}</p>
            <p><b>Reputation:</b> {cat.reputationLabels?.join(", ")||"Not yet established"}</p>
            {cat.nameOrigin&&<><h4>Name meaning</h4><p>{cat.nameOrigin.text}</p><p>Named at Moon {cat.nameOrigin.moon} · {cat.nameOrigin.kind==="remembrance"?"Remembrance":"Parental hope"}</p>{cat.name.prefix!==cat.nameOrigin.prefix&&<p>Original prefix: {cat.nameOrigin.prefix}</p>}<p><Link to={`/cats/${cat.nameOrigin.parentID}`}>Parent who chose the name</Link>{cat.nameOrigin.sourceID&&<> · <Link to={`/cats/${cat.nameOrigin.sourceID}`}>Namesake</Link></>}</p></>}
          </div></details>
          {cat.conduct&&<details className="manage-section"><summary>Beliefs &amp; conduct ({cat.conduct.cases.length} records)</summary><div className="details-content">{Object.entries(cat.conduct.beliefs).map(([k,v])=><div key={k}>{k}: {v}/100 <progress value={v} max={100} style={{width:"100%"}}/></div>)}{cat.conduct.cases.map(c=><p key={c.id}><b>{c.offense}</b> · Moon {c.moon} · {c.visibility} · {c.status}<br/>{c.guilty?"Remorse: "+c.remorse:"False accusation"} · {c.punishment||"No punishment"}{c.until!=null&&" until moon "+c.until}</p>)}<Link to="/justice">Justice records</Link></div></details>}
</div></details>
<details className="profile-group" open hidden={tab!=="History"&&tab!=="Management"}><summary>History & records</summary><div className="profile-group-content">
          {cat.development && <div><details className="manage-section" open hidden={tab!=="History"} key={catID+"-memories"}><summary>Personal memories ({cat.development.memories.length})</summary><div className="details-content">{!cat.development.memories.length&&<p>No recorded memories yet.</p>}{[...cat.development.memories].reverse().map((m,i)=><p key={i}>Moon {m.moon} · Age {m.age}: {m.text} ({m.kind})</p>)}</div></details></div>}
          {tab==="Management"&&<p><Link to={`/cats/${catID}/edit`}>Edit cat & notes</Link> · <Link to={`/cats/${catID}/edit/dangerous`}>Advanced editing</Link></p>}{notes && (
            <div>
              <details className="manage-section" open hidden={tab!=="Management"}>
                <summary>Notes</summary>
                <div className="details-content">
                  {notes.split("\n").map((line) => (
                    <>
                      {line}
                      <br />
                    </>
                  ))}
                </div>
              </details>
            </div>
          )}
          {ceremony && (
            <div>
              <details className="manage-section" hidden={tab!=="History"}>
                <summary>Leadership Ceremony</summary>
                <div className="details-content">
                  {ceremony.split("<br><br>").map((line) => (
                    <p>{line}</p>
                  ))}
                </div>
              </details>
            </div>
          )}
</div></details>
          </div>
        </>
      )}
    </BasePage>
  );
}

export default CatProfilePage;
