import {tr} from "../language";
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
  const [selected,setSelected]=useState("");
  const [eventFilter,setEventFilter]=useState("all");
  const [search,setSearch]=useState("");
  const [limit,setLimit]=useState(20);
  async function refresh() {
    const [c, p] = await Promise.all([clangenRunner.getOtherClans(), clangenRunner.getWarPrisoners()]);
    setClans(c); setPrisoners(p); setSelected(old=>c.some(x=>x.name===old)?old:(c[0]?.name||""));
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
    <p>{tr("Diplomatic relations with neighboring Clans.")}<Link to="/dens/leaders-den">{tr("Gathering actions")}</Link></p>
    {error && <p role="alert">{error}</p>}
    <label>{tr("View Clan")}<select value={selected} onChange={e=>{setSelected(e.target.value);setSearch("");setEventFilter("all");setLimit(20);}}>{clans.map(c=><option key={c.name} value={c.name}>{c.name}Clan</option>)}</select></label>
    {clans.filter(c=>c.name===selected).map(c => <section key={c.name} style={{border:"1px solid currentColor",borderRadius:8,padding:12,marginBottom:12}}>
      <div style={{display:"flex",alignItems:"center",gap:12}}><ClanSymbol symbol={c.symbol}/><div><b>{c.name}Clan</b><div>{c.isEnemy ? "At war" : c.relations >= 17 ? "Allied" : c.relations <= 7 ? "Hostile" : "Neutral"}</div><div>{c.temperament}</div></div></div>
      <p>Relations: {c.relations}/30</p><progress aria-label={c.name+" relations"} value={Math.max(0,Math.min(30,c.relations))} max={30}/>
      <p>Prisoners held: {prisoners.filter(p=>p.clan===c.name).length}</p>
      <p><b>Population: {c.roster?.filter(x=>x.state==="living").length ?? 0}</b></p>
      {c.extended&&<><p>{c.extended.status} · Territory {c.extended.territory} · Food {c.extended.food} · Herbs {c.extended.herbs}</p><details className="manage-section"><summary>Culture &amp; beliefs</summary>{Object.entries(c.extended.culture).map(([k,v])=><div key={k}>{k}: {v}/100 <progress max={100} value={v}/></div>)}</details></>}
      <details className="manage-section">
        <summary>Clan roster ({c.roster?.filter(x=>x.state==="living").length ?? 0})</summary>
        <input placeholder="Search Clan members" value={search} onChange={e=>setSearch(e.target.value)}/>
        {["leader","deputy","medicine cat","warrior","apprentice","kitten","elder"].map(rank=><div key={rank}>
          <h4>{rank} ({c.roster?.filter(x=>x.rank===rank && x.state==="living").length ?? 0})</h4>
          {c.roster?.filter(x=>x.rank===rank && x.state==="living"&&x.name.toLowerCase().includes(search.toLowerCase())).map(x=><details key={x.id} className="manage-section"><summary>{x.name} · {x.moons} moons · Gen {x.generation??"?"}</summary><p>{x.sex} · {x.trait}</p>{x.mate&&<p>Mate: {c.roster?.find(m=>m.id===x.mate)?.name??"Unknown"}</p>}<p>Parents: {x.parents.map(id=>c.roster?.find(m=>m.id===id)?.name??"Unknown").join(", ")||"Unknown"}</p><p>Kits: {c.roster?.filter(k=>k.parents.includes(x.id)).map(k=>k.name).join(", ")||"None"}</p>{x.development&&<><p>Ambition: {x.development.ambition}{x.development.achieved?" — achieved":""} · Fertility {x.development.fertility}×</p>{(["skills","aptitudes","beliefs","emotions"] as const).map(k=><details key={k}><summary>{k}</summary>{Object.entries(x.development![k]).map(([n,v])=><p key={n}>{n}: {v}</p>)}</details>)}<details><summary>{tr("Relationships")}</summary>{Object.entries(x.development.relations).map(([id,v])=><p key={id}>{c.roster?.find(m=>m.id===id)?.name??id}: like {v.like}, trust {v.trust}, dislike {v.dislike}, romance {v.romance}</p>)}</details><details><summary>Health &amp; reputation</summary>{Object.entries(x.development.conditions).map(([k,v])=><p key={k}>{k} · {v<0?"chronic":v+" moons"}</p>)}{Object.entries(x.development.reputation).map(([k,v])=><p key={k}>{k}: {v}</p>)}</details><details><summary>Memories ({x.development.memories.length})</summary>{x.development.memories.slice().reverse().map((m,i)=><p key={i}>Moon {m.moon}: {m.text}</p>)}</details><details><summary>{tr("Conduct")}</summary>{c.extended?.cases.filter(k=>k.actor===x.id).map((k,i)=><p key={i}>{k.offense} · {k.status} · {k.remorse} · {k.punishment||"No judgment"}</p>)}</details></>}</details>)}
        </div>)}
      </details>
      <details className="manage-section" open><summary>{tr("Recent Clan events")}</summary><select value={eventFilter} onChange={e=>{setEventFilter(e.target.value);setLimit(20);}}>{["all","relationships","births","deaths","health","leadership","justice","politics","diplomacy","life","everyday"].map(k=><option key={k}>{k}</option>)}</select>{[...(c.recentEvents??[])].reverse().filter(e=>eventFilter==="all"||(e.category||"everyday")===eventFilter).slice(0,limit).map((e,i)=><p key={i}>Moon {e.moon}: {e.text}</p>)}<button onClick={()=>setLimit(v=>v+20)}>Show more</button></details>
      {c.extended&&<>
      {c.extended.leadership&&<details className="manage-section" open><summary>Leadership policies &amp; legacy</summary><p>Deputy agreement: {c.extended.leadership.deputyAgreement??"Unknown"}/100</p>{Object.entries(c.extended.leadership.policies).map(([k,v])=><p key={k}>{k}: {v}</p>)}<details><summary>{tr("Leadership history")}</summary>{c.extended.leadership.legacy.slice().reverse().map((l,i)=><p key={i}>Moon {l.moon}: {l.leader} · {l.trait}</p>)}</details></details>}<details className="manage-section"><summary>Leadership &amp; politics</summary><p>Approval {c.extended.politics.approval??"Unknown"}% · Stage {c.extended.politics.stage}/6 · {c.extended.politics.oppositionMoons} moons of opposition</p>{c.extended.politics.members.map(m=><p key={m.id}>{c.roster?.find(x=>x.id===m.id)?.name??m.id} · {m.stance} ({m.approval}/100){m.faction&&` · ${m.faction}`}</p>)}</details>
      <details className="manage-section"><summary>Justice &amp; investigations ({c.extended.cases.length})</summary>{c.extended.cases.slice().reverse().map((k,i)=><p key={i}>Moon {k.moon}: {c.roster?.find(x=>x.id===k.actor)?.name??k.actor} — {k.offense} · {k.status} · {k.remorse} · {k.punishment||"No judgment"}</p>)}</details>
      <details className="manage-section"><summary>Medicine &amp; nursery</summary><p>Kits: {c.roster?.filter(x=>x.state==="living"&&x.moons<6).length} · Herbs: {c.extended.herbs}</p>{c.roster?.filter(x=>x.state==="living"&&Object.keys(x.development?.conditions||{}).length>0).map(x=><p key={x.id}>{x.name}: {Object.keys(x.development!.conditions).join(", ")}</p>)}</details>
      <details className="manage-section"><summary>Skills &amp; rankings</summary>{[...(c.roster??[])].filter(x=>x.state==="living"&&x.development&&x.moons>=6).sort((a,b)=>Math.max(...Object.values(b.development!.skills))-Math.max(...Object.values(a.development!.skills))).slice(0,10).map(x=>{const best=Object.entries(x.development!.skills).sort((a,b)=>b[1]-a[1])[0];return <p key={x.id}>{x.name} · {best[0]} {best[1]}/100</p>})}</details>
      <details className="manage-section"><summary>Diplomacy &amp; interclan relationships</summary>{c.extended.leaderRelations?.map((r,i)=><p key={i}>{r.leaders.join(" & ")} · personal affinity {r.affinity}/100</p>)}{c.extended.diplomacy.map(d=><p key={d.clans.join("|")}>{d.clans.map(n=>n+"Clan").join(" & ")}: {d.war?"War":d.alliance?"Alliance":"Neutral"} · {d.score}/30</p>)}{c.extended.connections.map((d,i)=><p key={i}>{clans.find(n=>n.name===d.aClan)?.roster?.find(x=>x.id===d.a)?.name??d.a} ({d.aClan}) &amp; {clans.find(n=>n.name===d.bClan)?.roster?.find(x=>x.id===d.b)?.name??d.b} ({d.bClan}) · like {d.like}, trust {d.trust}, romance {d.romance}, rivalry {d.rivalry}</p>)}{c.extended.playerConnections.map((d,i)=><p key={i}><Link to={`/cats/${d.cat}`}>{d.catName}</Link> &amp; {d.rivalName} · like {d.like}, trust {d.trust}</p>)}</details>
      <details className="manage-section"><summary>{tr("Gathering reports")}</summary>{c.extended.gatherings.slice().reverse().map(g=><details key={g.moon}><summary>Moon {g.moon} ({g.news.length} reports)</summary>{g.news.map((n,i)=><p key={i}>{n.clan}Clan: {n.text}</p>)}</details>)}</details>
      </>}
      <details><summary>{tr("Population history")}</summary>{[...(c.history ?? [])].reverse().map(e=><div key={e.moon}>Moon {e.moon}: {e.population} cats</div>)}</details>
      <details><summary>{tr("Former and missing members")}</summary>{c.roster?.filter(x=>x.state!=="living").map(x=><p key={x.id}>{x.name} · {x.moons} moons · {x.state}</p>)}</details>
    </section>)}
    <h2>Prisoners ({prisoners.length})</h2>
    <p>Captured enemy warriors remain separate from Clan members. They can be released or offered voluntary recruitment.</p>
    {!prisoners.length && <p>No prisoners. Captures can occur during active wars.</p>}
    {prisoners.map(p=><section key={p.cat.ID} style={{border:"1px solid currentColor",borderRadius:8,padding:12,marginBottom:12}}>
      <Link to={`/cats/${p.cat.ID}`}><CatDisplay cat={p.cat} w="75px" h="75px"/><b>{p.cat.name.display}</b></Link>
      <p>{p.clan}Clan · {p.cat.moons} moons · {p.cat.trait}</p>
      <p>Captured Moon {p.capturedMoon}{info.data ? ` · held ${Math.max(0,info.data.age-p.capturedMoon)} moons` : ""}</p>
      <div style={{display:"flex",flexWrap:"wrap",gap:8}}>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"release")}>{tr("Release")}</button>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"negotiate")}>{tr("Negotiate release")}</button>
        <button disabled={busy} onClick={()=>decide(p.cat.ID,"offer")}>{tr("Offer membership")}</button>
      </div>
      <small>Leave undecided to continue holding. An accepted offer goes to Pending recruits.</small>
    </section>)}
  </BasePage>;
}
