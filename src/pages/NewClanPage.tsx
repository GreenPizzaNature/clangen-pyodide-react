import {tr} from "../language";
import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { Cat } from "../python/types";
import { clangenRunner } from "../python/clangenRunner";
import "../styles/new-clan.css";

import CatDisplay from "../components/CatDisplay";
import { getCampBGPath, setCustomCss } from "../utils";
import { TbDice3 } from "react-icons/tb";
import { useQueryClient } from "@tanstack/react-query";

const biomeVariants: { [biome: string]: string[][] } = {
  Forest: [
    ["forest", "camp1"],
    ["gully", "camp2"],
    ["grotto", "camp3"],
    ["lakeside", "camp4"],
  ],
  Mountainous: [
    ["cliff", "camp1"],
    ["cave", "camp2"],
    ["crystal", "camp3"],
    ["ruins", "camp4"],
  ],
  Plains: [
    ["grasslands", "camp1"],
    ["tunnel", "camp2"],
    ["wasteland", "camp3"],
  ],
  Beach: [
    ["tidepool", "camp1"],
    ["tidal cave", "camp2"],
    ["shipwreck", "camp3"],
    ["fjord", "camp4"],
  ],
};

function NewClanPage() {
  const [cats, setCats] = useState<Cat[]>([]);
  const [starterError, setStarterError] = useState("");
  const [starterLoading, setStarterLoading] = useState(true);
  const [leader, setLeader] = useState<string>("");
  const [deputy, setDeputy] = useState<string>("");
  const [med, setMed] = useState<string>("");

  const [clanName, setClanName] = useState<string>();
  const [biome, setBiome] = useState<string>("Plains");
  const [campNum, setCampNum] = useState<string>("camp1");
  const [gamemode, setGamemode] = useState<string>("classic");
  const [background,setBackground]=useState("loner");
  const [season, setSeason] = useState<string>("Newleaf");

  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const starterName = (cat: Cat) => gamemode === "dawn" ? cat.name.prefix : cat.status === "kitten" || cat.status === "newborn" ? cat.name.prefix+"kit" : cat.status === "apprentice" ? cat.name.prefix+"paw" : cat.name.prefix+cat.name.suffix;
  function chooseMode(mode: string) {
    setGamemode(mode);
    setDeputy(""); setMed("");
  }

  function randomizeName(e: any) {
    e.preventDefault();
    clangenRunner.getRandomClanName().then((name) => setClanName(name));
  }

  function loadStarterCats() {
    setStarterLoading(true);
    setStarterError("");
    clangenRunner.initializeStarterCats()
      .then((result) => {
        if (!result.length) throw new Error("No starter cats were generated.");
        setCats(result);
        setLeader("");
        setDeputy("");
        setMed("");
      })
      .catch((err) => {
        console.error("Starter cat generation failed", err);
        setStarterError("Could not generate starter cats. Try again or refresh this page.");
      })
      .finally(() => setStarterLoading(false));
  }

  useEffect(() => {
    loadStarterCats();
  }, []);

  useEffect(() => {
    localStorage.setItem("queueCatRefresh", "true");
  }, []);

  useEffect(() => {
    document.title = "New Clan | ClanGen Simulator";
  }, []);

  useEffect(() => {
    setCustomCss();
  }, []);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const target = e.target as HTMLFormElement;

    if (starterLoading || !cats.length || !leader || (gamemode!=="dawn" && (!deputy || !med || new Set([leader, deputy, med]).size !== 3))) {
      alert("Please choose three different cats for the founding roles.");
      return;
    }
    if (!target.reportValidity()) {
      return;
    }

    const otherCats: string[] = [];
    if(gamemode!=="dawn") target["other-cats-checkbox"].forEach((el: any) => {
      if (el.value === leader) {
        return;
      }
      if (el.value === deputy) {
        return;
      }
      if (el.value === med) {
        return;
      }

      if (el.checked) {
        otherCats.push(el.value);
      }
    });

    clangenRunner
      .createClan(
        target["clan-name"].value,
        leader,
        deputy,
        med,
        biome,
        campNum,
        gamemode==="dawn"?"dawn:"+background:gamemode,
        otherCats,
        season,
      )
      .then(() => {
        queryClient.removeQueries();
      })
      .then(() => {
        localStorage.removeItem("queueCatRefresh");
        navigate("/cats");
      })
      .catch((err) => {
        console.error(err);
        alert(
          "Something went wrong when creating your Clan! Please close all other ClanGen Simulator tabs then refresh this page.",
        );
        document.location.reload();
      });
  }

  return (
    <>
      <form onSubmit={handleSubmit} id="new-clan-form">
        <fieldset>
          <legend>{tr("Clan Name*")}</legend>
          <input
            tabIndex={0}
            type="text"
            name="clan-name"
            id="clan-name-input"
            required
            size={15}
            placeholder=" "
            value={clanName}
            onChange={(e) => setClanName(e.target.value)}
          ></input>
          -Clan
          <button
            style={{ marginLeft: "0.5em" }}
            className="icon-button"
            onClick={randomizeName}
            tabIndex={0}
          >
            <TbDice3 size={20} />
          </button>
        </fieldset>

        <fieldset className="game-mode-options">
          <legend>{tr("Game Mode")}</legend>
          <div className="radio-row"><input type="radio" name="game-mode" id="dawn-radio" value="dawn" checked={gamemode==="dawn"} onChange={()=>chooseMode("dawn")}/><label htmlFor="dawn-radio">{tr("Dawn of the Clans")}</label></div>{gamemode==="dawn"&&<p>{tr("Founder background")}<select value={background} onChange={e=>setBackground(e.target.value)}><option>{tr("rogue")}</option><option>{tr("loner")}</option><option>{tr("kittypet")}</option></select></p>}
          <div className="radio-row">
            <input
              tabIndex={0}
              id="classic-radio"
              type="radio"
              name="game-mode"
              value="classic"
              checked={gamemode==="classic"}
              onChange={(e) => chooseMode(e.target.value)}
            ></input>
            <label htmlFor="classic-radio">{tr("Classic")}</label>
          </div>

          <div className="radio-row">
            <input
              tabIndex={0}
              id="expanded-radio"
              type="radio"
              name="game-mode"
              value="expanded"
              checked={gamemode==="expanded"}
              onChange={(e) => chooseMode(e.target.value)}
            ></input>
            <label htmlFor="expanded-radio">{tr("Expanded")}</label>
          </div>
          <div className="radio-row"><input type="radio" name="game-mode" id="generations-radio" value="generations" checked={gamemode==="generations"} onChange={()=>chooseMode("generations")}/><label htmlFor="generations-radio">{tr("Generations")}</label></div>
          {gamemode==="generations"&&<p>{tr("Grow family trees with more frequent planned litters, reduced random mortality and less Clan drama.")}</p>}
        </fieldset>

        <fieldset>
          <legend>Cats</legend>
          {starterLoading && <p role="status">{tr("Generating starter cats...")}</p>}
          {starterError && <div role="alert"><p>{starterError}</p><button type="button" onClick={loadStarterCats}>{tr("Try again")}</button></div>}
          <div className="select-clan-cats">
            {cats.map((cat) => (
              <div className="clan-cats" key={cat.ID}>
                <CatDisplay cat={cat} />
                <div>{starterName(cat)}</div>
                <div>{cat.gender}</div>
                <div>{cat.age}</div>
                <div>{cat.trait}</div>
                <div>{cat.moons} moons</div>
              </div>
            ))}
          </div>

          <fieldset>
            <legend>{gamemode==="dawn"?"Founder":"Roles*"}</legend><button type="button" onClick={()=>{const adults=cats.filter(c=>c.status==="warrior"||c.status==="elder");if(adults.length)setLeader(adults[Math.floor(Math.random()*adults.length)].ID)}}>{tr("Randomize founder")}</button>
            <div>
              {gamemode==="dawn"?"Founder":"Leader"}
              <div className="dropdown">
                <select
                  name="leader"
                  size={1}
                  value={leader}
                  onChange={(e) => setLeader(e.target.value)}
                  required
                >
                  <option value={""}></option>
                  {cats.map((cat) => {
                    if (cat.ID === deputy) {
                      return;
                    }
                    if (cat.ID === med) {
                      return;
                    }
                    if (cat.status === "warrior" || cat.status === "elder") {
                      return (
                        <option key={cat.ID} value={cat.ID}>
                          {starterName(cat)}
                        </option>
                      );
                    }
                  })}
                </select>
                <div className="dropdown-button"></div>
              </div>
            </div>

            {gamemode!=="dawn"&&<><div>
              Deputy
              <div className="dropdown">
                <select
                  name="deputy"
                  size={1}
                  value={deputy}
                  onChange={(e) => setDeputy(e.target.value)}
                  required
                >
                  <option value={""}></option>
                  {cats.map((cat) => {
                    if (cat.ID === leader) {
                      return;
                    }
                    if (cat.ID === med) {
                      return;
                    }
                    if (cat.status === "warrior" || cat.status === "elder") {
                      return (
                        <option key={cat.ID} value={cat.ID}>
                          {starterName(cat)}
                        </option>
                      );
                    }
                  })}
                </select>
                <div className="dropdown-button"></div>
              </div>
            </div>

            <div>
              Medicine Cat
              <div className="dropdown">
                <select
                  name="med"
                  size={1}
                  value={med}
                  onChange={(e) => setMed(e.target.value)}
                  required
                >
                  <option value={""}></option>
                  {cats.map((cat) => {
                    if (cat.ID === leader) {
                      return;
                    }
                    if (cat.ID === deputy) {
                      return;
                    }
                    if (cat.status === "warrior" || cat.status === "elder") {
                      return (
                        <option key={cat.ID} value={cat.ID}>
                          {starterName(cat)}
                        </option>
                      );
                    }
                  })}
                </select>
                <div className="dropdown-button"></div>
              </div>
            </div>
          </>}
          </fieldset>

          {gamemode!=="dawn"&&<fieldset>
            <legend>{tr("Other Cats")}</legend>
            {cats.map((cat) => {
              const id = `${cat.ID}-cat-checkbox`;
              if (cat.ID === leader) {
                return;
              }
              if (cat.ID === deputy) {
                return;
              }
              if (cat.ID === med) {
                return;
              }
              return (
                <div key={cat.ID} className="checkbox-row">
                  <input
                    tabIndex={0}
                    id={id}
                    value={cat.ID}
                    name="other-cats-checkbox"
                    type="checkbox"
                  ></input>
                  <label htmlFor={id}>{starterName(cat)}</label>
                </div>
              );
            })}
          </fieldset>}
        </fieldset>

        <fieldset>
          <legend>{tr("Camp")}</legend>

          <fieldset>
            <legend>{tr("Starting Season")}</legend>
            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="fall-radio"
                value="Leaf-fall"
                name="season"
                onChange={(e) => setSeason(e.target.value)}
              ></input>
              <label htmlFor="fall-radio">{tr("Leaf-fall (Fall)")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="winter-radio"
                value="Leaf-bare"
                name="season"
                onChange={(e) => setSeason(e.target.value)}
              ></input>
              <label htmlFor="winter-radio">{tr("Leaf-bare (Winter)")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="spring-radio"
                value="Newleaf"
                name="season"
                defaultChecked
                onChange={(e) => setSeason(e.target.value)}
              ></input>
              <label htmlFor="spring-radio">{tr("Newleaf (Spring)")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="summer-radio"
                value="Greenleaf"
                name="season"
                onChange={(e) => setSeason(e.target.value)}
              ></input>
              <label htmlFor="summer-radio">{tr("Greenleaf (Summer)")}</label>
            </div>
          </fieldset>
          <fieldset>
            <legend>{tr("Biome")}</legend>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="mountain-radio"
                value="Mountainous"
                name="biome"
                onChange={(e) => {
                  setBiome(e.target.value);
                  setCampNum("camp1");
                }}
              ></input>
              <label htmlFor="mountain-radio">{tr("Mountainous")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="plains-radio"
                value="Plains"
                name="biome"
                defaultChecked
                onChange={(e) => {
                  setBiome(e.target.value);
                  setCampNum("camp1");
                }}
              ></input>
              <label htmlFor="plains-radio">{tr("Plains")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="forest-radio"
                value="Forest"
                name="biome"
                onChange={(e) => {
                  setBiome(e.target.value);
                  setCampNum("camp1");
                }}
              ></input>
              <label htmlFor="forest-radio">{tr("Forest")}</label>
            </div>

            <div className="radio-row">
              <input
                tabIndex={0}
                type="radio"
                id="beach-radio"
                value="Beach"
                name="biome"
                onChange={(e) => {
                  setBiome(e.target.value);
                  setCampNum("camp1");
                }}
              ></input>
              <label htmlFor="beach-radio">{tr("Beach")}</label>
            </div>
          </fieldset>

          <fieldset>
            <legend>{tr("Biome Variant")}</legend>
            <div className="dropdown">
              {biomeVariants[biome].map((campInfo, index) => {
                return (
                  <div key={`${campInfo[0]}_${index}`} className="radio-row">
                    <input
                      tabIndex={0}
                      type="radio"
                      id={`${campInfo[0]}-variant-radio`}
                      value={`${campInfo[1]}`}
                      name="variant"
                      defaultChecked={index == 0}
                      checked={campNum == `camp${index + 1}`}
                      onChange={(e) => setCampNum(e.target.value)}
                    ></input>
                    <label htmlFor={`${campInfo[0]}-variant-radio`}>
                      {campInfo[0].substring(0, 1).toUpperCase() +
                        campInfo[0].substring(1)}
                    </label>
                  </div>
                );
              })}
            </div>
          </fieldset>

          <fieldset>
            <legend>{tr("Preview")}</legend>
            <img src={getCampBGPath(biome, season, campNum)} width={400}></img>
          </fieldset>
        </fieldset>

        <div className="submit">
          <button tabIndex={0} type="submit">
            Submit
          </button>
        </div>
      </form>
    </>
  );
}

export default NewClanPage;
