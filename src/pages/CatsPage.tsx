import {tr} from "../language";
import { clangenRunner } from "../python/clangenRunner";
import { Link, useSearchParams } from "react-router";
import CatDisplay from "../components/CatDisplay";
import { useEffect, useState } from "react";
import BasePage from "../layout/BasePage";

import "../styles/cats-page.css";
import { Cat } from "../python/types";
import useClanInfo from "../hooks/useClanInfo";

const crumbs = [
  {
    url: "/",
    label: "Home",
  },
  {
    url: "/cats",
    label: "Cats",
  },
];

type ScreenState =
  | "starclan"
  | "dark_forest"
  | "clan_cats"
  | "pending_recruits"
  | "outside_parents"
  | "outside_cats"
  | "unknown_residence";
const displayRole = (cat: Cat) => cat.careerRole ?? (cat.queenDuty ? "queen" : cat.status);
const selectedButtonClass = "btn-primary";
const deselectedButtonClass = "btn-secondary";

function CatsPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const [cats, setCats] = useState<Cat[]>([]);
  const [busy, setBusy] = useState(false);
  const [nameSearch,setNameSearch]=useState("");
  const [roleFilter,setRoleFilter]=useState("all");
  const [sort,setSort]=useState("default");
  const [error, setError] = useState("");
  const pendingCount = cats.filter(c => c.pendingRecruit && !c.dead).length;
  async function decide(id: string, accept: boolean) {
    if (busy) return;
    setBusy(true); setError("");
    try { await clangenRunner.decideRecruitment(id, accept); setCats(await clangenRunner.getCats()); }
    catch (e) { console.error(e); setError("Could not complete recruitment. Refresh and try again."); }
    finally { setBusy(false); }
  }
  const query = useClanInfo();
  const clanInfo = query.data;

  let showLiving;
  let showDead;
  const [screenState, _setScreenState] = useState<ScreenState>("clan_cats");
  if (screenState === "outside_parents" || screenState === "clan_cats" || screenState === "outside_cats" || screenState === "pending_recruits") {
    showLiving = true;
    showDead = false;
  } else if (
    screenState === "starclan" ||
    screenState === "dark_forest" ||
    screenState === "unknown_residence"
  ) {
    showLiving = false;
    showDead = true;
  }

  useEffect(() => {
    document.title = "Cats | ClanGen Simulator";
    clangenRunner.getCats().then((c) => setCats(c));
  }, []);

  useEffect(() => {
    let category = searchParams.get("category") as ScreenState | null;
    if (category === null) {
      category = "clan_cats";
    }
    _setScreenState(category);
  }, [searchParams]);

  function setScreenState(state: ScreenState) {
    _setScreenState(state);
    setRoleFilter("all");setNameSearch("");
    setSearchParams({ category: state });
  }

  return (
    <BasePage crumbs={crumbs}>
      <h2>Cats</h2>
      <p><Link to="/skills">{tr("Compare Clan skills and natural talents")}</Link> · <Link to="/allegiances">Allegiances</Link></p>
      <div className="cats-list__nav">
        <div className="button-row" style={{ marginLeft: "0.25em" }}>
          {showLiving && (
            <>
              <button
                tabIndex={0}
                className={
                  screenState === "clan_cats"
                    ? selectedButtonClass
                    : deselectedButtonClass
                }
                onClick={() => setScreenState("clan_cats")}
              >
                {clanInfo ? clanInfo.name : "Clan"}
              </button>
              <button
                tabIndex={0}
                className={
                  screenState === "outside_cats"
                    ? selectedButtonClass
                    : deselectedButtonClass
                }
                onClick={() => setScreenState("outside_cats")}
              >
                Cats Outside the Clan
              </button>
              <button className={screenState==="outside_parents"?selectedButtonClass:deselectedButtonClass} onClick={()=>setScreenState("outside_parents")}>Outside parents ({cats.filter(c=>c.outsideParentOrigin).length})</button><button tabIndex={0} className={screenState === "pending_recruits" ? selectedButtonClass : deselectedButtonClass} onClick={() => setScreenState("pending_recruits")}>Pending recruits ({pendingCount})</button>
            </>
          )}
          {showDead && (
            <>
              <button
                tabIndex={0}
                className={
                  screenState === "starclan"
                    ? selectedButtonClass
                    : deselectedButtonClass
                }
                onClick={() => setScreenState("starclan")}
              >
                StarClan
              </button>
              <button
                tabIndex={0}
                className={
                  screenState === "dark_forest"
                    ? selectedButtonClass
                    : deselectedButtonClass
                }
                onClick={() => setScreenState("dark_forest")}
              >
                Dark Forest
              </button>
              <button
                tabIndex={0}
                className={
                  screenState === "unknown_residence"
                    ? selectedButtonClass
                    : deselectedButtonClass
                }
                onClick={() => setScreenState("unknown_residence")}
              >
                Unknown
              </button>
            </>
          )}
        </div>

        <div className="cats-list__nav__toggle-living">
          {showDead && (
            <button
              tabIndex={0}
              onClick={() => {
                setScreenState("clan_cats");
              }}
              className="link-button"
            >
              Show living
            </button>
          )}
          {showLiving && (
            <button
              tabIndex={0}
              onClick={() => {
                setScreenState("starclan");
              }}
              className="link-button"
            >
              Show deceased
            </button>
          )}
        </div>
      </div>

      {error && <p role="alert">{error}</p>}
      {screenState === "pending_recruits" && <p>These visitors are awaiting your approval. They are not active Clan members until accepted. {pendingCount === 0 && "No pending recruits."}</p>}
      <div className="manage-filters"><label>{tr("Find cat")}<input type="text" value={nameSearch} onChange={e=>setNameSearch(e.target.value)} placeholder="Name"/></label><label>{tr("Role")}<select value={roleFilter} onChange={e=>setRoleFilter(e.target.value)}><option value="all">{tr("All roles")}</option>{Array.from(new Set(cats.map(displayRole))).sort().map(role=><option key={role} value={role}>{role}</option>)}</select></label><label>{tr("Sort")}<select value={sort} onChange={e=>setSort(e.target.value)}><option value="default">{tr("Clan order")}</option><option value="name">{tr("Name A–Z")}</option><option value="young">{tr("Youngest first")}</option><option value="old">{tr("Oldest first")}</option></select></label></div>
      <div className="cats-list__container">
        <div className="cats-list">
          {[...cats].filter(c=>c.name.display.toLowerCase().includes(nameSearch.trim().toLowerCase())&&(roleFilter==="all"||displayRole(c)===roleFilter)).sort((a,b)=>sort==="name"?a.name.display.localeCompare(b.name.display):sort==="young"?a.moons-b.moons:sort==="old"?b.moons-a.moons:0).map((cat) => {
            if(screenState==="outside_parents"&&!cat.outsideParentOrigin)return null;
            if (screenState === "pending_recruits") {
              if (!cat.pendingRecruit || cat.dead) return null;
              return <div key={cat.ID} className="cat"><Link to={`/cats/${cat.ID}`}><CatDisplay cat={cat} w="75px" h="75px" /><div>{cat.name.display}</div></Link><div>{cat.moons} moons · {cat.trait}</div><div style={{display:"flex",flexWrap:"wrap",gap:".3em"}}><button disabled={busy} onClick={() => decide(cat.ID, true)}>{tr("Accept")}</button><button disabled={busy} onClick={() => decide(cat.ID, false)}>{tr("Decline")}</button></div></div>;
            }
            if (
              screenState === "dark_forest" &&
              (!cat.dead || !cat.inDarkForest)
            ) {
              return;
            } else if (
              screenState === "starclan" &&
              (!cat.dead || cat.inDarkForest || cat.outside)
            ) {
              return;
            } else if (
              screenState === "clan_cats" &&
              (cat.dead || cat.outside)
            ) {
              return;
            } else if (
              screenState === "outside_cats" &&
              (cat.dead || !cat.outside || cat.isDrivenOff || cat.pendingRecruit || cat.prisonerClan)
            ) {
              return;
            } else if (
              screenState === "unknown_residence" &&
              (!cat.dead || cat.inDarkForest || !cat.outside)
            ) {
              return;
            }
            return (
              <Link key={cat.ID} to={`/cats/${cat.ID}`} tabIndex={0}>
                <div className="cat">
                  <CatDisplay cat={cat} w="75px" h="75px" />
                  <div>{cat.name.display}</div>
                  {cat.outsideParentOrigin&&<small>{cat.outsideParentOrigin.clan?cat.outsideParentOrigin.clan+"Clan":cat.outsideParentOrigin.origin}{cat.dead?" · Deceased":""}</small>}
                  {displayRole(cat)!==cat.status && <small>{tr(displayRole(cat))}</small>}
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </BasePage>
  );
}

export default CatsPage;
