import {tr,language,setLanguage} from "../language";
import {setCustomCss} from "../utils";
import { useEffect, useState } from "react";
import Checkbox from "../components/generic/Checkbox";
import { clangenRunner } from "../python/clangenRunner";
import BasePage from "../layout/BasePage";
import { useNavigate } from "react-router";
import Select, { SelectOption } from "../components/generic/Select";

const settingLabels: Record<string, Record<string, string>> = {
  "generations early apprenticeship": {label:"Generations apprenticeship"},
  "generations apprenticeship at two": {label:"Age two"},
  "generations apprenticeship at three": {label:"Age three"},
  "generations apprenticeship at five": {label:"Age five"},
  "justice system": {label:"Enable Warrior Code justice and punishments"},
  "clan politics": {label:"Enable Clan politics and rebellions"},
  "mate formation": {label:"Allow new mates"},
  "story arcs": {label:"Enable extended storylines"},
  "social drama": {label:"Enable extra social drama"},
  "career events": {label:"Enable extra career and ambition events"},
  "medical expansion": {label:"Enable extra medical incidents"},
  "rival simulation": {label:"Enable expanded rival Clan simulation"},
  "war captures": {label:"Enable prisoner-of-war events"},
  "cross clan relationships": {label:"Allow cross-Clan romantic relationships"},
  "medicine cat relationships": {label:"Allow medicine cat romantic relationships and pregnancies"},
  'cat autonomy': {label:'Enable cat autonomy'},
  'dawn prey spoilage': {label:'Enable Dawn prey spoilage'},
  'elite teams': {label:'Enable Elite teams and special missions'},
  disasters: {
    label: "Allow mass extinction events",
  },
  deputy: {
    label:
      "Allow leaders to automatically choose a new deputy. The Warrior Code rules will be taken into account when choosing a deputy.",
  },
  "12_moon_graduation": {
    label: "Disable experience-based apprentice graduation.",
  },
  retirement: {
    label: "Cats will never retire due to a permanent condition",
  },
  become_mediator: {
    label: "Allow warriors and elders to choose to become mediators",
  },
  affair: {
    label: "Allow cats to breed with cats that aren't their mates",
  },
  "same sex birth": {
    label: "Pregnancy ignores biology",
  },
  "same sex adoption": {
    label: "Increase same-sex adoption",
  },
  "single parentage": {
    label: "Allow cats to have kittens with an outside second parent",
  },
  "romantic with former mentor": {
    label: "Allow romantic interactions with former mentors",
  },
  "first cousin mates": {
    label: "Allow first cousins to be mates and have romantic interactions",
  },
};

