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
    if (!f || busy || !window.confirm("Importing replaces your current Clan. Have you exported a backup?")) return;
    setBusy(true);
    setNotice("");
    try {
      await clangenRunner.importClan(await f.arrayBuffer());
      await clangenRunner.reloadClan();
      await queryClient.invalidateQueries();
      setNotice("Clan imported successfully.");
    } catch {
      setNotice("Import failed. Keep your backup and try again.");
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
      <nav aria-label="Clan activities" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 8, margin: "12px 0" }}>
        {[["/events", "Moon events"], ["/patrols", "Patrols"], ["/mediate", "Mediation"], ["/cats", "Clan cats"], ["/dens/warriors-den", "Warriors den"], ["/settings", "Settings"]].map(([url, label]) => <Link key={url} to={url} className="btn" style={{ padding: 12, textAlign: "center" }}>{label}</Link>)}
      </nav>
      {notice && <p role="status">{notice}</p>}
      {busy && <p role="status">Importing Clan…</p>}
      <img
        style={{ maxWidth: "100%", maxHeight: "400px" }}
        alt="Clan camp"
        src={getCampBGPathByClan(clanInfo)}
      ></img>

      <p>
        Welcome to <b>ClanGen Simulator</b>, an unofficial project that aims to
        simulate Clan Generator in your browser. This site is a work in
        progress, so some features may be missing and there may be bugs.
      </p>

      {!("SharedWorker" in window) && (
        <p>
          <b>
            Your browser does not support opening this site in multiple tabs.
          </b>{" "}
          If you try, data may be lost.
        </p>
      )}

      <p>
        <b>Important notice for iOS users: </b>
        Browsers on iOS phones (and Safari on computers) will automatically
        delete all stored data on a website after seven days without use. Please
        back up your save data if it is important to you.
      </p>

      <p>
        Current Clangen version: <b>v0.12.2</b>
      </p>

      <p>
        Importing a save or starting a new Clan will delete your existing Clan.
        Be careful.
      </p>

      <div style={{ marginBottom: "1em" }}>
        <Link className="btn" tabIndex={0} to="/new-clan">
          New Clan
        </Link>
      </div>

      <div className="button-row">
        <FileUploadButton
          accept=".sav,.zip,application/zip,application/octet-stream"
          tabIndex={0}
          onChange={handleImportClan}
        >
          Import Save
        </FileUploadButton>
        <button tabIndex={0} onClick={handleExportClan}>
          Export Save
        </button>
      </div>

      <p>
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="/credits"
        >
          Credits
        </a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="https://github.com/clangensim/clangen-pyodide-react"
        >
          Source Code
        </a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="https://forms.gle/zX1zwgiEDGTrZ7X16"
        >
          Bugs & Feedback
        </a>{" "}
        |{" "}
        <a
          target="_blank"
          tabIndex={0}
          rel="noopener noreferrer"
          href="/changelog"
        >
          Changelog
        </a>{" "}
        |{" "}
        <a target="_blank" tabIndex={0} rel="noopener noreferrer" href="/faq">
          FAQ
        </a>
      </p>
    </BasePage>
  );
}

export default HomePage;
