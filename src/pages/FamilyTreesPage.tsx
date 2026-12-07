import {useMemo,useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {Link} from "react-router";
import BasePage from "../layout/BasePage";
import CatDisplay from "../components/CatDisplay";
import {clangenRunner} from "../python/clangenRunner";
import {Cat} from "../python/types";
import {language} from "../language";
import "../styles/family-trees.css";

const ids=(items:Cat[]|undefined):string[]=>Array.from(new Set((items||[]).map(c=>typeof c==="string"?c:c?.ID).filter(Boolean)));
function FamilyTreesPage(){
 const ko=language()==="ko",t=(a:string,b:string)=>ko?b:a;
 const q=useQuery({queryKey:["family-tree-roster"],queryFn:()=>clangenRunner.getCats()});
 const [root,setRoot]=useState(""),[focus,setFocus]=useState(""),[adopt,setAdopt]=useState(true),[showDead,setShowDead]=useState(true);
 const graph=useMemo(()=>{
  const all=(q.data||[]).filter(c=>!c.pendingRecruit);
  const by=new Map(all.map(c=>[c.ID,c]));
  const parents=new Map(all.map(c=>[c.ID,ids(c.parents).filter(id=>by.has(id))]));
  const adopted=new Map(all.map(c=>[c.ID,ids(c.adoptiveParents).filter(id=>by.has(id))]));
  // Some engine versions include adoptive parents in the general parent list.
  for(const c of all)parents.set(c.ID,(parents.get(c.ID)||[]).filter(id=>!adopted.get(c.ID)?.includes(id)));
  const kids=new Map<string,string[]>();
  for(const c of all)for(const id of new Set([...(parents.get(c.ID)||[]),...(adopt?adopted.get(c.ID)||[]:[])])){const list=kids.get(id)||[];list.push(c.ID);kids.set(id,list);}
  const founders=all.filter(c=>(c.generation===1||(!(parents.get(c.ID)||[]).length&&!(adopted.get(c.ID)||[]).length))&&(!c.outside||c.dead||kids.has(c.ID))).sort((a,b)=>Number(b.generation===1)-Number(a.generation===1)||b.moons-a.moons||a.name.display.localeCompare(b.name.display));
  return {all,by,parents,adopted,kids,founders};
 },[q.data,adopt]);
 const {by,parents,adopted,kids,founders}=graph;
 const selected=founders.find(c=>c.ID===root)||founders[0];
 const levels=useMemo(()=>{
  const depth=new Map<string,number>();
  if(!selected)return depth;
  const queue=[selected.ID];depth.set(selected.ID,0);
  for(let i=0;i<queue.length;i++){const id=queue[i];for(const child of kids.get(id)||[]){if(!depth.has(child)){depth.set(child,depth.get(id)!+1);queue.push(child);}}}
  return depth;
 },[selected,kids]);
 const groups=new Map<number,Cat[]>();
 for(const [id,depth] of levels){const c=by.get(id);if(!c||(!showDead&&c.dead))continue;const gen=c.generation??depth+1;groups.set(gen,[...(groups.get(gen)||[]),c]);}
 const person=by.get(focus)||selected;
 const ps=(id:string)=>Array.from(new Set([...(parents.get(id)||[]),...(adopt?adopted.get(id)||[]:[])]));
 const children=(id:string)=>kids.get(id)||[];
 const siblings=(id:string)=>Array.from(new Set(ps(id).flatMap(children))).filter(x=>x!==id);
 const uniq=(a:string[])=>Array.from(new Set(a)).filter(id=>id!==person?.ID&&by.has(id));
 const relatives=person?[
  [t("Grandparents","조부모"),uniq(ps(person.ID).flatMap(ps))],
  [t("Parents","부모"),parents.get(person.ID)||[]],
  [t("Adoptive parents","양부모"),adopted.get(person.ID)||[]],
  [t("Siblings","형제자매"),siblings(person.ID)],
  [t("Aunts & uncles","이모·고모·삼촌"),uniq(ps(person.ID).flatMap(siblings))],
  [t("Cousins","사촌"),uniq(ps(person.ID).flatMap(siblings).flatMap(children))],
  [t("Mates","짝"),ids(person.mates)],
  [t("Children","자녀"),children(person.ID)],
  [t("Nieces & nephews","조카"),uniq(siblings(person.ID).flatMap(children))],
  [t("Grandchildren","손주"),uniq(children(person.ID).flatMap(children))]
 ] as [string,string[]][]:[];
 const node=(c:Cat,detail=false)=><div key={c.ID} className={"tree-cat "+(c.sex==="male"?"tree-male":"tree-female")+(c.dead?" tree-dead":"")+(person?.ID===c.ID?" tree-selected":"")}>
  <Link to={`/cats/${c.ID}`} title={c.name.display}><CatDisplay cat={c} w="64px" h="64px"/><strong>{c.name.display}</strong></Link>
  <small>{c.dead?t("Deceased","사망"):c.status} · {c.moons} {t("moons","달")}</small>
  {!detail&&<button onClick={()=>setFocus(c.ID)}>{t("Relatives","친족")}</button>}
 </div>;
 return <BasePage><div className="family-trees"><h2>{t("Family trees","가계도")}</h2>
 {q.isLoading?<p>{t("Loading family records…","가족 기록 불러오는 중…")}</p>:q.isError?<p>{t("Unable to load family records.","가족 기록을 불러올 수 없습니다.")}</p>:!selected?<p>{t("No recorded founders.","기록된 시조가 없습니다.")}</p>:<>
 <label>{t("Choose a founding bloodline","시조 혈통 선택")} <select value={selected.ID} onChange={e=>{setRoot(e.target.value);setFocus("")}}>{founders.map(c=><option key={c.ID} value={c.ID}>{c.name.display} · {t("Gen","세대")} {c.generation??1}</option>)}</select></label>
 <p>{levels.size} {t("family members including founder","명의 가족 (시조 포함)")}</p>
 <div className="tree-options"><label><input type="checkbox" checked={adopt} onChange={e=>setAdopt(e.target.checked)}/>{t("Include adoption","입양 포함")}</label><label><input type="checkbox" checked={showDead} onChange={e=>setShowDead(e.target.checked)}/>{t("Show deceased","사망한 고양이 표시")}</label><span className="tree-male">{t("Male","수컷")}</span><span className="tree-female">{t("Female","암컷")}</span></div>
 {[...groups.entries()].sort((a,b)=>a[0]-b[0]).map(([gen,cats])=><section key={gen} className="tree-generation"><h3>{t("Generation","세대")} {gen}</h3><div className="tree-row">{cats.map(c=><div key={c.ID} className="tree-branch">{node(c)}<small>{ps(c.ID).map(id=>by.get(id)?.name.display).filter(Boolean).join(" + ")}</small></div>)}</div></section>)}
 {person&&<section className="tree-relative-panel"><h3>{person.name.display} — {t("Extended family","확대 가족")}</h3>{relatives.map(([label,items])=>{const cats=uniq(items).map(id=>by.get(id)!).filter(c=>showDead||!c.dead);return <section key={label}><h4>{label} ({cats.length})</h4><div className="tree-row">{cats.length?cats.map(c=>node(c,true)):<small>{t("None recorded","기록 없음")}</small>}</div></section>})}</section>}
 </>}</div></BasePage>
}
export default FamilyTreesPage;
