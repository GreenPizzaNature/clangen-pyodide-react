import {tr,language} from "../language";
import {clangenRunner} from "../python/clangenRunner";
import {useQueryClient} from "@tanstack/react-query";
import {useState} from "react";
import Breadcrumbs from "./Breadcrumbs";
import { Breadcrumb } from "./Breadcrumbs";
import Navbar from "./Navbar";
import Pluralize from "../components/generic/Pluralize";
import { Link, useNavigate, useLocation } from "react-router";
import { useEffect, useLayoutEffect } from "react";
const pageScroll = new Map<string,number>();
import { setCustomCss } from "../utils";
import ClanSymbol from "../components/Symbol";
import useClanInfo from "../hooks/useClanInfo";
import Season from "../components/Season";

function BasePage({
  children,
  crumbs,
}: {
  children: React.ReactNode;
  crumbs?: Breadcrumb[];
}) {
  const navigator = useNavigate();
  const location = useLocation();
  const qc=useQueryClient();const [busy,setBusy]=useState(false);
  async function skip(days:number){if(busy)return;setBusy(true);try{await clangenRunner.dawnSkip(days);await qc.invalidateQueries();navigator("/events");}catch(e){console.error(e);alert(tr("Time skip failed."));}finally{setBusy(false);}}
  const query = useClanInfo();

  const clanInfo = query.data;
  const scrollKey=location.pathname+location.search;
  useLayoutEffect(()=>{
    if(query.status!=="success")return;
    const saved=pageScroll.get(scrollKey)??0;
    let frame=requestAnimationFrame(()=>window.scrollTo(0,saved));
    const remember=()=>pageScroll.set(scrollKey,window.scrollY);
    window.addEventListener("scroll",remember,{passive:true});
    return()=>{cancelAnimationFrame(frame);window.removeEventListener("scroll",remember);};
  },[scrollKey,query.status]);

  useEffect(() => {
    setCustomCss();
  }, []);

  useEffect(() => {
    if (!query.isLoading) {
      if (query.data === null) {
        navigator("/signup");
      }
    }
  }, [query.data, query.isLoading]);

  useEffect(() => {
    const headerElement = document.getElementById("heading-inject-css");

    if (headerElement) {
      const textContent = `.head { background-image: url("/camp_bg/forest/${clanInfo?.season.toLowerCase().replace("-", "")}_camp1_light.png"); }`;
      if (headerElement.textContent !== textContent) {
        headerElement.textContent = `.head { background-image: url("/camp_bg/forest/${clanInfo?.season.toLowerCase().replace("-", "")}_camp1_light.png"); }`;
      }
    }
  }, [clanInfo]);

  if (query.status === "pending") {
    return (
      <div id="preloader-container">
        <div id="preloader" />
        {tr("Loading Clan...")}
      </div>
    );
  }

  if (query.status === "error") {
    console.error(query.error);
    return <>Error: {query.error.message}</>;
  }

  return (
    <>
      <div className="head">
        <div className="profile-info" style={clanInfo?.gameMode==="dawn"?{maxWidth:"100%",minWidth:0,boxSizing:"border-box",padding:"12px",display:"flex",flexDirection:"column"}:undefined}>
          <div className="profile-info__clan">
            <Link to="/allegiances">
              <ClanSymbol symbol={clanInfo?.symbol} />
            </Link>
            <ul>
              <li>
                <Link
                  tabIndex={0}
                  className="profile-info__clanname"
                  to="/allegiances"
                >
                  {clanInfo?.name}
                </Link>{" "}
                - {clanInfo?.age}{" "}
                {language()==="ko"?"달":<Pluralize num={clanInfo?.age}>moon</Pluralize>}
              </li>
              <li>
                <Season seasonName={clanInfo?.season} />
              </li>
            </ul>
          </div>
          {clanInfo?.gameMode==="dawn"?<div style={{display:"flex",flexDirection:"column",gap:8,width:"100%",minWidth:0,boxSizing:"border-box",padding:"8px 0 0"}}><div style={{fontSize:"0.9em",textAlign:"center"}}>{Math.floor(((clanInfo.dawnDay||0)%30)/7)} {language()==="ko"?"주":<Pluralize num={Math.floor(((clanInfo.dawnDay||0)%30)/7)}>week</Pluralize>} · {((clanInfo.dawnDay||0)%30)%7} {language()==="ko"?"일":<Pluralize num={((clanInfo.dawnDay||0)%30)%7}>day</Pluralize>}</div><div style={{display:"grid",gridTemplateColumns:"repeat(3,minmax(0,1fr))",gap:6,width:"100%"}}>{[1,7,30].map((d,i)=><button key={d} style={{minWidth:0,width:"100%",padding:"10px 3px",fontSize:"clamp(12px,3.4vw,16px)",whiteSpace:"nowrap",margin:0,boxSizing:"border-box"}} disabled={busy} onClick={()=>skip(d)}>+1 {tr(["Day","Week","Moon"][i])}</button>)}</div></div>:<Link
            to="/moonskip"
            tabIndex={0}
            className="btn btn-secondary profile-info_next-moon"
          >
            {tr("Next Moon →")}
          </Link>}
        </div>
      </div>

      <div className="body woodland-shell">
        <Navbar />

        {location.pathname!=="/" && <nav aria-label={tr("Page navigation")} className="woodland-page-header">
          <button type="button" onClick={()=>{if(typeof window.history.state?.idx==="number"&&window.history.state.idx>0)navigator(-1);else navigator("/");}} style={{minHeight:44,padding:"8px 16px",margin:0}}>{language()==="ko"?"← 뒤로":"← Back"}</button>
          <strong>{tr(crumbs?.[crumbs.length-1]?.label ?? location.pathname.split("/").filter(Boolean)[0] ?? "Home")}</strong>
          <Link to="/" className="btn btn-secondary" style={{minHeight:44,display:"inline-flex",alignItems:"center",padding:"8px 16px",boxSizing:"border-box",margin:0}}>{language()==="ko"?"홈":"⌂ Home"}</Link>
        </nav>}
        {crumbs && <Breadcrumbs crumbs={crumbs} />}

        <main>{children}</main>
      </div>
    </>
  );
}

export default BasePage;
