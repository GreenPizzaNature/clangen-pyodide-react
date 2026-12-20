import {tr} from "../language";
import { Link } from "react-router";
import FileUploadButton from "../components/generic/FileUploadButton";
import { clangenRunner } from "../python/clangenRunner";
import { download, getCampBGPathByClan } from "../utils";
import { useEffect, useState } from "react";
import ClanInfoDisplay from "../components/ClanInfoDisplay";
import BasePage from "../layout/BasePage";
import { useQueryClient } from "@tanstack/react-query";
import useClanInfo from "../hooks/useClanInfo";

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

  useEffect(() => {
    document.title = "ClanGen Simulator";
  }, []);

  return (
    <BasePage>
      <ClanInfoDisplay />
      <nav aria-label={tr("Clan activities")} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 8, margin: "12px 0" }}>
        {[["/events", "Events"], ["/patrols", "Patrols"], ["/mediate", "Mediation"], ["/cats", "Cats"], ["/settings", "Settings"]].map(([url, label]) => <Link key={url} to={url} className="btn" style={{ padding: 12, textAlign: "center" }}>{tr(label)}</Link>)}
      </nav>
      {notice && <p role="status">{notice}</p>}
      {busy && <p role="status">{tr("Importing Clan…")}</p>}
      {clanInfo?.gameMode==="dawn"&&<p>{Math.floor(((clanInfo.dawnDay||0)%30)/7)} {tr("weeks")} · {((clanInfo.dawnDay||0)%30)%7} {tr("days")} · {tr("Moon")} {clanInfo.age}</p>}
      <img
        style={{ maxWidth: "100%", maxHeight: "400px" }}
        alt={tr("Clan camp")}
        src={getCampBGPathByClan(clanInfo)}
      ></img>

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
    </BasePage>
  );
}

export default HomePage;
