import { useEffect, useState } from "react";
import { Link } from "react-router";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import ClanSymbol from "../components/Symbol";
import { clangenRunner } from "../python/clangenRunner";
import { OtherClan, WarPrisoner } from "../python/types";
import useClanInfo from "../hooks/useClanInfo";

export default function OtherClansPage() {
  const [clans, setClans] = useState<OtherClan[]>([]);
  const [prisoners, setPrisoners] = useState<WarPrisoner[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const info = useClanInfo();
  async function refresh() {
    const [c, p] = await Promise.all([clangenRunner.getOtherClans(), clangenRunner.getWarPrisoners()]);
    setClans(c); setPrisoners(p);
  }
  useEffect(() => {
    document.title = "Other Clans | ClanGen Simulator";
    refresh().catch(e => { console.error(e); setError("Could not load other Clans."); });
  }, []);
  async function decide(id: string, action: "release" | "negotiate" | "offer") {
    if (busy) return;
    setBusy(true); setError("");
    try { await clangenRunner.decidePrisoner(id, action); await refresh(); }
    catch(e) { console.error(e); setError("Could not complete decision. Please refresh."); }
    finally { setBusy(false); }
  }
  return <BasePage crumbs={[{url:"/",label:"Home"},{url:"/other-clans",label:"Other Clans"}]}>
    <h2>Other Clans</h2>
    <p>Diplomatic relations with neighboring Clans. <Link to="/dens/leaders-den">Gathering actions</Link></p>
    {error && <p role="alert">{error}</p>}
    {clans.map(c => <section key={c.name} style={{border:"1px solid currentColor",borderRadius:8,padding:12,marginBottom:12}}>
      <div style={{display:"flex",alignItems:"center",gap:12}}><ClanSymbol symbol={c.symbol}/><div><b>{c.name}Clan</b><div>{c.isEnemy ? "At war" : c.relations >= 17 ? "Allied" : c.relations <= 7 ? "Hostile" : "Neutral"}</div><div>{c.temperament}</div></div></div>
      <p>Relations: {c.relations}/30</p><progress aria-label={c.name+" relations"} value={Math.max(0,Math.min(30,c.relations))} max={30}/>
      <p>Prisoners held: {prisoners.filter(p=>p.clan===c.name).length}</p>
      <p><b>Population: {c.roster?.filter(x=>x.state==="living").length ?? 0}</b></p>
      <details>
        <summary>Clan roster ({c.roster?.filter(x=>x.state==="living").length ?? 0})</summary>
        {["leader","deputy","medicine cat","warrior","apprentice","kitten","elder"].map(rank=><div key={rank}>
          <h4>{rank} ({c.roster?.filter(x=>x.rank===rank && x.state==="living").length ?? 0})</h4>
          {c.roster?.filter(x=>x.rank===rank && x.state==="living").map(x=><div key={x.id} style={{padding:".4em",borderBottom:"1px solid currentColor"}}><b>{x.name}</b> · {x.moons} moons · {x.sex} · {x.trait}{x.mate && <div>Mate: {c.roster?.find(m=>m.id===x.mate)?.name ?? "unknown"}</div>}{x.parents.length>0 && <div>Parents: {x.parents.map(id=>c.roster?.find(m=>m.id===id)?.name ?? "unknown").join(", ")}</div>}</div>)}
        </div>)}
      </details>
      <details><summary>Recent Clan events</summary>{[...(c.recentEvents ?? [])].reverse().map((e,i)=><p key={i}>Moon {e.moon}: {e.text}</p>)}</details>
      <details><summary>Population history</summary>{[...(c.history ?? [])].reverse().map(e=><div key={e.moon}>Moon {e.moon}: {e.population} cats</div>)}</details>
      <details><summary>Former and missing members</summary>{c.roster?.filter(x=>x.state!=="living").map(x=><p key={x.id}>{x.name} · {x.moons} moons · {x.state}</p>)}</details>
    </section>)}
    <h2>Prisoners ({prisoners.length})</h2>
    <p>Captured enemy warriors remain separate from Clan members. They can be released or offered voluntary recruitment.</p>
    {!prisoners.length && <p>No prisoners. Captures can occur during active wars.</p>}
    {prisoners.map(p=><section key={p.cat.ID} style={{border:"1px solid currentColor",borderRadius:8,padding:12,marginBottom:12}}>
      <Link to={`/cats/${p.cat.ID}`}><CatDisplay cat={p.cat} w="75px" h="75px"/><b>{p.cat.name.display}</b></Link>
      <p>{p.clan}Clan · {p.cat.moons} moons · {p.cat.trait}</p>
      <p>Captured Moon {p.capturedMoon}{info.data ? ` · held ${Math.max(0,info.data.age-p.capturedMoon)} moons` : ""}</p>
      <div style={{display:"flex",flexWrap:"wrap",gap:8}}>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"release")}>Release</button>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"negotiate")}>Negotiate release</button>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"offer")}>Offer membership</button>
      </div>
      <small>Leave undecided to continue holding. An accepted offer goes to Pending recruits.</small>
    </section>)}
  </BasePage>;
}
