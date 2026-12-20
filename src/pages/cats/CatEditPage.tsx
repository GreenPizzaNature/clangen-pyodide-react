import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { CatEdit, Cat, Toggles } from "../../python/types";
import { clangenRunner } from "../../python/clangenRunner";
import Select from "../../components/generic/Select";
import { SelectOption } from "../../components/generic/Select";

import BasePage from "../../layout/BasePage";
import Checkbox from "../../components/generic/Checkbox";
import Radiobox from "../../components/generic/Radiobox";
import "../../styles/cat-edit-page.css";
import { getCatLocationBreadcrumb } from "../../utils";
import { TbDice3 } from "react-icons/tb";
import useClanInfo from "../../hooks/useClanInfo";

const selectApprenticeOptions = [
  {value:"nursery apprentice",label:"Nursery Apprentice"},
  {
    value: "apprentice",
    label: "Warrior Apprentice",
  },
  {
    value: "medicine cat apprentice",
    label: "Medicine Cat Apprentice",
  },
  {
    value: "mediator apprentice",
    label: "Mediator Apprentice",
  },
];

const selectRegularCatOptions = [
  {
    value: "leader",
    label: "Leader (replaces current leader)",
  },
  {
    value: "deputy",
    label: "Deputy (replaces current deputy)",
  },
  {
    value: "warrior",
    label: "Warrior",
  },
  {
    value: "queen",
    label: "Queen / nursery caretaker",
  },
  {
    value: "mediator",
    label: "Mediator",
  },
  {
    value: "medicine cat",
    label: "Medicine Cat",
  },
  {
    value: "elder",
    label: "Elder (retired)",
  },
];

function EditGender({
  cat,
  value,
  setValue,
}: {
  cat: Cat;
  value: string;
  setValue: (val: string) => void;
}) {
  return (
    <>
      <fieldset>
        <legend>Gender</legend>

        <div onChange={(e: any) => setValue(e.target.value)}>
          {cat.sex === "female" && (
            <>
              <Radiobox
                checked={value === "trans male"}
                label="trans male"
                name="gender"
              />
              <Radiobox
                checked={value === "female"}
                label="female"
                name="gender"
              />
            </>
          )}
          {cat.sex === "male" && (
            <>
              <Radiobox checked={value === "male"} label="male" name="gender" />
              <Radiobox
                checked={value === "trans female"}
                label="trans female"
                name="gender"
              />
            </>
          )}
          <Radiobox
            checked={value === "nonbinary"}
            label="nonbinary"
            name="gender"
          />
        </div>
      </fieldset>
    </>
  );
}

function EditPronouns({
  value,
  setValue,
}: {
  value: string;
  setValue: (val: string) => void;
}) {
  return (
    <>
      <fieldset>
        <legend>Pronouns</legend>

        <div onChange={(e: any) => setValue(e.target.value)}>
          <Radiobox
            checked={value === "he/him"}
            label="he/him"
            name="pronouns"
          />
          <Radiobox
            checked={value === "she/her"}
            label="she/her"
            name="pronouns"
          />
          <Radiobox
            checked={value === "they/them"}
            label="they/them"
            name="pronouns"
          />
        </div>
      </fieldset>
    </>
  );
}

function EditAfterlife({
  value,
  setValue,
}: {
  value: string;
  setValue: (val: string) => void;
}) {
  return (
    <>
      <fieldset>
        <legend>Afterlife</legend>

        <div onChange={(e: any) => setValue(e.target.value)}>
          <Radiobox
            checked={value === "starclan"}
            label="starclan"
            name="afterlife"
          />
          <Radiobox
            checked={value === "dark forest"}
            label="dark forest"
            name="afterlife"
          />
          <Radiobox
            checked={value === "unknown residence"}
            label="unknown residence"
            name="afterlife"
          />
        </div>
      </fieldset>
    </>
  );
}

