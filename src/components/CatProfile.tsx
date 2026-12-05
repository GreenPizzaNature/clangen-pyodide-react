import { Link } from "react-router";
import { Cat } from "../python/types";
import Pluralize from "./generic/Pluralize";
import { Fragment } from "react/jsx-runtime";
import { useEffect, useState } from "react";

function CommaSeparatedProfileLinks({ cats }: { cats: Cat[] }) {
  return (
    <>
      {cats.map((cat, index) => {
        const divider = cats.length - 1 === index ? "" : ", ";
        return (
          <Fragment key={`comma_${cat.ID}`}>
            <Link tabIndex={0} to={`/cats/${cat.ID}`}>
              {cat.name.display}
            </Link>
            {divider}
          </Fragment>
        );
      })}
    </>
  );
}

function CatProfile({ cat }: { cat: Cat }) {

  const [showExp, setShowExp] = useState<Boolean>(false);

  useEffect(() => {
    const showExpValue = localStorage.getItem("show-exp-value");
    if (showExpValue) {
      setShowExp(true);
    }
  }, [])
  return (
    <>
      <ul className="row-list cat-profile__list">
        <li>{cat.gender}</li>
        <li>{cat.age}</li>
        <li>{cat.trait}</li>
        {cat.ambition && <li>ambition: {cat.ambition}{cat.ambitionProgress && <> — {cat.ambitionProgress}</>}</li>}
        {!!cat.reputationLabels?.length && <li>reputation: {cat.reputationLabels.join(', ')}</li>}
        <li>{cat.skillString} </li>
        <li>
          {cat.moons.toString()} <Pluralize num={cat.moons}>moon</Pluralize>
        </li>
        <li>{cat.status} </li>
        {cat.fertility && <li>fertility: {cat.fertility} ({cat.fertilityMultiplier}×)</li>}
        {cat.lives !== undefined && <li>remaining lives: {cat.lives}</li>}
        <li>backstory: {cat.backstory}</li>
        <li>
          experience: {cat.experienceLevel}
          {showExp && 
            <>{" "}({cat.experience})</>
          }
        </li>
        {cat.mentor && (
          <li>
            mentor:{" "}
            <Link tabIndex={0} to={`/cats/${cat.mentor.ID}`}>
              {cat.mentor.name.display}
            </Link>
          </li>
        )}
        {cat.apprentices.length > 0 && (
          <li>
            <Pluralize num={cat.apprentices.length}>apprentice</Pluralize>:{" "}
            <CommaSeparatedProfileLinks cats={cat.apprentices} />
          </li>
        )}
        {cat.formerApprentices.length > 0 && (
          <li>
            <Pluralize num={cat.formerApprentices.length}>
              former apprentice
            </Pluralize>
            : <CommaSeparatedProfileLinks cats={cat.formerApprentices} />
          </li>
        )}
        {cat.parents.length > 0 && (
          <li>
            <Pluralize num={cat.parents.length}>parent</Pluralize>:{" "}
            <CommaSeparatedProfileLinks cats={cat.parents} />
          </li>
        )}
        {cat.mates.length > 0 && (
          <li>
            <Pluralize num={cat.mates.length}>mate</Pluralize>:{" "}
            <CommaSeparatedProfileLinks cats={cat.mates} />
          </li>
        )}
      </ul>
      {!!cat.specializedSkills?.length && <details style={{marginTop:".6em",maxWidth:"100%"}}>
        <summary>Skills &amp; natural aptitude</summary>
        <div style={{padding:".5em",minWidth:0}}>
          <small>Learned skill (0–100) is separate from natural learning speed.</small>
          {cat.specializedSkills.map(s=><div key={s.name} style={{marginTop:".65em"}}><b>{s.name}{s.specialty ? " — specialty" : ""}</b><div>{s.level}/100 · {s.aptitude} ({s.multiplier}×)</div><progress aria-label={s.name+" skill"} value={s.level} max={100} style={{width:"100%"}}/></div>)}
        </div>
      </details>}
    </>
  );
}

export default CatProfile;
