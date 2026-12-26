import {tr,language,eventTranslation} from "../language";
import { useEffect, useState } from "react";
import { clangenRunner } from "../python/clangenRunner";

import BasePage from "../layout/BasePage";
import { useQuery } from "@tanstack/react-query";

import { formatText } from "../utils";

import "../styles/events-page.css";
import CatDisplay from "../components/CatDisplay";
import { Cat, Event } from "../python/types";
import { Link } from "react-router";

const crumbs = [
  {
    url: "/",
    label: "Home",
  },
  {
    url: "/events",
    label: "Events",
  },
];

const groups = ["Deaths", "Births & pregnancies", "Ceremonies & promotions", "Clan politics", "Health & recovery", "Other Clans", "Training & skills", "Patrols & resources", "Relationships & romance", "Everyday life"] as const;
type Group = typeof groups[number];
const priorityGroups: Group[] = ["Deaths", "Births & pregnancies", "Ceremonies & promotions", "Clan politics"];

function isMilestone(event:Event):boolean {return event.types.includes("relationship_milestone")||event.types.includes("reputation_milestone");}

function isMateAnnouncement(event:Event):boolean {return event.types.includes("new_mates");}

function groupFor(event: Event): Group {
  const t = event.types;
  const s = event.text.toLowerCase();
  if (t.includes("birth_death")) {
    if (/\b(died|dead|death|killed|passed away|lost (?:a|their|his|her) life)\b/.test(s)) return "Deaths";
    if (/\b(kit[s]?|kitten[s]?|pregnan\w*|litter|birth|born|expecting|adopt\w*)\b/.test(s)) return "Births & pregnancies";
    return "Deaths";
  }
  if (t.includes("personal_story") || t.includes("storyline")) return "Relationships & romance";
  if (t.includes("health")) return "Health & recovery";
  if (t.includes("ceremony") || t.includes("ceremonies") || t.includes("promotion")) return "Ceremonies & promotions";
  if (t.includes("other_clans") || t.includes("other_clan")) return "Other Clans";
  if (t.includes("war") || t.includes("clan")) return "Clan politics";
  if (t.includes("patrol") || t.includes("freshkill") || t.includes("herb") || t.includes("nutrition")) return "Patrols & resources";
  if (/\b(skill points|experience|training|practic\w*|lesson)\b/.test(s) && !t.includes("interaction")) return "Training & skills";
  if (t.includes("relation") || t.includes("interaction")) return "Relationships & romance";
  if (/\b(pregnan\w*|expecting kits|gave birth)\b/.test(s)) return "Births & pregnancies";
  return "Everyday life";
}

// Saved events predating numerical logging cannot be reconstructed accurately.
// Normalize their presentation without guessing the old stat changes.
function relationshipText(text:string):string {
  const legacy=/\s*\((?:(?:low|medium|high) )?(?:positive|negative|neutral) effect\)\s*$/i;
  if(legacy.test(text))return text.replace(legacy," (stat changes not recorded)");
  // Earlier numerical logs included a direction even for a single changed bond.
  return text.replace(/\(([^();]+?)\s*→\s*([^();]+?):\s*([+-]\d+(?:\.\d+)?\s+[^();]+)\)\s*$/,"($3)").replace(/\bcomfortable\b(?=[,;)])/g,"comfort");
}