function CatEditPage() {
  const params = useParams();
  const catID = params.id as string;
  let crumbs = undefined;

  const navigate = useNavigate();

  const query = useClanInfo();
  const clanInfo = query.data;

  const [cat, setCat] = useState<Cat>();
  const [notes, setNotes] = useState<string>("");

  const [potentialMentors, setPotentialMentors] = useState<Cat[]>();
  const [potentialMates, setPotentialMates] = useState<Cat[]>();
  const [potentialAdoptiveParents, setPotentialAdoptiveParents] =
    useState<Cat[]>();

  const [prefix, setPrefix] = useState<string>("");
  const [suffix, setSuffix] = useState<string>("");

  const [status, setStatus] = useState("");

  const [mentor, setMentor] = useState("");
  const [mates, setMates] = useState<string[]>([]);
  const [selectedMate, setSelectedMate] = useState("");
  const [adoptiveParents, setAdoptiveParents] = useState<string[]>([]);
  const [selectedAdoptiveParent, setSelectedAdoptiveParent] = useState("");

  const [preventRetire, setPreventRetire] = useState(false);
  const [preventKits, setPreventKits] = useState(false);
  const [preventMates, setPreventMates] = useState(false);
  const [hideSpecSuffix, setHideSpecSuffix] = useState(false);

  const [gender, setGender] = useState("");
  const [pronouns, setPronouns] = useState("");
  const [afterlife, setAfterlife] = useState("");

  const isApprentice = cat?.status.includes("apprentice");

  const potentialMentorOptions = [];
  if (potentialMentors) {
    const workload = (c: Cat) => (c.apprentices || []).filter(a => a.ID !== cat?.ID);
    for (const c of [...potentialMentors].sort((a,b) => workload(a).length - workload(b).length || a.name.display.localeCompare(b.name.display))) {
      potentialMentorOptions.push({
        label: `${c.name.display} - ${c.status} - ${workload(c).length ? `${workload(c).length} other apprentice(s): ${workload(c).map(a => a.name.display).join(", ")}` : "Free"}`,
        value: c.ID,
      });
    }
  }

  // need the maps so we can display the data of selected cats
  const potentialMateOptions = [];
  const potentialMateMap = useRef<Record<string, Cat>>({});
  if (potentialMates) {
    for (const c of potentialMates) {
      potentialMateMap.current[c.ID] = c;
      if (mates.includes(c.ID)) {
        continue;
      }
      potentialMateOptions.push({
        label: `${c.name.display}`,
        value: c.ID,
      });
    }
  }

  const potentialAdoptiveParentsMap = useRef<Record<string, Cat>>({});
  const potentialAdoptiveParentsOptions = [];
  if (potentialAdoptiveParents) {
    for (const c of potentialAdoptiveParents) {
      if (adoptiveParents.includes(c.ID)) {
        continue;
      }
      potentialAdoptiveParentsOptions.push({
        label: `${c.name.display}`,
        value: c.ID,
      });
      potentialAdoptiveParentsMap.current[c.ID] = c;
    }
  }

  let disableSelectStatus = false;
  let statusOptions: SelectOption[] = [];
  if (cat) {
    if (isApprentice) {
      disableSelectStatus = false;
      statusOptions = selectApprenticeOptions;
    } else if (
      selectRegularCatOptions.find((elem) => elem.value === cat.status)
    ) {
      // if the cat's status is under regular cat options
      disableSelectStatus = false;
      statusOptions = selectRegularCatOptions;
    } else {
      disableSelectStatus = true;
      statusOptions = [
        {
          value: cat?.status,
          label: cat?.status,
        },
      ];
    }

    crumbs = [
      {
        url: "/",
        label: "Home",
      },
      {
        url: "/cats",
        label: "Cats",
      },
      getCatLocationBreadcrumb(cat, clanInfo),
      {
        url: `/cats/${catID}`,
        label: cat.name.display,
      },
      {
        url: `/cats/${catID}/edit`,
        label: "Edit",
      },
    ];
  }

  const [nameBusy, setNameBusy] = useState(false);
  const specialSuffix = !hideSpecSuffix && (status === "leader" || status === "kitten" || status === "newborn" || status.includes("apprentice"));

  async function randomizeName(part: "prefix" | "suffix" | "both") {
    if (nameBusy || !cat) return;
    setNameBusy(true);
    try {
      let name = await clangenRunner.getRandomCatName(catID);
      for (let i = 0; i < 8 && ((part !== "suffix" && name.prefix === prefix) || (part !== "prefix" && !specialSuffix && name.suffix === suffix)); i++) {
        name = await clangenRunner.getRandomCatName(catID);
      }
      if (part !== "suffix") setPrefix(name.prefix);
      if (part !== "prefix" && !specialSuffix) setSuffix(name.suffix);
    } catch {
      alert("Could not generate a name. Please try again.");
    } finally {
      setNameBusy(false);
    }
  }

  async function handleSubmit() {
    const e: CatEdit = {
      status: status,
      prefix: prefix,
      suffix: suffix,
      mates: mates,
      gender: gender,
      pronouns: pronouns,
    };
    const t: Toggles = {
      preventKits: preventKits,
      preventMates: preventMates,
      preventRetire: preventRetire,
    };
    e.toggles = t;
    e.hideSpecialSuffix = hideSpecSuffix;
    e.adoptiveParents = adoptiveParents;
    if (isApprentice) {
      e.mentor = mentor;
    }
    if (afterlife !== "") {
      e.afterlife = afterlife;
    }
    if (notes !== "") {
      e.notes = notes;
    }
    try { await clangenRunner.editCat(catID, e); navigate(`/cats/${catID}`); } catch (error) { alert(String(error)); }
  }

  function handleChangeRole(value: string) {
    if (isApprentice && value !== status) {
      clangenRunner
        .getPotentialMentors(value)
        .then((mentors) => setPotentialMentors(mentors));
      setMentor("");
    }
    setStatus(value);
  }

  function handleRemoveMate(index: number) {
    setMates(mates.filter((_, i) => i !== index));
  }

  function handleRemoveAdoptiveParent(index: number) {
    setAdoptiveParents(adoptiveParents.filter((_, i) => i !== index));
  }

  useEffect(() => {
    clangenRunner.getCat(catID).then((c) => {
      if (c) {
        document.title = `Editing ${c.name.display} | ClanGen Simulator`;
      }
      setCat(c);
      if (c.mentor) {
        setMentor(c.mentor.ID);
      }
      setPrefix(c.name.prefix);
      setSuffix(c.name.suffix);
      setStatus(c.careerRole==="nursery apprentice" ? "nursery apprentice" : c.status==="warrior" && ["permanent queen","nursery caretaker"].includes(c.parenthood?.career||"") ? "queen" : c.status);
      setMates(c.mates.map((mate) => mate.ID));
      setPreventRetire(c.toggles.preventRetire);
      setPreventKits(c.toggles.preventKits);
      setPreventMates(c.toggles.preventMates);
      setHideSpecSuffix(c.name.specSuffixHidden);
      setGender(c.gender);
      setPronouns(c.pronouns);

      let afterlifeLocation = "";
      if (c.dead) {
        if (c.inDarkForest) {
          afterlifeLocation = "dark forest";
        } else if (c.outside) {
          afterlifeLocation = "unknown residence";
        } else {
          afterlifeLocation = "starclan";
        }
      }
      setAfterlife(afterlifeLocation);

      setAdoptiveParents(c.adoptiveParents.map((parent) => parent.ID));

      clangenRunner
        .getPotentialMentors(c.careerRole==="nursery apprentice"?"nursery apprentice":c.status)
        .then((mentors) => setPotentialMentors(mentors));

      for (const mate of c.mates) {
        potentialMateMap.current[mate.ID] = mate;
      }
      for (const parent of c.adoptiveParents) {
        potentialAdoptiveParentsMap.current[parent.ID] = parent;
      }
    });

    clangenRunner.getPotentialMates(catID).then((mates) => {
      setPotentialMates(mates);
    });

    clangenRunner.getPotentialAdoptiveParents(catID).then((parents) => {
      setPotentialAdoptiveParents(parents);
    });

    clangenRunner.getCatNotes(catID).then((n) => {
      if (n) {
        setNotes(n);
      }
    });
  }, [catID]);

  return (
    <BasePage crumbs={crumbs}>
      <fieldset>
        <legend>Name</legend>
        <div className="cat-edit-form__row" style={{ display: "flex", alignItems: "center", gap: ".5em", flexWrap: "wrap" }}>
          <label htmlFor="name-prefix">Prefix</label>
          <input id="name-prefix" type="text" value={prefix} onChange={e => setPrefix(e.currentTarget.value)} disabled={nameBusy} style={{ flex: "1 1 7em", minWidth: 0, font: "inherit" }} />
          <button type="button" disabled={!cat || nameBusy} onClick={() => randomizeName("prefix")} aria-label="Randomize prefix"><TbDice3 size={20} /> Prefix</button>
        </div>
        <div className="cat-edit-form__row" style={{ display: "flex", alignItems: "center", gap: ".5em", flexWrap: "wrap" }}>
          <label htmlFor="name-suffix">Suffix</label>
          <input id="name-suffix" type="text" value={suffix} onChange={e => setSuffix(e.currentTarget.value)} disabled={nameBusy} style={{ flex: "1 1 7em", minWidth: 0, font: "inherit" }} />
          <button type="button" disabled={!cat || nameBusy || specialSuffix} onClick={() => randomizeName("suffix")} aria-label="Randomize suffix"><TbDice3 size={20} /> Suffix</button>
        </div>
        <button type="button" disabled={!cat || nameBusy} onClick={() => randomizeName("both")}><TbDice3 size={20} /> {specialSuffix ? "Randomize name (keep role suffix)" : "Randomize full name"}</button>
        {specialSuffix && <p><small>Special role suffix is preserved.</small></p>}
      </fieldset>

      {cat && cat.dead && (
        <EditAfterlife value={afterlife} setValue={setAfterlife} />
      )}

      {cat && !cat.dead && !cat.outside && (
        <>
          <div className="cat-edit-form__row">
            <Select
              label="Role:"
              disabled={disableSelectStatus}
              options={statusOptions}
              value={status}
              onChange={handleChangeRole}
              noEmpty
            />
          </div>
        </>
      )}

      {cat && !cat.outside && (
        <>
          <EditGender cat={cat} value={gender} setValue={setGender} />
          <EditPronouns value={pronouns} setValue={setPronouns} />
        </>
      )}

      {cat && !cat.dead && !cat.outside && (
        <>
          {["young adult", "adult", "senior adult", "senior"].includes(
            cat.age,
          ) && (
            <fieldset>
              <legend>Mates</legend>
              {mates.map((mateID, index) => (
                <div key={mateID + "_" + index}>
                  <Link to={`/cats/${mateID}`} target="_blank">
                    {potentialMateMap.current[mateID]?.name.display}
                  </Link>{" "}
                  <button onClick={() => handleRemoveMate(index)}>
                    Remove
                  </button>
                </div>
              ))}

              <Select
                value={selectedMate}
                options={potentialMateOptions}
                onChange={(value) => {
                  setSelectedMate(value);
                }}
              />
              <button
                onClick={() => {
                  setMates([...mates, selectedMate]);
                  setSelectedMate("");
                }}
                disabled={selectedMate === ""}
              >
                Add mate
              </button>
            </fieldset>
          )}

          <fieldset>
            <legend>Adoptive Parents</legend>
            {adoptiveParents.map((parentID, index) => (
              <div key={parentID + "_" + index}>
                <Link to={`/cats/${parentID}`} target="_blank">
                  {potentialAdoptiveParentsMap.current[parentID]?.name.display}
                </Link>{" "}
                <button onClick={() => handleRemoveAdoptiveParent(index)}>
                  Remove
                </button>
              </div>
            ))}

            <Select
              value={selectedAdoptiveParent}
              options={potentialAdoptiveParentsOptions}
              onChange={(value) => {
                setSelectedAdoptiveParent(value);
              }}
            />
            <button
              onClick={() => {
                setAdoptiveParents([
                  ...adoptiveParents,
                  selectedAdoptiveParent,
                ]);
                setSelectedAdoptiveParent("");
              }}
              disabled={selectedAdoptiveParent === ""}
            >
              Add Adoptive Parent
            </button>
          </fieldset>

          <fieldset>
            <legend>Toggles</legend>

            <Checkbox
              label="Prevent retiring automatically"
              checked={preventRetire}
              onChange={() => setPreventRetire(!preventRetire)}
            />
            <Checkbox
              label="Prevent adopting or having kits"
              checked={preventKits}
              onChange={() => setPreventKits(!preventKits)}
            />
            <Checkbox
              label="Prevent having romantic interactions with non-mates"
              checked={preventMates}
              onChange={() => setPreventMates(!preventMates)}
            />
            <Checkbox
              label="Hide special role suffixes"
              checked={hideSpecSuffix}
              onChange={() => setHideSpecSuffix(!hideSpecSuffix)}
            />
          </fieldset>

          {isApprentice && (
            <div>
              <Select
                label="Mentor"
                disabled={disableSelectStatus}
                options={potentialMentorOptions}
                value={mentor}
                onChange={setMentor}
              />
            </div>
          )}
        </>
      )}

      <fieldset>
        <legend>Notes</legend>
        <textarea
          onChange={(e) => setNotes(e.target.value)}
          value={notes}
          style={{
            width: "95%",
            maxWidth: "95%",
            resize: "none",
            height: "20em",
            fontSize: "16px",
          }}
        ></textarea>
      </fieldset>

      <div className="submit">
        <button tabIndex={0} disabled={!cat || nameBusy} onClick={handleSubmit}>
          Submit
        </button>
      </div>
    </BasePage>
  );
}

export default CatEditPage;
