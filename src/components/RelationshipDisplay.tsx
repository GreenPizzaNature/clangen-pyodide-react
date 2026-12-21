import { Link } from "react-router";
import { useState } from "react";
import { Cat, Relationship } from "../python/types";
import CatDisplay from "./CatDisplay";
import ProgressBar from "./generic/ProgressBar";
import { TbFileDots } from "react-icons/tb";

import "../styles/relationships-page.css";

// TODO: switch alert to Dialog
function RelationshipDisplay({ relationship }: { relationship: Relationship }) {
  return (
    <details className="relationship"><summary><strong>{relationship.cat_to.name.display}</strong> · {relationship.cat_to.status}
        <span className="relationship-labels">{relationship.relationshipTypes?.map(label => <span key={label} className="relationship-label">{label}</span>)}</span>
      </summary>
      <Link to={`/cats/${relationship.cat_to_id}`}>
        <CatDisplay cat={relationship.cat_to} />
        {relationship.cat_to.name.display}
      </Link>{" "}
      <button
        onClick={() => {
          if (relationship.log.length === 0) {
            alert("No relationship log found.");
          } else {
            alert(relationship.log.join("\n\n"));
          }
        }}
        className="icon-button"
      >
        <TbFileDots />
      </button>
      <details><summary>{relationship.grudge?"Active grudge · View history":"Relationship history"}</summary>{relationship.grudge&&<p>{relationship.grudge.severity} grudge: {relationship.grudge.text}</p>}{relationship.bondHistory?.length?[...relationship.bondHistory].reverse().map((h,i)=><p key={i}><strong>Moon {h.moon}</strong> · {h.text}<br/><small>{Object.entries(h.changes).map(([k,v])=>k.replace(/_/g," ")+" "+(v>0?"+":"")+v).join(" · ")}</small></p>):<p>{relationship.dislike>=20||relationship.jealousy>=30?"Cause unknown":"No recorded history yet"}</p>}</details>
      <ul className="row-list">
        <li>
          romantic love
          <ProgressBar value={relationship.romantic_love.valueOf()} />
        </li>
        <li>
          platonic like
          <ProgressBar value={relationship.platonic_like.valueOf()} />
        </li>
        <li>
          dislike
          <ProgressBar value={relationship.dislike.valueOf()} />
        </li>
        <li>
          admiration
          <ProgressBar value={relationship.admiration.valueOf()} />
        </li>
        <li>
          comfort
          <ProgressBar value={relationship.comfortable.valueOf()} />
        </li>
        <li>
          jealousy
          <ProgressBar value={relationship.jealousy.valueOf()} />
        </li>
        <li>
          trust
          <ProgressBar value={relationship.trust.valueOf()} />
        </li>
      </ul>
    </details>
  );
}

const categories = ["Mates", "Family", "Mentors & apprentices", "Romantic interests", "Friends", "Rivals & enemies", "Other Clanmates", "Outsiders", "Deceased"] as const;
type Category = typeof categories[number];

function categoryFor(rel: Relationship, cat?: Cat): Category {
  const target = rel.cat_to;
  const id = rel.cat_to_id;
  if (target.dead) return "Deceased";
  if (target.outside || target.exiled) return "Outsiders";
  if (rel.mates || cat?.mates.some(c => c.ID === id)) return "Mates";
  const labels = rel.relationshipTypes ?? [];
  if (labels.some(l => ["parent", "adoptive parent", "child", "adopted child", "sibling", "littermate", "grandparent", "grandkit", "aunt / uncle", "niece / nephew", "cousin", "relative"].includes(l))) return "Family";
  if (rel.family || cat?.parents.some(c => c.ID === id) ||
      cat?.adoptiveParents.some(c => c.ID === id) ||
      target.parents.some(c => c.ID === rel.cat_from_id) ||
      target.adoptiveParents.some(c => c.ID === rel.cat_from_id)) return "Family";
  if (cat?.mentor?.ID === id || cat?.apprentices.some(c => c.ID === id) ||
      cat?.formerApprentices.some(c => c.ID === id) ||
      target.formerApprentices.some(c => c.ID === rel.cat_from_id)) return "Mentors & apprentices";
  if (labels.some(l => ["mentor", "apprentice", "former mentor", "former apprentice"].includes(l))) return "Mentors & apprentices";
  if (labels.some(l => ["crush", "mutual crush", "unreturned affection"].includes(l))) return "Romantic interests";
  if (Number(rel.dislike) >= 40) return "Rivals & enemies";
  if (Number(rel.platonic_like) >= 40 || Number(rel.romantic_love) >= 40) return "Friends";
  return "Other Clanmates";
}

function RelationshipsDisplay({ relationships, cat }: {
  relationships: Relationship[] | undefined;
  cat?: Cat;
}) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState("default");
  const [showDead, setShowDead] = useState(false);
  const [showOutside, setShowOutside] = useState(false);
  if (!relationships) return <p>Loading relationships...</p>;
  if (!relationships.length) return <p>This cat has no relationships you can view.</p>;
  const filtered = relationships.filter(rel =>
    (showDead || !rel.cat_to.dead) &&
    (showOutside || !(rel.cat_to.outside || rel.cat_to.exiled)) &&
    [rel.cat_to.name.display, ...(rel.relationshipTypes ?? [])].join(" ").toLowerCase().includes(search.trim().toLowerCase())
  );
  const sorted = [...filtered].sort((a, b) => {
    if (sort === "name") return a.cat_to.name.display.localeCompare(b.cat_to.name.display);
    if (sort === "age") return Number(b.cat_to.moons) - Number(a.cat_to.moons);
    if (sort === "affection") return Number(b.platonic_like) + Number(b.romantic_love) - Number(a.platonic_like) - Number(a.romantic_love);
    if (sort === "dislike") return Number(b.dislike) - Number(a.dislike);
    return 0;
  });
  return (
    <div className="relationship-browser">
      <div className="relationship-controls">
        <input aria-label="Search relationships" placeholder="Search cats or relationship types..." value={search} onChange={e => setSearch(e.target.value)} />
        <label>Sort: <select value={sort} onChange={e => setSort(e.target.value)}>
          <option value="default">Original order</option><option value="name">Name</option>
          <option value="age">Oldest first</option><option value="affection">Affection</option>
          <option value="dislike">Dislike</option>
        </select></label>
        <label><input type="checkbox" checked={showDead} onChange={e => setShowDead(e.target.checked)} /> Show deceased</label>
        <label><input type="checkbox" checked={showOutside} onChange={e => setShowOutside(e.target.checked)} /> Show outsiders</label>
        <small>{filtered.length} of {relationships.length} relationships</small>
      </div>
      {categories.map(group => {
        const members = sorted.filter(rel => categoryFor(rel, cat) === group);
        if (!members.length) return null;
        return <details key={group + (search.trim() ? "-search" : "")} className="relationship-group" open={search.trim() ? true : undefined}>
          <summary>{group} ({members.length})</summary>
          <div className="relationships-list">
            {members.map(rel => <RelationshipDisplay key={rel.cat_to_id} relationship={rel} />)}
          </div>
        </details>;
      })}
      {!filtered.length && <p>No matching relationships.</p>}
    </div>
  );
}

export default RelationshipsDisplay;