function EventsPage() {
  const eventsQuery = useQuery({
    queryKey: ["events"],
    queryFn: async () => clangenRunner.getEvents(),
  });

  const requests=useQuery({queryKey:["autonomy-requests"],queryFn:()=>clangenRunner.getAutonomyRequests()});
  const [requestBusy,setRequestBusy]=useState(false);
  const [requestError,setRequestError]=useState("");
  const resolveRequest=async(id:string,decision:string)=>{setRequestBusy(true);setRequestError("");try{await clangenRunner.resolveAutonomyRequest(id,decision);await requests.refetch();await eventsQuery.refetch();}catch(e){setRequestError(String(e));}finally{setRequestBusy(false);}};
  const pending=(requests.data||[]).filter(r=>r.status==="pending");
  const journal=useQuery({queryKey:["story-journal"],queryFn:()=>clangenRunner.getStoryJournal()});
  const [view,setView]=useState("current");
  const [focus,setFocus]=useState("all");
  const [historyMoon,setHistoryMoon]=useState("");
  const [historyLimit,setHistoryLimit]=useState(100);
  const events = eventsQuery.data === undefined ? [] : eventsQuery.data;
  const [cats, setCats] = useState<Record<string, Cat>>({});

  const [search, setSearch] = useState("");
  const [showEmpty, setShowEmpty] = useState(false);
  const [showInteractions, setShowInteractions] = useState(true);
  const [opened, setOpened] = useState<Group[]>(()=>{try{const v=JSON.parse(localStorage.getItem("event-open-groups")||"null");return Array.isArray(v)?v.filter(g=>groups.includes(g)):[...priorityGroups];}catch{return [...priorityGroups];}});
  useEffect(()=>{localStorage.setItem("event-open-groups",JSON.stringify(opened));},[opened]);


  useEffect(() => {
    clangenRunner
      .getCats()
      .then((c) => {
        const temp: Record<string, Cat> = {};
        for (const cat of c) {
          temp[cat.ID] = cat;
        }
        return temp;
      })
      .then((c) => setCats(c));
  }, []);

  useEffect(() => {
    document.title = "Events | ClanGen Simulator";
  }, []);

  const visible = events.filter(event =>
    (focus==="all" || (focus==="important" ? priorityGroups.includes(groupFor(event))||isMilestone(event)||isMateAnnouncement(event)||event.types.some(t=>["major_consequence","century_disaster"].includes(t)) : focus==="stories"?event.types.includes("personal_story")||event.types.includes("storyline"):groupFor(event)==="Relationships & romance"||isMilestone(event)||isMateAnnouncement(event))) &&
    (showInteractions || !event.types.includes("interaction")) &&
    [event.text,eventTranslation(event.text), ...event.cats_involved.map(id => cats[id]?.name.display ?? "")].join(" ").toLowerCase().includes(search.trim().toLowerCase())
  );

  const announcements=visible.filter(isMateAnnouncement);
  const major=visible.filter(e=>e.types.includes("major_consequence")&&!e.types.includes("century_disaster")&&!isMateAnnouncement(e));
  const disasters=visible.filter(e=>e.types.includes("century_disaster")&&!isMateAnnouncement(e));
  const grouped = new Map<Group, Event[]>(groups.map(g => [g, []]));
  for (const event of visible) {
    if (!isMilestone(event) && !isMateAnnouncement(event) && !event.types.includes("major_consequence") && !event.types.includes("century_disaster")) grouped.get(groupFor(event))!.push(event);
  }
  const routineCount = groups.filter(g => !priorityGroups.includes(g)).reduce((n,g)=>n+(grouped.get(g)?.length ?? 0),0);
  const priorityCount = visible.length-routineCount;
  return (
    <BasePage crumbs={crumbs}>
      <div className="events-browser">
        {language()==="ko"&&<p><small>일부 이벤트는 한국어로 번역됩니다. 번역되지 않은 이벤트는 원문으로 표시됩니다. 브라우저의 한국어 페이지 번역 기능으로 나머지 내용을 읽을 수 있습니다.</small></p>}
        <h2>{tr("Clan events")}</h2><div className="events-actions">{[["current","Current events"],["stories","Storylines"],["history","History"],["legacy","Legacies"]].map(([id,label])=><button key={id} className={view===id?"btn-primary":"btn-secondary"} onClick={()=>setView(id)}>{tr(label)}</button>)}</div>
        {view==="stories"&&<section><h3>{tr("Ongoing stories")}</h3>{!(journal.data?.arcs.length)&&<p>{tr("No storylines yet.")}</p>}{[...(journal.data?.arcs||[])].reverse().map(a=><details key={a.id} className="story-entry" open={a.status==="active"||undefined}><summary>{a.title} · {a.status} · Moon {a.start}</summary><p>{a.cats.filter(id=>cats[id]).map(id=><Link key={id} to={`/cats/${id}`}>{cats[id].name.display} </Link>)}</p>{a.chapters.map((c,i)=><p key={i}><small>Moon {c.moon}</small> — {eventTranslation(c.text)}</p>)}</details>)}</section>}
        {view==="legacy"&&<section><h3>Clan legacy</h3>{journal.isError?<p>Could not load records. <button onClick={()=>journal.refetch()}>Retry</button></p>:!journal.data?.legacy?<p>Loading legacy…</p>:<><p>Tracking since Moon {journal.data.legacy.started}. Earlier achievements are credited when first observed.</p><h3>Lifetime records</h3><div className="dashboard-stats" style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:8}}>{Object.entries(journal.data.legacy.records).map(([id,r])=><article key={id} className="story-entry"><strong>{r.title}</strong><h3>{r.value}</h3>{r.cat&&<Link to={`/cats/${r.cat}`}>{r.name}</Link>}<p><small>Recorded Moon {r.moon}</small></p></article>)}</div><h3>Achievements ({Object.keys(journal.data.legacy.achievements).length}/15)</h3>{Object.entries(journal.data.legacy.achievements).map(([id,a])=><article className="story-entry" key={id}><strong>★ {a.title}</strong><p>{a.description}</p><small>Recorded Moon {a.moon}</small></article>)}<p>Optional goals: reach 100 moons, generation 10, or a population of 50. No gameplay bonuses or penalties.</p></>}</section>}
        {view==="history"&&<section><h3>Clan history</h3><input placeholder={tr("Search history or cats")} value={search} onChange={e=>{setSearch(e.target.value);setHistoryLimit(100)}}/><select aria-label="History moon" value={historyMoon} onChange={e=>{setHistoryMoon(e.target.value);setHistoryLimit(100)}}><option value="">All recorded moons</option>{Array.from(new Set((journal.data?.events||[]).map(e=>e.moon))).sort((a,b)=>b-a).map(m=><option key={m} value={m}>Moon {m}</option>)}</select>{[...(journal.data?.events||[])].reverse().filter(e=>(!historyMoon||e.moon===Number(historyMoon))&&[e.text,eventTranslation(e.text),...e.cats_involved.map(id=>cats[id]?.name.display||"")].join(" ").toLowerCase().includes(search.toLowerCase())).slice(0,historyLimit).map((e,i)=><article className="story-entry" key={i}><small>Moon {e.moon}{e.day!=null?` · Day ${e.day+1}`:""} · {tr(groupFor(e))}</small><p>{formatText(eventTranslation(e.text))}</p>{e.cats_involved.filter(id=>cats[id]).map(id=><Link key={id} to={`/cats/${id}`}>{cats[id].name.display} </Link>)}</article>)}<button onClick={()=>setHistoryLimit(n=>n+100)}>{tr("Show more")}</button></section>}
        {view==="current"&&<>
        <div className="event-focus" role="group" aria-label="Event filter">{[["all","All events"],["important","Important"],["personal","Personal"],["stories","Story moments"]].map(([id,label])=><button key={id} aria-pressed={focus===id} onClick={()=>setFocus(id)}>{tr(label)}</button>)}</div>
        {pending.length>0&&<section className="mate-announcements"><h2>{tr("Personal requests")} ({pending.length})</h2>{requestError&&<p role="alert">{requestError}</p>}{pending.map(r=><article key={r.id} className="mate-announcement"><strong>{r.name} · {tr(r.kind)}</strong><p>{eventTranslation(r.reason)}</p><div className="events-actions"><button disabled={requestBusy} onClick={()=>resolveRequest(r.id,"approve")}>{tr("Approve")}</button><button disabled={requestBusy} onClick={()=>resolveRequest(r.id,"deny")}>{tr("Deny")}</button></div></article>)}</section>}
        {disasters.length>0&&<section className="mate-announcements" aria-label="Major disaster"><h2>{tr("Major disaster")}</h2>{disasters.map((e,i)=><article className="mate-announcement" key={i}>{formatText(eventTranslation(e.text))}<div className="event-display__cats">{e.cats_involved.filter(id=>!!cats[id]).map(id=><Link key={id} to={`/cats/${id}`}>{cats[id].name.display}</Link>)}</div></article>)}<Link to="/other-clans">{tr("Regional Clan reports")}</Link></section>}
        {major.length>0&&<section className="mate-announcements"><h2>Important Clan consequences ({major.length})</h2>{major.map((e,i)=><article key={i} className="mate-announcement">{formatText(eventTranslation(e.text))}<div className="event-display__cats">{Array.from(new Set(e.cats_involved)).filter(id=>!!cats[id]).map(id=><Link key={id} to={`/cats/${id}`}><CatDisplay fuzzy={true} w="35px" h="35px" cat={cats[id]}/>{cats[id].name.display}</Link>)}</div></article>)}<Link to="/justice">{tr("Justice records")}</Link> · <Link to="/politics">Clan politics</Link></section>}
        {announcements.length>0&&<section className="mate-announcements" aria-label="New mates"><h2>♡ New mates ({announcements.length})</h2>{announcements.map((e,i)=><article className="mate-announcement" key={i}><div>{formatText(eventTranslation(e.text))}</div><div className="event-display__cats">{Array.from(new Set(e.cats_involved)).filter(id=>!!cats[id]).map(id=><Link key={id} to={`/cats/${id}`}><CatDisplay fuzzy={true} w="45px" h="45px" cat={cats[id]}/>{cats[id].name.display}</Link>)}</div></article>)}</section>}
        {["relationship_milestone","reputation_milestone"].map(kind=>{
          const items=visible.filter(e=>e.types.includes(kind));
          return items.length>0&&<details key={kind} open className="mate-announcements">
            <summary style={{fontWeight:700,padding:10}}>{tr(kind==="relationship_milestone"?"Relationship milestones":"Reputation milestones")} ({items.length})</summary>
            {items.map((e,i)=><article key={i} className="mate-announcement"><strong>{formatText(eventTranslation(e.text))}</strong><div className="event-display__cats">{Array.from(new Set(e.cats_involved)).filter(id=>!!cats[id]).map(id=><Link key={id} to={`/cats/${id}`}><CatDisplay fuzzy={true} w="40px" h="40px" cat={cats[id]}/>{cats[id].name.display}</Link>)}</div></article>)}
          </details>;
        })}
        <input type="search" style={{fontSize:16,width:"100%",boxSizing:"border-box",padding:10}} aria-label={tr("Search events")} placeholder={tr("Search events or cats...")} value={search} onChange={e => setSearch(e.target.value)} />
        <div className="events-actions">
          <button onClick={() => setOpened([...priorityGroups])}>{tr("Highlights only")}</button>
          <button onClick={() => setOpened([...groups])}>{tr("Expand all")}</button>
          <button onClick={() => setOpened([])}>{tr("Collapse all")}</button>
        </div>
        <label><input type="checkbox" checked={showEmpty} onChange={e => setShowEmpty(e.target.checked)} /> {tr("Show empty categories")}</label>
        <label><input type="checkbox" checked={showInteractions} onChange={e => setShowInteractions(e.target.checked)} /> {tr("Show routine interactions")}</label>
        <p aria-live="polite">{visible.length} of {events.length} {tr("events")} · {priorityCount} {tr("highlights")} · {routineCount} {tr("routine events")}</p>
        {groups.map(group => {
          const items = grouped.get(group) ?? [];
          if (!showEmpty && !items.length) return null;
          const isOpen = opened.includes(group) || !!search.trim();
          return <section key={group} className="events-group" style={{marginBlock:8}}>
            {group === groups.find(g => !priorityGroups.includes(g) && (showEmpty || (grouped.get(g)?.length ?? 0)>0)) && <h3 style={{marginTop:20}}>{tr("Routine Clan activity")} ({routineCount})</h3>}
            {group === groups.find(g => priorityGroups.includes(g) && (showEmpty || (grouped.get(g)?.length ?? 0)>0)) && <h3>{tr("Clan highlights")}</h3>}
            <button className="events-group-toggle" style={{minHeight:44,textAlign:"left"}} aria-expanded={isOpen} disabled={!!search.trim()} onClick={() => { if (search.trim()) return; setOpened(old => old.includes(group) ? old.filter(x => x !== group) : [...old, group]); }}>
              {isOpen ? "▾" : "▸"} {tr(group)} ({items.length})
            </button>
            {isOpen && (() => {
              const renderEvent=(event:Event,i:number)=><li className="event-display" key={i}>
                <div className="event-display__text">{formatText(eventTranslation(group==="Relationships & romance"?relationshipText(event.text):event.text))}</div>
                <div className="event-display__cats">
                  {Array.from(new Set(event.cats_involved)).filter(id=>!!cats[id]).map(id=><Link tabIndex={0} key={id} to={`/cats/${id}`} title={cats[id].name.display}><CatDisplay fuzzy={true} w="35px" h="35px" cat={cats[id]}/>{cats[id].name.display}</Link>)}
                </div>
              </li>;
              if(group!=="Relationships & romance")return <ul className="row-list">{items.map(renderEvent)}</ul>;
              const pairs=new Map<string,{ids:string[];events:Event[]}>();
              for(const event of items){
                const ids=Array.from(new Set(event.cats_involved)).sort();
                const key=JSON.stringify(ids);
                if(!pairs.has(key))pairs.set(key,{ids,events:[]});
                pairs.get(key)!.events.push(event);
              }
              const title=(ids:string[])=>ids.length?ids.map(id=>cats[id]?.name.display??`Cat #${id}`).sort((a,b)=>a.localeCompare(b)).join(" & "):"Unspecified cats";
              return <div style={{padding:"0 4px"}}>
                <p><small>{tr("Grouped by cat pair or group. Exact changes appear inline; older unrecorded changes are marked as such.")}</small></p>
                {[...pairs.entries()].sort((a,b)=>title(a[1].ids).localeCompare(title(b[1].ids))).map(([key,pair])=><details key={key} open={!!search.trim()||undefined} style={{margin:"8px 0",border:"1px solid currentColor",borderRadius:6,padding:8}}>
                  <summary>{title(pair.ids)} ({pair.events.length})</summary>
                  <ul className="row-list">{pair.events.map(renderEvent)}</ul>
                </details>)}
              </div>;
            })()}
          </section>;
        })}
        {!visible.length && <p>{eventsQuery.isLoading ? tr("Loading events...") : eventsQuery.isError ? tr("Unable to load events. Please try again.") : tr("No matching events.")}</p>}
        </>}
      </div>
    </BasePage>
  );
}
export default EventsPage;
