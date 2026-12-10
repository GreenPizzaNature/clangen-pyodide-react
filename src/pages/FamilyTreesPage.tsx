import {useMemo,useState,type ReactNode} from "react";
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
 const [view,setView]=useState("branches"),[search,setSearch]=useState(""),[expanded,setExpanded]=useState<string[]>([]),[trail,setTrail]=useState<string[]>([]);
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
 const parentIDs=new Set([...parents.values(),...adopted.values()].flat());
 const ended=(c:Cat)=>c.dead&&(c.generation===1||(c.generation==null&&!(parents.get(c.ID)||[]).length&&!(adopted.get(c.ID)||[]).length))&&!parentIDs.has(c.ID);
 const activeFounders=founders.filter(c=>!ended(c)&&parentIDs.has(c.ID));
 const waitingFounders=founders.filter(c=>!c.dead&&!parentIDs.has(c.ID));
 const endedFounders=founders.filter(ended);
 const selected=activeFounders.find(c=>c.ID===root)||activeFounders[0];
 const levels=useMemo(()=>{
  const depth=new Map<string,number>();
  if(!selected)return depth;
  const queue=[selected.ID];depth.set(selected.ID,0);
  for(let i=0;i<queue.length;i++){const id=queue[i];for(const child of kids.get(id)||[]){if(!depth.has(child)){depth.set(child,depth.get(id)!+1);queue.push(child);}}}
  return depth;
 },[selected,kids]);
 const groups=new Map<number,Cat[]>();
 for(const [id,depth] of levels){const c=by.get(id);if(!c||ended(c)||(!showDead&&c.dead))continue;const gen=c.generation??depth+1;groups.set(gen,[...(groups.get(gen)||[]),c]);}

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
 const inspect=(id:string)=>{if(person&&person.ID!==id)setTrail(old=>[...old,person.ID]);setFocus(id);setView("relatives");setSearch("");};
 const visibleCat=(c:Cat)=>showDead||!c.dead;
 const matches=(c:Cat)=>visibleCat(c)&&c.name.display.toLowerCase().includes(search.trim().toLowerCase());
 const toggle=(id:string)=>setExpanded(old=>old.includes(id)?old.filter(x=>x!==id):[...old,id]);
 const node=(c:Cat)=><div key={c.ID} className={"tree-cat "+(c.sex==="male"?"tree-male":"tree-female")+(c.dead?" tree-dead":"")+(person?.ID===c.ID?" tree-selected":"")}>
  <button className="tree-inspect" onClick={()=>inspect(c.ID)} title={c.name.display}><CatDisplay cat={c} w="56px" h="56px"/><strong>{c.name.display}</strong></button>
  <small>{c.dead?t("Deceased","사망"):c.status} · {c.moons} {t("moons","달")}</small>
  <Link className="tree-profile-link" to={`/cats/${c.ID}`}>{t("Profile","프로필")} →</Link>
 </div>;
 const branch=(id:string,path:string[],depth:number):ReactNode=>{
  const c=by.get(id);if(!c||path.includes(id)||ended(c))return null;
  const next=children(id).filter(x=>!path.includes(x)&&x!==id&&by.has(x)&&!ended(by.get(x)!));
  const key=[...path,id].join("/");
  const open=depth===0||expanded.includes(key);
  return <div className="tree-lineage" key={key}>
    <div className="tree-lineage-head">{visibleCat(c)?node(c):<small>{c.name.display} · {t("Deceased ancestor","사망한 조상")}</small>}
    {!!next.length&&<button className="tree-expand" aria-expanded={open} disabled={depth===0} onClick={()=>toggle(key)}>{open?"▾":"▸"} {next.length} {t("children","자녀")}</button>}</div>
    {open&&next.length>0&&<div className="tree-descendants">{next.map(child=>branch(child,[...path,id],depth+1))}</div>}
  </div>
 };
 return <BasePage><div className="family-trees"><h2>{t("Family trees","가계도")}</h2>
 {q.isLoading?<p>{t("Loading family records…","가족 기록 불러오는 중…")}</p>:q.isError?<p>{t("Unable to load family records.","가족 기록을 불러올 수 없습니다.")}</p>:!selected?<p>{t("No established bloodlines yet. Founders appear below until they have children.","아직 이어지는 혈통이 없습니다.")}</p>:<>
 <div className="tree-toolbar"><label>{t("Founding bloodline","시조 혈통")}<select value={selected.ID} onChange={e=>{setRoot(e.target.value);setFocus("");setTrail([]);setExpanded([]);setSearch("");setView("branches")}}><optgroup label={t("Continuing bloodlines","이어지는 혈통")}>{activeFounders.map(c=><option key={c.ID} value={c.ID}>{c.name.display} · {t("Gen","세대")} {c.generation??1}</option>)}</optgroup></select></label>
 <div className="tree-switch">{[["branches",t("Branches","혈통")],["generations",t("Generations","세대")],["relatives",t("Relatives","친족")]].map(([id,label])=><button key={id} aria-pressed={view===id} onClick={()=>{setView(id);setSearch("")}}>{label}</button>)}</div>
 <input aria-label={t("Search cats","고양이 검색")} placeholder={t("Find a cat in this bloodline…","혈통에서 고양이 검색…")} value={search} onChange={e=>setSearch(e.target.value)}/>
 <details><summary>{t("Display options","표시 옵션")}</summary><div className="tree-options"><label><input type="checkbox" checked={adopt} onChange={e=>setAdopt(e.target.checked)}/>{t("Include adoption","입양 포함")}</label><label><input type="checkbox" checked={showDead} onChange={e=>setShowDead(e.target.checked)}/>{t("Show deceased","사망한 고양이 표시")}</label><span className="tree-male">{t("Male","수컷")}</span><span className="tree-female">{t("Female","암컷")}</span></div></details></div>
 <p className="tree-count">{levels.size} {t("main tree members","가계도 구성원")} · {groups.size} {t("visible generations","표시된 세대")}</p>
 {search.trim()?<section><h3>{t("Search results","검색 결과")}</h3><div className="tree-row">{[...levels.keys()].map(id=>by.get(id)!).filter(matches).map(c=>node(c))}</div></section>:view==="branches"?<section><p><small>{t("Open a branch to see its children. Tap a sprite to explore relatives.","가지를 펼쳐 자녀를 보고 고양이를 눌러 친족을 확인하세요.")}</small></p><button onClick={()=>setExpanded([])}>{t("Collapse branches","가지 접기")}</button>{branch(selected.ID,[],0)}</section>:view==="generations"?<section>{[...groups.entries()].sort((a,b)=>a[0]-b[0]).map(([gen,cats],i)=><details key={selected.ID+":"+gen} className="tree-generation" open={i<2?true:undefined}><summary>{t("Generation","세대")} {gen}</summary><div className="tree-row">{cats.map(c=><div key={c.ID} className="tree-branch">{node(c)}<small>{ps(c.ID).map(id=>by.get(id)?.name.display).filter(Boolean).join(" + ")}</small></div>)}</div></details>)}</section>:person&&<section className="tree-relative-panel">
 <div className="tree-person"><button disabled={!trail.length} onClick={()=>{setFocus(trail[trail.length-1]);setTrail(old=>old.slice(0,-1))}}>← {t("Back","뒤로")}</button><button onClick={()=>{setFocus(selected.ID);setTrail([])}}>{t("Founder","시조")}</button></div>
 <div className="tree-row">{node(person)}</div><h3>{person.name.display} — {t("Extended family","확대 가족")}</h3>
 {relatives.map(([label,items],i)=>{const cats=uniq(items).map(id=>by.get(id)!).filter(visibleCat);if(!cats.length)return null;return <details key={person.ID+":"+label} className="tree-relative-group" open={i===1||i===3||i===7?true:undefined}><summary>{label} ({cats.length})</summary><div className="tree-row">{cats.map(c=>node(c))}</div></details>})}
 </section>}
 </>}
 {!q.isLoading&&!q.isError&&waitingFounders.length>0&&<details className="tree-relative-group"><summary>{t("Founders without kits yet","아직 자녀가 없는 시조")} ({waitingFounders.length})</summary><p>{t("These founders move into the main bloodline list when they have recorded children.","자녀가 생기면 주요 혈통 목록으로 이동합니다.")}</p><div className="tree-row">{waitingFounders.map(c=><div key={c.ID} className={"tree-cat "+(c.sex==="male"?"tree-male":"tree-female")}><Link to={`/cats/${c.ID}`}><CatDisplay cat={c} w="56px" h="56px"/><strong>{c.name.display}</strong></Link><small>{c.status} · {c.moons} {t("moons","달")}</small></div>)}</div></details>}
 {!q.isLoading&&!q.isError&&endedFounders.length>0&&<details className="tree-relative-group"><summary>{t("Extinct founding bloodlines","끊긴 시조 혈통")} ({endedFounders.length})</summary><p>{t("Deceased founders without recorded children. These cats do not need separate family trees.","기록된 자녀가 없는 사망한 시조입니다.")}</p><div className="tree-row">{endedFounders.map(c=><div key={c.ID} className={"tree-cat tree-dead "+(c.sex==="male"?"tree-male":"tree-female")}><Link to={`/cats/${c.ID}`}><CatDisplay cat={c} w="56px" h="56px"/><strong>{c.name.display}</strong></Link><small>{t("Deceased","사망")} · {c.moons} {t("moons","달")}</small></div>)}</div></details>}
 </div></BasePage>
}
export default FamilyTreesPage;
