import {tr} from "../language";
import { Link } from "react-router";
import FileUploadButton from "../components/generic/FileUploadButton";
import { clangenRunner } from "../python/clangenRunner";
import { download, getCampBGPathByClan } from "../utils";
import { useEffect, useState } from "react";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import { formatText } from "../utils";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import useClanInfo from "../hooks/useClanInfo";

function DashboardSection({id,title,children,initial=false}:{id:string;title:string;children:React.ReactNode;initial?:boolean}){
 const [open,setOpen]=useState(()=>{try{const v=localStorage.getItem("dashboard-section-"+id);return v===null?initial:v==="true";}catch{return initial;}});
 return <details className="dashboard-panel" open={open} onToggle={e=>{const v=e.currentTarget.open;setOpen(v);try{localStorage.setItem("dashboard-section-"+id,String(v));}catch{}}}><summary>{title}</summary>{children}</details>;
}
function HomePage() {
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  async function handleExportClan() {
    const f: ArrayBuffer = await clangenRunner.exportClan();

    let filename;
    if (localStorage.getItem("export-as-zip") !== null) {
      filename = "export-data.zip";
    } else {
      filename = "export-data.sav";
    }
    download(new Blob([f]), filename);
  }

  async function handleImportClan(e: any) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f || busy || !window.confirm(tr("Importing replaces your current Clan. Have you exported a backup?"))) return;
    setBusy(true);
    setNotice("");
    try {
      await clangenRunner.importClan(await f.arrayBuffer());
      await clangenRunner.reloadClan();
      await queryClient.invalidateQueries();
      setNotice(tr("Clan imported successfully."));
    } catch {
      setNotice(tr("Import failed. Keep your backup and try again."));
    } finally {
      setBusy(false);
    }
  }

  const query = useClanInfo();
  const clanInfo = query.data;
  const enabled=!!clanInfo&&!busy;
  const cats=useQuery({queryKey:["dashboard-cats"],queryFn:()=>clangenRunner.getCats(),enabled,staleTime:0,refetchOnMount:"always"});
  const org=useQuery({queryKey:["dashboard-organization"],queryFn:()=>clangenRunner.getOrganization(),enabled,staleTime:0,refetchOnMount:"always"});
  const training=useQuery({queryKey:["dashboard-training"],queryFn:()=>clangenRunner.getTraining(),enabled,staleTime:0,refetchOnMount:"always"});
  const patrol=useQuery({queryKey:["dashboard-patrol"],queryFn:()=>clangenRunner.getPatrollableCats(),enabled,staleTime:0,refetchOnMount:"always"});
  const events=useQuery({queryKey:["dashboard-events"],queryFn:()=>clangenRunner.getEvents(),enabled,staleTime:0,refetchOnMount:"always"});
  const living=(cats.data??[]).filter(c=>!c.dead&&!c.outside&&!c.exiled&&!c.pendingRecruit&&!c.isDrivenOff);
  const roles:Record<string,number>={};for(const c of living){const role=c.careerRole??(c.queenDuty?"queen":c.status);roles[role]=(roles[role]??0)+1;}
  const leadership=living.filter(c=>["leader","deputy","medicine cat"].includes(c.status)).sort((a,b)=>["leader","deputy","medicine cat"].indexOf(a.status)-["leader","deputy","medicine cat"].indexOf(b.status));
  const rows=training.data?.rows??[];
  const ready=rows.filter(c=>!c.assessmentReason&&!c.passed).length;
  const mentorless=rows.filter(c=>!c.mentorID).length;
  const major=org.data?.patients.filter(p=>p.conditions.some(c=>c.severity==="major")).length??0;
  const alerts:{label:string;path:string;priority:string}[]=[];
  if(cats.data&&!living.some(c=>c.status==="leader"))alerts.push({label:"No living Clan leader",path:"/dens/leaders-den",priority:"Urgent"});
  if(major)alerts.push({label:major+" cats with major conditions",path:"/medicine",priority:"Important"});
  if(clanInfo?.freshkill!=null&&clanInfo.requiredFreshkill!=null&&clanInfo.freshkill<clanInfo.requiredFreshkill)alerts.push({label:"Food below current requirement",path:"/patrols",priority:"Important"});
  if(mentorless)alerts.push({label:mentorless+" apprentices without mentors",path:"/training",priority:"Important"});
  if(ready)alerts.push({label:ready+" apprentices ready for assessment",path:"/training",priority:"Important"});
  if(org.data?.pregnancies.length)alerts.push({label:org.data.pregnancies.length+" expecting cats",path:"/nursery",priority:"Update"});
  const recruits=cats.data?.filter(c=>c.pendingRecruit&&!c.dead).length??0;
  if(recruits)alerts.push({label:recruits+" pending recruits",path:"/cats?category=pending_recruits",priority:"Update"});
  const highlights=(events.data??[]).filter(e=>e.types.some(t=>["birth_death","ceremony","ceremonies","promotion","other_clans","war","new_mates","relationship_milestone","reputation_milestone"].includes(t))||/discovers|gave birth|expecting kits/i.test(e.text)).slice(0,5);
  const incomplete=[cats,org,training,patrol,events].some(q=>q.isError);
  const loading=[cats,org,training,patrol,events].some(q=>q.isPending);

  useEffect(() => {
    document.title = "ClanGen Simulator";
  }, []);

  return (
    <BasePage>
      <div className="clan-dashboard"><Link className="btn" to="/multiplayer">Multiplayer lobby (beta)</Link><p className="woodland-home-mode">{tr("Game Mode:")} {tr(clanInfo?.gameMode??"")}</p>
      {notice && <p role="status">{notice}</p>}
      {busy && <p role="status">{tr("Importing Clan…")}</p>}
      {clanInfo?.gameMode==="dawn"&&<p>{Math.floor(((clanInfo.dawnDay||0)%30)/7)} {tr("weeks")} · {((clanInfo.dawnDay||0)%30)%7} {tr("days")} · {tr("Moon")} {clanInfo.age}</p>}
      <img
        className="woodland-home-camp"
        alt={tr("Clan camp")}
        src={getCampBGPathByClan(clanInfo)}
      ></img>

      <div className="dashboard-stats">
        <Link to="/cats"><small>Population</small><strong>{cats.data?living.length:"—"}</strong></Link>
        <Link to="/patrols"><small>Freshkill</small><strong>{clanInfo?.freshkill??"—"}</strong>{clanInfo?.requiredFreshkill!=null&&<small>Need {clanInfo.requiredFreshkill}</small>}</Link>
        <Link to="/medicine"><small>Herbs</small><strong>{org.data?Object.values(org.data.herbs).reduce((a,b)=>a+b,0):"—"}</strong></Link>
      </div>
      {incomplete&&<p role="alert">Some dashboard data is unavailable. <button onClick={()=>{void cats.refetch();void org.refetch();void training.refetch();void patrol.refetch();void events.refetch();}}>Retry</button></p>}
      <DashboardSection id="attention" title="Needs attention" initial>
        {alerts.map(a=><Link className="dashboard-alert" key={a.label} to={a.path}><small>{a.priority}</small><span>{a.label}</span><span aria-hidden="true">›</span></Link>)}
        {!alerts.length&&<p>{loading?"Checking Clan…":incomplete?"No alerts from available data.":"No outstanding dashboard alerts."}</p>}
      </DashboardSection>
      <DashboardSection id="leadership" title="Clan leadership" initial><div className="dashboard-leaders">{leadership.map(c=><Link key={c.ID} to={"/cats/"+c.ID}><CatDisplay cat={c} w="64px" h="64px"/><b>{c.name.display}</b><small>{tr(c.status)}{c.status==="leader"&&c.lives!=null?" · "+c.lives+" lives":""}</small></Link>)}</div>{!leadership.length&&<p>{cats.data?"No leadership cats recorded.":"Loading leadership…"}</p>}</DashboardSection>
      <DashboardSection id="population" title={"Population breakdown"+(cats.data?" · "+living.length:"")}>{Object.entries(roles).sort(([a],[b])=>a.localeCompare(b)).map(([role,count])=><div className="dashboard-role" key={role}><span>{tr(role)}</span><progress max={Math.max(1,living.length)} value={count}/><b>{count}</b></div>)}</DashboardSection>
      <DashboardSection id="activity" title={clanInfo?.gameMode==="dawn"?"Current activities":"Moon activities"} initial>
        <Link className="dashboard-alert" to="/patrols"><span>Available patrol cats</span><b>{patrol.data?.length??"—"}</b></Link>
        <Link className="dashboard-alert" to="/training"><span>Apprentices eligible for lessons</span><b>{training.data?rows.filter(c=>!c.skillsMet&&!c.passed&&!c.trainingReason).length:"—"}</b></Link>
        <Link className="dashboard-alert" to="/training"><span>Assessments recorded this moon</span><b>{training.data?training.data.history.filter(h=>h.moon===clanInfo?.age).length:"—"}</b></Link>
        <Link className="dashboard-alert" to="/training"><span>Awaiting graduation</span><b>{training.data?rows.filter(c=>c.passed).length:"—"}</b></Link>
        <Link className="dashboard-alert" to="/mediate"><span>Mediation</span><span>Open ›</span></Link>
      </DashboardSection>
      <DashboardSection id="highlights" title="Recent highlights" initial>{highlights.map((e,i)=><p key={i}>{formatText(e.text)}</p>)}{!highlights.length&&<p>{events.data?"No major current events.":"Loading events…"}</p>}<Link to="/events">All events ›</Link></DashboardSection>
      <DashboardSection id="saves" title="Save & Game Management">
      <p>
        {tr("Welcome to ClanGen Simulator, an unofficial project that aims to simulate Clan Generator in your browser. This site is a work in progress, so some features may be missing and there may be bugs.")}
      </p>

      {!("SharedWorker" in window) && (
        <p>
          <b>{tr("Your browser does not support opening this site in multiple tabs.")}</b>{" "}
          {tr("If you try, data may be lost.")}
        </p>
      )}

      <p>
        <b>{tr("Important notice for iOS users:")}</b>{" "}{tr("Browsers on iOS phones (and Safari on computers) will automatically delete all stored data on a website after seven days without use. Please back up your save data if it is important to you.")}</p>

      <p>
        {tr("Current Clangen version:")} <b>v0.12.2</b>
      </p>

      <p>{tr("Importing a save or starting a new Clan will delete your existing Clan. Be careful.")}</p>

      <div style={{ marginBottom: "1em" }}>
        <Link className="btn" tabIndex={0} to="/new-clan">{tr("New Clan")}</Link>
      </div>

      <div className="button-row">
        <FileUploadButton
          accept=".sav,.zip,application/zip,application/octet-stream"
          tabIndex={0}
          onChange={handleImportClan}
        >{tr("Import Save")}</FileUploadButton>
        <button tabIndex={0} onClick={handleExportClan}>{tr("Export Save")}</button>
      </div>

      <p>
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="/credits"
        >{tr("Credits")}</a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="https://github.com/clangensim/clangen-pyodide-react"
        >{tr("Source Code")}</a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="https://forms.gle/zX1zwgiEDGTrZ7X16"
        >{tr("Bugs & Feedback")}</a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="/changelog"
        >{tr("Changelog")}</a>{" "}
        |{" "}
        <a target="_blank" tabIndex={0} rel="noopener noreferrer" href="/faq">{tr("FAQ")}</a>
      </p>
      </DashboardSection></div>
    </BasePage>
  );
}

export default HomePage;