function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, boolean>>({});
  const [difficulty, setDifficulty] = useState("normal");
  const [customCss, setCustomCss] = useState("");
  const [showExpValue, setShowExpValue] = useState(false);
  const [shading, setShading] = useState(false);
  const [saveAsZip, setSaveAsZip] = useState(false);
  const [siteTheme, setSiteTheme] = useState(()=>localStorage.getItem("site-theme")||"auto");
  const navigator = useNavigate();

  const siteThemes: SelectOption[] = [
    {
      label: tr("Sync with System"),
      value: "auto",
    },
    {
      label: tr("Light"),
      value: "theme-light",
    },
    {
      label: tr("Dark"),
      value: "theme-dark",
    },
    {
      label: tr("ClanGen Dark (Partially Complete)"),
      value: "theme-clangen-dark",
    },
    {
      label: tr("Unrelated RPG"),
      value: "theme-unrelated-rpg",
    },
  ];

  useEffect(() => {
    document.title = "Settings | ClanGen Simulator";
  }, []);

  useEffect(() => {
    // disable on this page so users don't softlock themselves
    const customCssElement = document.getElementById("custom-css");
    if (customCssElement) {
      customCssElement.textContent = "";
    }

    const storedSiteTheme = localStorage.getItem("site-theme");
    if (storedSiteTheme) {
      setSiteTheme(storedSiteTheme);
    } else {
      setSiteTheme("auto");
    }

    const storedCss = localStorage.getItem("custom-css");
    if (storedCss) {
      setCustomCss(storedCss);
    }

    const shadingEnabled = localStorage.getItem("shading-enabled");
    if (shadingEnabled) {
      setShading(shadingEnabled !== null);
    }

    const showExpValueEnabled = localStorage.getItem("show-exp-value");
    if (showExpValueEnabled) {
      setShowExpValue(showExpValueEnabled !== null);
    }

    const storedSaveAsZip = localStorage.getItem("export-as-zip");
    if (storedSaveAsZip) {
      setSaveAsZip(storedSaveAsZip !== null);
    }

    clangenRunner.getSettings().then((s) => {
      const temp: Record<string, boolean> = {};

      // only add settings with corresponding labels
      for (const [key, value] of Object.entries(s)) {
        if (settingLabels[key] !== undefined) {
          temp[key] = value;
        }
      }
      setSettings(temp);
      setDifficulty(s["difficulty hard"] ? "hard" : s["difficulty easy"] ? "easy" : "normal");
    });
  }, []);

  function handleSave() {
    clangenRunner.setSettings({...settings, "difficulty easy": difficulty==="easy", "difficulty hard": difficulty==="hard"}).then(() => {
      localStorage.setItem("site-theme", siteTheme);

      const customCssElement = document.getElementById("custom-css");
      if (customCssElement) {
        customCssElement.textContent = customCss;
      }
      localStorage.setItem("custom-css", customCss);

      if (shading) {
        localStorage.setItem("shading-enabled", "true");
      } else {
        localStorage.removeItem("shading-enabled");
      }

      if (saveAsZip) {
        localStorage.setItem("export-as-zip", "true");
      } else {
        localStorage.removeItem("export-as-zip");
      }

      if (showExpValue) {
        localStorage.setItem("show-exp-value", "true");
      } else {
        localStorage.removeItem("show-exp-value");
      }

      navigator("/");
    });
  }

  return (
    <BasePage>
      <h2>{tr("Language")} / Language</h2>
      <select aria-label="Language / 언어" value={language()} onChange={e=>{setLanguage(e.target.value);window.location.reload();}}><option value="en">English</option><option value="ko">한국어 (Korean)</option></select>
      <p>{language()==="ko"?"한국어 번역은 일부 메뉴, 설정 및 이벤트에 적용됩니다. 번역되지 않은 이벤트와 고양이 이름은 원문으로 표시됩니다.":"Korean translation covers navigation, settings and some events. Untranslated events and cat names remain in English."}</p>
      <h2>{tr("Game Settings")}</h2>
      <label>Generations apprenticeship age <select value={!settings["generations early apprenticeship"]?"6":settings["generations apprenticeship at two"]?"2":settings["generations apprenticeship at three"]?"3":settings["generations apprenticeship at five"]?"5":"4"} onChange={e=>{const age=e.target.value;setSettings(old=>({...old,"generations early apprenticeship":age!=="6","generations apprenticeship at two":age==="2","generations apprenticeship at three":age==="3","generations apprenticeship at five":age==="5"}));}}>{[2,3,4,5,6].map(age=><option key={age} value={age}>{age} moons{age===6?" (normal)":""}</option>)}</select></label>
      <label>{tr("Difficulty")}<select value={difficulty} onChange={e=>setDifficulty(e.target.value)}><option value="easy">{tr("Easy")}</option><option value="normal">{tr("Normal")}</option><option value="hard">{tr("Hard")}</option></select></label>
      <p>{tr("Adjusts custom medical incidents, generated code-breaking cases and Dawn patrol risks. Normal preserves the original balance.")}</p>
      {Object.keys(settings).length !== 0
        ? Object.entries(settings).filter(([key])=>!key.startsWith("generations apprenticeship at ")&&key!=="generations early apprenticeship").map(([settingName, value]) => (
            <Checkbox
              key={settingName}
              label={tr(settingLabels[settingName]?.label??settingName)}
              checked={value}
              onChange={() =>
                setSettings({ ...settings, [settingName]: !value })
              }
            />
          ))
        : Object.entries(settingLabels).map(([settingName, _]) => (
            <Checkbox
              key={settingName}
              label={tr(settingLabels[settingName].label)}
              checked={false}
            />
          ))}

      <h2>{tr("Site Settings")}</h2>
      <Checkbox
        label={tr("Show numerical experience value")}
        onChange={() => setShowExpValue(!showExpValue)}
        checked={showExpValue}
      />
      <Checkbox
        label={tr("Enable shading for cat sprites")}
        onChange={() => setShading(!shading)}
        checked={shading}
      />
      <Checkbox
        label={tr("Export save as .zip instead of .sav")}
        onChange={() => setSaveAsZip(!saveAsZip)}
        checked={saveAsZip}
      />
      <Select
        label={tr("Site theme")}
        onChange={(value: string) => {
          setSiteTheme(value);
          localStorage.setItem("site-theme",value);
          setCustomCss();
          const customCssElement=document.getElementById("custom-css");
          if(customCssElement)customCssElement.textContent="";
        }}
        options={siteThemes}
        value={siteTheme}
        noEmpty={true}
      />
      <div>
        <fieldset>
          <legend>Custom CSS</legend>
          <textarea
            rows={10}
            cols={50}
            value={customCss}
            onChange={(e) => setCustomCss(e.target.value)}
            style={{ resize: "none", width: "98%" }}
          ></textarea>

          <p>
            Your custom CSS will be injected onto every page except for this
            one. For your safety, please only input CSS that you 100% trust.
          </p>
        </fieldset>
      </div>
      <div className="submit">
        <button tabIndex={0} onClick={handleSave}>
          {tr("Save")}
        </button>
      </div>
    </BasePage>
  );
}

export default SettingsPage;
