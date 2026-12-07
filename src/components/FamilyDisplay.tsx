import { Link } from "react-router";
import { useEffect,useState } from "react";
import { Cat,Family } from "../python/types";
import { clangenRunner } from "../python/clangenRunner";
import { language } from "../language";
import CatDisplay from "./CatDisplay";
import "../styles/family.css";

const unique=(cats:Cat[])=>Array.from(new Map(cats.filter(c=>c&&c.ID).map(c=>[c.ID,c])).values());
function FamilyDisplay({family,cat}:{family:Family;cat:Cat}){
 const [extended,setExtended]=useState<{grandparents:Cat[];grandchildren:Cat[]}|null>(null);
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState(false);
 const ko=language()==="ko";
 const t=(en:string,kr:string)=>ko?kr:en;
 useEffect(()=>{setExtended(null);setLoading(false);setError(false)},[cat.ID]);
 async function expand(){
   setLoading(true);setError(false);
   try{
     const [parents,children]=await Promise.all([
       Promise.all(unique(family.parents).map(c=>clangenRunner.getFamily(c.ID))),
       Promise.all(unique(family.children).map(c=>clangenRunner.getFamily(c.ID)))
     ]);
     setExtended({grandparents:unique(parents.flatMap(f=>f.parents)).filter(c=>c.ID!==cat.ID),grandchildren:unique(children.flatMap(f=>f.children)).filter(c=>c.ID!==cat.ID)});
   }catch(e){console.error(e);setError(true)}finally{setLoading(false)}
 }
 const node=(c:Cat,focus=false)=><Link key={c.ID} to={`/cats/${c.ID}`} className={"genealogy-cat"+(focus?" genealogy-focus":"")+(c.dead?" genealogy-dead":"")} aria-label={c.name.display+" — "+c.status} title={c.name.display}>
   <CatDisplay cat={c} w="64px" h="64px"/>
   <strong>{c.name.display}</strong>
   <small>{c.dead?t("Deceased","사망"):c.outside?t("Outside Clan","클랜 외부"):c.status} · {c.moons} {t("moons","달")}</small>
   {c.generation!=null&&<small>{t("Gen","세대")} {c.generation}</small>}
 </Link>;
 const tier=(title:string,cats:Cat[],empty:string)=><section className="genealogy-tier"><h4>{title}</h4><div className="genealogy-row">{unique(cats).length?unique(cats).map(c=>node(c)):<small>{empty}</small>}</div></section>;
 return <div className="genealogy">
   <h3>{t("Family tree","가계도")}</h3>
   <p><small>{t("Tap any cat to explore their profile and family. Deceased cats remain visible.","고양이를 누르면 프로필과 가족을 볼 수 있습니다. 사망한 고양이도 표시됩니다.")}</small></p>
   {extended&&tier(t("Grandparents","조부모"),extended.grandparents,t("Unknown","알 수 없음"))}
   {extended&&<div className="genealogy-line" aria-hidden="true"/>}
   {tier(t("Parents","부모"),family.parents,t("Unknown parents","알 수 없는 부모"))}
   {!!cat.adoptiveParents?.length&&tier(t("Adoptive parents","양부모"),cat.adoptiveParents,"")}
   <div className="genealogy-line" aria-hidden="true"/>
   <section className="genealogy-tier"><h4>{t("Selected cat","선택한 고양이")}</h4><div className="genealogy-row">{node(cat,true)}</div></section>
   {tier(t("Mates","짝"),cat.mates||[],t("No mates","짝 없음"))}
   {tier(t("Siblings","형제자매"),family.siblings,t("No known siblings","알려진 형제자매 없음"))}
   <div className="genealogy-line" aria-hidden="true"/>
   {tier(t("Children","자녀"),family.children,t("No known children","알려진 자녀 없음"))}
   {extended&&<><div className="genealogy-line" aria-hidden="true"/>{tier(t("Grandchildren","손주"),extended.grandchildren,t("No known grandchildren","알려진 손주 없음"))}</>}
   {!extended&&<button disabled={loading} onClick={expand}>{loading?t("Loading…","불러오는 중…"):t("Show grandparents & grandchildren","조부모와 손주 보기")}</button>}
   {error&&<p role="alert">{t("Could not load extended family. Try again.","가족 정보를 불러오지 못했습니다. 다시 시도하세요.")}</p>}
 </div>
}
export default FamilyDisplay;
