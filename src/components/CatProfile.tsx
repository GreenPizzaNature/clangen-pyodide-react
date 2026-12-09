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

function Individuality({cat}:{cat:Cat}){
  const data=cat.individuality;
  if(!data)return null;
  return <details className="manage-section" style={{marginTop:8}}><summary>Personality &amp; beliefs</summary><p>Secondary traits: {data.secondary.join(", ")}</p>{Object.entries(data.axes).map(([name,value])=><div key={name} style={{display:"flex",alignItems:"center",gap:8,margin:"6px 0"}}><span style={{flex:1,textTransform:"capitalize"}}>{name}</span><progress style={{width:"35%"}} max={100} value={value}/><span>{value}</span></div>)}<h4>Personal beliefs</h4><p><small>Higher scores indicate stronger support.</small></p>{Object.entries(data.beliefs).map(([name,value])=><div key={name}>{name}: {value}/100</div>)}</details>;
}

function CatProfile({ cat, compact = false }: { cat: Cat; compact?: boolean }) {

  const [showExp, setShowExp] = useState<Boolean>(false);

  useEffect(() => {
    const showExpValue = localStorage.getItem("show-exp-value");
    if (showExpValue) {
      setShowExp(true);
    }
  }, [])
  if(compact) return <div className="cat-identity">
      <strong className="cat-identity__rank">{cat.queenDuty ? (cat.parenthood?.career === "training" ? "nursery trainee" : cat.parenthood?.career || "queen") : cat.status}</strong>
      <div>{cat.moons} <Pluralize num={cat.moons}>moon</Pluralize> · {cat.age}</div>
      <div>{cat.gender} · {cat.trait}</div>
      {cat.parenthood && <div style={{marginTop:8,lineHeight:1.5}}><strong>Desire for kits: {cat.parenthood.desire}/100</strong><div>Preferred family: {cat.parenthood.preference}</div><div>Children: {cat.parenthood.children}</div></div>}
      <Individuality cat={cat}/>
      {cat.lives != null && <div><b>{cat.lives}</b> remaining {cat.lives===1?"life":"lives"}</div>}
    </div>;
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
        <li>{cat.queenDuty ? (cat.parenthood?.career === "training" ? "nursery trainee" : cat.parenthood?.career || "queen") : cat.status} </li>
        {cat.parenthood && <li>Desire for kits: {cat.parenthood.desire}/100 · {cat.parenthood.preference} · {cat.parenthood.children} children{cat.parenthood.career && ` · ${cat.parenthood.career}`}</li>}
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
      <Individuality cat={cat}/>
    </>
  );
}

export default CatProfile;
