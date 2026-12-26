# pylint: skip-file

import os
os.chdir("/mnt")

from pyodide.ffi import to_js
import js
import uuid
import json
import random

from scripts.game_structure.load_cat import load_cats, version_convert
from scripts.game_structure.game_essentials import game
from scripts.cat.cats import Cat, create_example_cats, BACKSTORIES
from scripts.cat.names import names
from scripts.cat.history import History
from scripts.cat.names import Name

# Book 1 canon naming pool; expand as subsequent books are reviewed.
_CANON_PREFIXES = ["Adder","Alder","Amber","Ant","Apple","Ash","Bark","Bay","Bee","Beech","Beetle","Berry","Birch","Bird","Black","Blaze","Bloom","Blossom","Blue","Bone","Boulder","Bracken","Bramble","Branch","Breeze","Briar","Bright","Brindle","Bristle","Broken","Brook","Brown","Bumble","Cedar","Cherry","Cinder","Cinnamon","Claw","Cloud","Clover","Cone","Copper","Crooked","Crow","Daisy","Dapple","Dark","Dawn","Dead","Dew","Dove","Dusk","Dust","Eagle","Echo","Ember","Fallow","Fawn","Feather","Fern","Ferret","Fidget","Fin","Finch","Fir","Fire","Fish","Flame","Flax","Flight","Flip","Flower","Fluff","Flutter","Fly","Fog","Fox","Freckle","Fringe","Frond","Frost","Furze","Golden","Goose","Gorse","Grass","Gravel","Gray","Gull","Half","Hare","Haven","Hawk","Hazel","Heather","Heavy","Heron","Hollow","Holly","Honey","Hop","Ice","Ivy","Jagged","Jay","Juniper","Kestrel","Kink","Kite","Lake","Larch","Lark","Leaf","Leap","Leopard","Light","Lightning","Lily","Lion","Little","Lizard","Long","Loud","Mallow","Maple","Midnight","Minnow","Mint","Mist","Misty","Mole","Moon","Morning","Moss","Mossy","Moth","Mouse","Mud","Myrtle","Nectar","Needle","Nettle","Night","Nut","Oak","Oat","Olive","One","Otter","Owl","Pale","Patch","Pebble","Perch","Petal","Pigeon","Pine","Plum","Pool","Poppy","Pounce","Prickle","Primrose","Puddle","Quail","Quick","Rabbit","Ragged","Rain","Rapid","Rat","Raven","Red","Reed","Ridge","Ripple","River","Robin","Root","Rose","Rowan","Running","Rush","Russet","Rustle","Sage","Sand","Sandy","Scorch","Sedge","Seed","Shade","Shadow","Sharp","Shell","Shimmer","Shine","Short","Shrew","Shy","Silky","Silver","Sky","Slate","Sleek","Small","Smoke","Snake","Snap","Snow","Soft","Song","Soot","Sorrel","Spark","Sparrow","Speckle","Spider","Spike","Spire","Splash","Spot","Spotted","Spruce","Squirrel","Starling","Stem","Stoat","Stone","Storm","Stream","Stripe","Stumpy","Sun","Sunny","Swallow","Swift","Tall","Talon","Tangle","Tawny","Thistle","Thorn","Thrift","Thunder","Tiger","Tiny","Toad","Torn","Tree","Trout","Tumble","Turtle","Twig","Violet","Vole","Weasel","Web","Wet","Whisker","Whisper","Whistle","White","Whorl","Willow","Wind","Wing","Wood","Wren","Yarrow","Yellow"]
_CANON_SUFFIXES = ["bark","beam","belly","berry","bird","blaze","bloom","branch","breeze","brook","burr","bush","claw","cloud","crawl","dapple","dawn","ear","eye","face","fall","fang","feather","fern","fire","flake","flight","flower","foot","frost","fur","glow","haze","heart","leaf","leap","leg","light","mist","moon","nose","pelt","petal","pool","poppy","ripple","scar","scratch","shade","shimmer","shine","sight","sky","song","splash","spots","spring","stem","step","sting","stone","storm","stream","strike","stripe","swoop","tail","throat","tooth","tuft","water","whisker","willow","wind","wing","wish"]
def _restrict_canon_pool(pool, allowed):
  if isinstance(pool, list):
    pool[:] = [v for v in pool if v in allowed] or list(allowed)
  elif isinstance(pool, dict):
    for value in pool.values():
      _restrict_canon_pool(value, allowed)
Name.names_dict["normal_prefixes"][:] = _CANON_PREFIXES
Name.names_dict["normal_suffixes"][:] = _CANON_SUFFIXES
# Approved outsider names remain separate from automatic Clan prefixes.
_CANON_OUTSIDER_ADDITIONS = ["Sol","Jingo","Hussar","Fritz","Pod","Jet","Merry","Chirp","Speckle","Smoky","Floss","Purdy"]
_outsider_pool = Name.names_dict.get("loner_names")
if isinstance(_outsider_pool, list):
  _outsider_pool.extend(n for n in _CANON_OUTSIDER_ADDITIONS if n not in _outsider_pool)
elif isinstance(_outsider_pool, dict):
  _loner_pool = _outsider_pool.get("loner")
  if isinstance(_loner_pool, list):
    _loner_pool.extend(n for n in _CANON_OUTSIDER_ADDITIONS if n not in _loner_pool)
for _key in ("clan_prefixes", "colour_prefixes", "biome_prefixes", "eye_prefixes"):
  _restrict_canon_pool(Name.names_dict.get(_key), _CANON_PREFIXES)
for _key in ("pelt_suffixes", "tortie_pelt_suffixes", "biome_suffixes"):
  _restrict_canon_pool(Name.names_dict.get(_key), _CANON_SUFFIXES)


from scripts.patrol.patrol import Patrol
from scripts.clan import Clan, clan_symbol_sprite
from scripts.events import events_class

# Disable unsolicited gender identity changes during monthly simulation.
# Existing identities and manual profile editing remain untouched.
def _skip_random_coming_out(self, cat):
  return None

type(events_class).coming_out = _skip_random_coming_out
from scripts.event_class import Single_Event
from scripts.clan import clan_class
from scripts.utility import get_alive_status_cats
from scripts.housekeeping.datadir import get_save_dir

import shutil

class CatCantWork(Exception):
  """Error thrown when a cat who can't work is made to work"""

class PairAlreadyMediatedError(Exception):
  """Error thrown when already mediated pair is made to mediate again."""

# Appearance diversity: use the engine's original generation and inheritance.
# These are generation-only settings; saved pelts are never rewritten.
def _configure_survival_coats():
  config = game.config["cat_generation"]
  config["base_female_tortie"] = 3
  config["base_heterochromia"] = 100
  config["wildcard_tortie"] = 7
  config["random_point_chance"] = 4

_configure_survival_coats()

# Give plain, randomly generated coats a second roll 40% of the time.
# Parent-based inheritance still uses the original engine implementation.
from scripts.cat.pelts import Pelt
_original_randomize_pattern_color = Pelt.randomize_pattern_color

def _survival_randomize_pattern_color(self, gender):
  white = _original_randomize_pattern_color(self, gender)
  if self.name in ("SingleColour", "TwoColour", "Smoke", "Singlestripe") and random.random() < 0.40:
    white = _original_randomize_pattern_color(self, gender)
  if not white and random.random() < 0.25:
    white = True
    if self.name == "SingleColour":
      self.name = "TwoColour"
  return white

Pelt.randomize_pattern_color = _survival_randomize_pattern_color

# Lower random mortality and condition incidence without suppressing death events
# after they occur. Larger denominators mean rarer events.
def _configure_survival_mortality():
  death = game.config["death_related"]
  for key in ("leader_death_chance", "classic_death_chance",
              "expanded_death_chance", "cruel season_death_chance"):
    if key in death:
      death[key] *= 2
  if "old_age_death_curve" in death:
    death["old_age_death_curve"] = 3.15
  conditions = game.config["condition_related"]
  for mode in ("classic", "expanded", "cruel season"):
    for kind in ("illness", "injury"):
      key = f"{mode}_{kind}_chance"
      if key in conditions:
        conditions[key] = int(conditions[key] * 1.5)

_configure_survival_mortality()

current_patrols = {}
clangensim_data = {}

# Generations disables native murder before victim selection or death.
# Read the current save on every call, so switching clans is safe.
_original_native_murder = type(events_class).handle_murder

def _survival_native_murder(self, cat):
  if clangensim_data.get("generations"):
    return None
  return _original_native_murder(self, cat)

type(events_class).handle_murder = _survival_native_murder

with open("resources/clansettings.json", "r", encoding="utf-8") as f:
    settings_dict = json.load(f)

def _repair_missing_ranks():
  if not game.clan:return
  for c in Cat.all_cats.values():
    if c.dead or c.outside or c.exiled or c.status is not None:continue
    if game.clan.leader is c:rank="leader"
    elif game.clan.deputy is c:rank="deputy"
    elif c.moons==0:rank="newborn"
    elif c.moons<6:rank="kitten"
    elif c.moons<12:rank="apprentice"
    else:rank="warrior"
    c.status=rank
    c.name.status=rank
    print(f"Recovered missing rank for {c.ID}: {rank}")

def load_clan():
  global clangensim_data
  clangensim_data = {}
  clan_list = game.read_clans()
  if clan_list:
      game.switches['clan_list'] = clan_list
      try:
          load_cats()
          version_info = clan_class.load_clan()
          version_convert(version_info)
          game.load_events()
      except Exception as e:
          print("File failed to load")
          if not game.switches['error_message']:
              game.switches[
                  'error_message'] = 'There was an error loading the cats file!'
              game.switches['traceback'] = e

      try:
        path = f"{get_save_dir()}/{game.clan.name}/.clangensim.json"
        with open(path, "r", encoding="utf8") as f:
          print("Loading clangensim data...")
          clangensim_data = json.load(f)
      except (FileNotFoundError, AttributeError):
        print("No clangensim-exclusive data found.")
      saved_settings=clangensim_data.get("clan_settings_v1",{})
      if isinstance(saved_settings,dict):game.clan.clan_settings.update(saved_settings)
      clangensim_data.pop("survival_illnesses", None)
      _repair_missing_ranks()
      _initialize_closed_clan()
      _migrate_grief_severity()
      _restore_manual_mentors()
      _unique_clan_names()

# Track admitted members rather than relying on their current backstory:
# a previously admitted cat may become lost and should be allowed to return.
# Keep a persistent admission ledger. Existing admitted cats and their returning
# lost members are not subject to recruitment approval.
def _initialize_closed_clan():
  if game.clan is None:
    return
  if "recruitment_members" not in clangensim_data:
    existing = set(clangensim_data.pop("closed_clan_members", []))
    existing.update(c.ID for c in Cat.all_cats.values()
                    if c.ID in game.clan.clan_cats and not c.outside)
    clangensim_data["recruitment_members"] = sorted(existing)
  clangensim_data.setdefault("pending_recruits", {})
  clangensim_data.setdefault("declined_recruits", [])
  clangensim_data.setdefault("war_prisoners", {})
  clangensim_data.setdefault("released_prisoners", [])

  # Repair unregistered Dawn guests left visible by earlier patrol versions.
  if "dawn" in clangensim_data:
    admitted=set(clangensim_data["recruitment_members"])
    pending=clangensim_data["pending_recruits"]
    excluded=set(clangensim_data["declined_recruits"])|set(clangensim_data["war_prisoners"])|set(clangensim_data["released_prisoners"])
    for cat in list(Cat.all_cats.values()):
      if cat.dead or cat.exiled or cat.ID in admitted or cat.ID in excluded or cat.ID in pending or cat.ID in clangensim_data.get("outside_parents_v1",{}):continue
      if cat.ID in game.clan.clan_cats or (not cat.outside and cat.status in ("warrior","apprentice")):
        if cat.moons==0 and any(pid in admitted for pid in (cat.parent1,cat.parent2,*cat.adoptive_parents)):continue
        pending[cat.ID]={"moon":game.clan.age,"rank":_recruitment_rank(cat)}
        cat.outside=True
        Cat.outside_cats[cat.ID]=cat

def _recruitment_rank(cat):
  if cat.moons == 0: return "newborn"
  if cat.moons < 6: return "kitten"
  if cat.moons < 12: return "apprentice"
  if cat.moons >= 120: return "elder"
  return "warrior"

def _hold_recruit(cat):
  if "dawn" in clangensim_data:
    cat.name.suffix=""
    cat.name.specsuffix_hidden=True
  # The underlying engine treats guests as outside cats until approval.
  # This avoids assigning them duties, food shares or normal Clan breeding.
  cat.gone()
  if cat.status in ("medicine cat", "deputy", "leader"):
    cat.status_change(_recruitment_rank(cat))
  if game.clan.deputy == cat:
    game.clan.deputy = None

def _review_newcomers():
  _initialize_closed_clan()
  admitted = set(clangensim_data["recruitment_members"])
  pending = clangensim_data["pending_recruits"]
  declined = set(clangensim_data["declined_recruits"])
  arrivals = []
  for cat in list(Cat.all_cats.values()):
    if cat.ID in admitted or cat.ID not in game.clan.clan_cats or cat.dead or cat.outside:
      continue
    if cat.ID not in pending and cat.ID not in declined:
      # Newly born or adopted kits of approved parents are automatic members.
      if cat.moons == 0 and any(pid in admitted for pid in (cat.parent1, cat.parent2,*cat.adoptive_parents)):
        admitted.add(cat.ID)
        continue
      if cat.ID in clangensim_data["war_prisoners"] or cat.ID in clangensim_data["released_prisoners"]:
        _hold_recruit(cat)
        continue
      pending[cat.ID] = {"moon": game.clan.age, "rank": cat.status}
      arrivals.append(str(cat.name))
    _hold_recruit(cat)
  for cid in list(pending):
    cat = Cat.all_cats.get(cid)
    if cat is None or cat.dead or cat.exiled:
      if pending[cid].get("rivalId"):
        _rival_return(pending[cid], cat, "dead" if cat is None or cat.dead else "departed")
      pending.pop(cid, None)
  clangensim_data["recruitment_members"] = sorted(admitted)
  return arrivals

def decide_recruitment(cat_id, accept):
  _initialize_closed_clan()
  pending = clangensim_data["pending_recruits"]
  cat = Cat.all_cats.get(cat_id)
  if cat_id not in pending or cat is None or cat.dead or cat.exiled:
    raise ValueError("This cat is no longer awaiting recruitment.")
  if accept:
    members = set(clangensim_data["recruitment_members"])
    # Use the Clan primitive rather than Cat.add_to_clan, which automatically
    # admits accompanying children. Each guest requires separate approval.
    cat.outside = False
    cat.exiled = False
    game.clan.add_to_clan(cat)
    game.clan.add_cat(cat)
    rank = pending[cat_id].get("rank")
    if rank not in ("warrior", "elder", "medicine cat", "mediator", "medicine cat apprentice", "mediator apprentice", "apprentice") or cat.moons < 6 or (rank.endswith("apprentice") and cat.moons >= 25):
      rank = _recruitment_rank(cat)
    cat.status_change(rank, resort=True)
    if "dawn" in clangensim_data:
      cat.name.suffix=""
      cat.name.specsuffix_hidden=not (rank in ("newborn","kitten","apprentice","medicine cat apprentice","mediator apprentice") and clangensim_data["dawn"].get("youngNamingEstablished",clangensim_data["dawn"].get("starNamingEstablished",False)))
    if "originalToggles" in pending[cat_id]:
      cat.no_kits, cat.no_mates = pending[cat_id]["originalToggles"]
    cat.create_relationships_new_cat()
    Cat.outside_cats.pop(cat.ID,None)
    if not any(c.ID==cat.ID for c in Cat.all_cats_list):Cat.all_cats_list.append(cat)
    members.add(cat.ID)
    clangensim_data["recruitment_members"] = sorted(members)
    _unique_clan_names()
    message = f"{cat.name} has been accepted as a permanent Clan member."
  else:
    declined = set(clangensim_data["declined_recruits"])
    declined.add(cat.ID)
    clangensim_data["declined_recruits"] = sorted(declined)
    message = f"{cat.name} was declined and will remain outside the Clan."
  if pending[cat_id].get("rivalId"):
    refugee=pending[cat_id].get("refugee")
    if refugee and accept:
      origin=next((o for o in game.clan.all_clans if o.name==pending[cat_id].get("clan")),None)
      if origin:
        policy=_rival_record(pending[cat_id]).get("leadership",{}).get("policies",{})
        if policy.get("diplomacy")=="aggressive":origin.relations=max(0,origin.relations-4)
    _rival_return(pending[cat_id], cat, "departed" if accept or refugee else "living")
    if not accept:
      cat.driven_out = True
  pending.pop(cat.ID, None)
  game.cur_events_list.append(Single_Event(message, "misc", [cat.ID]))
  Cat.sort_cats()

def unload_clan():
  game.mediated.clear()
  game.patrolled.clear()
  game.cat_to_fade.clear()
  Cat.outside_cats.clear()
  Cat.all_cats_list.clear()
  Cat.ordered_cat_list.clear()
  Cat.all_cats.clear()
  Patrol.used_patrols.clear()
  game.cur_events_list.clear()
  game.herb_events_list.clear()
  Cat.grief_strings.clear()

def reload_clan():
  unload_clan()
  load_clan()
  refresh_cats()
  Cat.sort_cats()
  current_patrols.clear()

def erase_clan():
  if os.path.isdir("/mnt/saves"):
    shutil.rmtree("/mnt/saves")

def id_list_to_dict_list(lst):
    return [cat_to_dict(Cat.all_cats[cid], 0) for cid in lst if cid in Cat.all_cats]

# New labels share the facet ranges of related original traits.
# Keep the underlying engine trait unchanged for event and translation compatibility.
_SURVIVAL_TRAIT_ALIASES = {
  "normal_traits": {
    "protective": "loyal",
    "patient": "calm",
    "resourceful": "cunning",
    "observant": "careful",
    "gentle": "compassionate",
    "reserved": "lonesome",
    "optimistic": "playful",
    "pessimistic": "gloomy",
    "diplomatic": "charismatic",
    "stubborn": "strict",
    "independent": "bold",
    "disciplined": "responsible",
    "devoted": "faithful",
    "skeptical": "thoughtful",
    "reckless": "daring",
    "cruel": "bloodthirsty",
    "secretive": "sneaky",
    "proud": "arrogant",
    "jealous": "competitive",
    "calculating": "cunning",
    "empathetic": "loving",
    "forgiving": "sincere",
    "restless": "adventurous",
    "mischievous": "childish",
    "perfectionist": "responsible"
  },
  "kit_traits": {
    "curious": "daydreamer",
    "clingy": "self-conscious",
    "energetic": "noisy",
    "inquisitive": "know-it-all",
    "gentle-hearted": "sweet",
    "cautious": "skittish",
    "imaginative": "daydreamer",
    "obedient": "polite",
    "demanding": "bossy",
    "mischievous": "unruly",
    "outgoing": "charming",
    "determined": "fearless"
  }
}

def _survival_trait_label(cat):
  personality = cat.personality
  group = "kit_traits" if personality.kit else "normal_traits"
  original = personality.trait
  aliases = sorted(label for label, base in _SURVIVAL_TRAIT_ALIASES[group].items()
                   if base == original)
  if not aliases:
    return original
  # Stable across reloads; changes naturally if the base personality changes.
  import hashlib
  key = (game.clan.name if game.clan else "") + ":" + str(cat.ID) + ":" + original
  index = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)
  return ([original] + aliases)[index % (len(aliases) + 1)]

# Stable individual fertility, with a 20% chance of inheriting a biological
# parent's fertility tier. Store the result so age and reloads never reroll it.
_SURVIVAL_FERTILITY = (
  ("exceptionally fertile", 1.75),
  ("high", 1.30),
  ("average", 1.0),
  ("low", 0.60),
  ("very low", 0.25),
  ("infertile", 0.0),
)

def _survival_fertility_index(cat, visiting=None):
  import hashlib
  records = clangensim_data.setdefault("survival_fertility", {})
  cid = str(cat.ID)
  if cid in records:
    return records[cid]
  digest = hashlib.sha256((game.clan.name + ":" + cid + ":fertility-v1").encode("utf8")).digest()
  roll = int.from_bytes(digest[:4], "big") % 100
  index = 0 if roll < 5 else 1 if roll < 20 else 2 if roll < 80 else 3 if roll < 95 else 4 if roll < 99 else 5
  visiting = set() if visiting is None else visiting
  if cid in visiting:
    return index
  visiting.add(cid)
  parents = [Cat.all_cats[pid] for pid in (cat.parent1, cat.parent2)
             if pid in Cat.all_cats and str(pid) not in visiting]
  if parents and int.from_bytes(digest[4:8], "big") % 100 < 20:
    parent = parents[digest[8] % len(parents)]
    index = _survival_fertility_index(parent, visiting)
  visiting.discard(cid)
  records[cid] = index
  return index

def _survival_fertility(cat):
  if "infertility" in cat.permanent_condition:
    return "infertile", 0.0
  label, multiplier = _SURVIVAL_FERTILITY[_survival_fertility_index(cat)]
  # Gradual additional decline beyond 60 moons, floor 20% of base.
  age_factor = max(0.20, 1.0 - max(0, cat.moons - 60) / 120.0)
  return label, multiplier * age_factor

from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
_original_balanced_kit_chance = Pregnancy_Events.get_balanced_kit_chance
_original_zero_moon_pregnant = Pregnancy_Events.handle_zero_moon_pregnant

def _parenthood_record(cat):
  import hashlib
  records=clangensim_data.setdefault("parenthood_v1",{})
  if cat.ID not in records:
    rng=random.Random(int(hashlib.sha256((game.clan.name+":"+cat.ID+":parenthood-v1").encode()).hexdigest()[:16],16))
    trait=_survival_trait_label(cat)
    desire=rng.choices([7,25,47,70,87,98],weights=[5,15,60,12,3,5])[0]
    records[cat.ID]={"desire":desire,"preference":_parenthood_preference(desire),"career":None,"training":0,"lastMoon":game.clan.age}
  return records[cat.ID]

def _parenthood_preference(desire):
  return "childfree" if desire<15 else "small" if desire<35 else "modest" if desire<60 else "large" if desire<80 else "very large" if desire<95 else "lifelong parent"

def _parenthood_count(cat):
  return len(set(cat.get_children()))

def _parenthood_intent(cat):
  rec=_parenthood_record(cat)
  target={"childfree":0,"small":2,"modest":4,"large":8,"very large":12,"lifelong parent":100000}[rec["preference"]]
  return rec["desire"]>=15 and _parenthood_count(cat)<target

def _parenthood_display(cat):
  return dict(_parenthood_record(cat),children=_parenthood_count(cat))

def _nursery_role(cat):
  if cat.status=="apprentice" and _parenthood_record(cat)["career"]=="nursery apprentice":return "nursery apprentice"
  if not _queen_duty(cat):return cat.status
  career=_parenthood_record(cat)["career"]
  return "nursery trainee" if career=="training" else career or "queen"

def _parenthood_tick():
  living=[c for c in Cat.all_cats.values() if _survival_active(c) and c.ID in game.clan.clan_cats]
  pending=clangensim_data.setdefault("parenthood_pregnancies_v1",{})
  for cid in list(pending):
    if cid not in game.clan.pregnancy_data:pending.pop(cid,None)
  for c in living:
    if c.moons<6:continue
    rec=_parenthood_record(c)
    if c.status=="apprentice":
      if rec["career"] is None and _development_record(c)["enjoys"] in ("kit care","kit protection","midwifery","emotional support") and random.random()<.25:
        rec["career"]="nursery apprentice"
        game.cur_events_list.append(Single_Event(f"{c.name} chooses to train as a nursery apprentice.",["ceremony"],[c.ID]))
      continue
    if c.moons<12:continue
    if rec["lastMoon"]==game.clan.age:continue
    rec["lastMoon"]=game.clan.age
    dev=_development_record(c)
    if random.random()<.15 and _parenthood_intent(c):
      delta=random.choice((-3,-1,1,3))
      if dev["emotions"]["grief"]>=50:delta-=3
      if dev["enjoys"]=="kit care":delta+=2
      rec["desire"]=max(0,min(100,rec["desire"]+delta))
      rec["preference"]=_parenthood_preference(rec["desire"])
    if c.status!="warrior":
      rec["career"]=None
      rec["training"]=0
      continue
    if _recovery_blocks_learning(c):continue
    if rec["career"]=="nursery apprentice":
      rec["career"]="permanent queen" if c.gender=="female" else "nursery caretaker"
      rec["training"]=0
      game.cur_events_list.append(Single_Event(f"{c.name} graduates as a {rec['career']}.",["ceremony"],[c.ID]))
    if rec["career"]=="training":
      rec["training"]+=1
      if rec["training"]>=3 and _special_skill_record(c)["points"]["kit care"]>=25:
        rec["career"]="permanent queen" if c.gender=="female" else "nursery caretaker"
        game.cur_events_list.append(Single_Event(f"{c.name} completes nursery training and becomes a {rec['career']}.",["misc"],[c.ID]))
    elif rec["career"] is None and dev["enjoys"] in ("kit care","kit protection","midwifery","emotional support") and random.random()<.08:
      rec["career"]="training"
      game.cur_events_list.append(Single_Event(f"{c.name} chooses to train in nursery care.",["misc"],[c.ID]))

def _generations_litter_wait(cat):
  children=[Cat.all_cats.get(cid) for cid in cat.get_children()]
  ages=[k.moons for k in children if k is not None and not k.dead]
  # Record actual births as well, so deceased kits do not reset the clock.
  last=clangensim_data.get("generations_last_litter_v1",{}).get(cat.ID)
  if last is not None:ages.append(max(0,game.clan.age-last))
  return min(ages) if ages else max(0,cat.moons-12)

def _generations_family_ready(c):
  return (_training_member(c) and c.moons>=12 and c.status not in ("newborn","kitten","apprentice","medicine cat apprentice","mediator apprentice","medicine cat") and not c.no_kits and c.birth_cooldown<=0 and not c.not_working() and "recovering from birth" not in c.injuries and _parenthood_intent(c) and _survival_fertility(c)[1]>0)

def _generations_family_deadline():
  if not clangensim_data.get("generations"):return
  clan=game.clan
  pending={pid for cid,d in clan.pregnancy_data.items() for pid in (cid,d.get("second_parent")) if pid}
  ready=[c for c in Cat.all_cats.values() if c.ID not in pending and _generations_family_ready(c)]
  for c in sorted(ready,key=_generations_litter_wait,reverse=True):
    if c.ID in pending or not _generations_family_ready(c):continue
    mates=[m for m in ready if m.ID not in pending and m.ID in c.mate and c.ID in m.mate and m.ID!=c.ID and (m.gender!=c.gender or clan.clan_settings["same sex birth"]) and not c.is_related(m,clan.clan_settings["first cousin mates"]) and _generations_family_ready(m)]
    mate=max(mates,key=_generations_litter_wait,default=None)
    if mate is None and (any(_survival_active(Cat.all_cats.get(mid)) for mid in c.mate) or not clan.clan_settings["single parentage"]):continue
    wait=min(_generations_litter_wait(c),_generations_litter_wait(mate)) if mate else _generations_litter_wait(c)
    if wait<22:continue
    _survival_zero_moon_pregnant(c,mate,clan)
    pending.update(pid for cid,d in clan.pregnancy_data.items() for pid in (cid,d.get("second_parent")) if pid)
    pending.add(c.ID)
    if mate:pending.add(mate.ID)

def _survival_balanced_kit_chance(first_parent, second_parent, affair, clan):
  chance = _original_balanced_kit_chance(first_parent, second_parent, affair, clan)
  # Adoption is not biological conception.
  if second_parent and first_parent.gender == second_parent.gender and not clan.clan_settings["same sex birth"]:
    return chance
  factor = _survival_fertility(first_parent)[1]
  if _survival_goal(first_parent) == 'raise a large family' and not _survival_goal_record(first_parent).get('achieved'):
    factor *= 1.20
  if second_parent:
    other_factor = _survival_fertility(second_parent)[1]
    factor = (factor * other_factor) ** .5 if factor > 0 and other_factor > 0 else 0
    if _survival_goal(second_parent) == 'raise a large family' and not _survival_goal_record(second_parent).get('achieved'):
      factor *= 1.20
  for parent in (first_parent,second_parent):
    if parent and parent.status in ("medicine cat","medicine cat apprentice"):
      tradition=_justice_beliefs(parent)["tradition"]
      factor*=max(.015,.12*(1-tradition/110))
  if second_parent:factor*=1-min(.4,_gene_relatedness(first_parent,second_parent)*.6)
  if factor <= 0:
    return 10**12
  # Native denominators are high (80 mated, 130 unmated before modifiers).
  # Boost small/stagnant clans without multiplying two low fertility penalties.
  living=[c for c in Cat.all_cats.values() if _survival_active(c) and c.ID in clan.clan_cats]
  population=len(living)
  young=sum(c.moons<12 for c in living)
  mated=second_parent is not None and second_parent.ID in first_parent.mate and first_parent.ID in second_parent.mate and not affair
  # Increase planned litters, especially for unmated generation challenges.
  scale=.28 if mated else .30
  if population<=12 and young<3:scale*=.60
  elif population<=25 and young<3:scale*=.80
  if young>=max(5,population*.30):scale*=1.6
  # Family preferences influence frequency, never litter size. Low intent retains a rare accidental chance.
  intents=[_parenthood_intent(p) for p in (first_parent,second_parent) if p is not None]
  if all(intents):
    # Desire affects frequency, not biological fertility or litter size.
    desires=[_parenthood_record(p)["desire"] for p in (first_parent,second_parent) if p is not None]
    boosts=[.65 if d<35 else 1.15 if d<60 else 1.65 if d<80 else 2.2 if d<95 else 3.0 for d in desires]
    factor*=sum(boosts)/len(boosts)
    if clangensim_data.get("generations"):
      factor*=1.15
      if any(_parenthood_count(p)==0 for p in (first_parent,second_parent) if p is not None):factor*=1.35
    if not _feature_enabled('mate formation') and second_parent is None:factor*=1.25
  else:
    factor*=.18 if any(intents) else .055
  # Keep accidental pregnancies at their previous baseline; planned litters can reach 25% per check.
  if not all(intents):
    scale*= (.42 if mated else .72)/(.28 if mated else .30)
  if clangensim_data.get("generations"):
    # Count nursery pressure and pregnancies already underway, not just population.
    nursery=sum(c.moons<6 for c in living)
    expected=nursery+3*len(clan.pregnancy_data)
    # Generations favors establishing bloodlines without flooding a full nursery.
    first_litter=any(_parenthood_count(p)==0 and _parenthood_intent(p) for p in (first_parent,second_parent) if p is not None)
    scale*=.65 if all(intents) else 1.0
    if first_litter and all(intents):scale*=.65
    if expected>=max(6,population*.25):scale*=1.6
    if expected>=max(12,population*.40):scale*=2
    if expected>=20:scale*=2
    denominator=max(7.0 if all(intents) else 12.0, chance * scale / factor)
    parents=[p for p in (first_parent,second_parent) if p is not None]
    if all(_generations_family_ready(p) for p in parents) and (mated or second_parent is None):
      wait=min(_generations_litter_wait(p) for p in parents)
      denominator=min(denominator,1.0 if wait>=22 else 2.0 if wait>=18 else 3.0 if wait>=12 else 5.0)
    return denominator
  if clan.game_mode=="expanded" and "dawn" not in clangensim_data:
    # Boost conception, not litter size; taper as the nursery fills.
    expected=sum(c.moons<6 for c in living)+3*len(clan.pregnancy_data)
    if expected<max(4,population*.18):
      scale*=.40 if all(intents) else .65 if any(intents) else .85
      if all(intents) and any(_parenthood_count(p)==0 for p in (first_parent,second_parent) if p is not None):
        scale*=.75
    elif expected<max(8,population*.30):
      scale*=.75 if all(intents) else .90
    else:
      scale*=1.5
  return max(4.0 if all(intents) else 5.0, chance * scale / factor)

def _survival_zero_moon_pregnant(cat, other_cat=None, clan=None):
  if cat.moons<12 or (other_cat is not None and other_cat.moons<12):return
  if not all(_parenthood_intent(p) for p in (cat,other_cat) if p is not None):return
  if _survival_fertility(cat)[1] <= 0 or (other_cat and _survival_fertility(other_cat)[1] <= 0):
    return
  clan=clan if clan is not None else game.clan
  if not clan.clan_settings.get("medicine cat relationships",True) and any(p.status in ("medicine cat","medicine cat apprentice") for p in (cat,other_cat) if p is not None):return
  if not _survival_active(cat) or (other_cat and not _survival_active(other_cat)):return
  if other_cat and (cat.is_related(other_cat,clan.clan_settings["first cousin mates"]) or cat.ID==other_cat.ID):return
  # Do not allow a second conception while either parent already has a pregnancy.
  pending={pid for cid,d in clan.pregnancy_data.items() for pid in (cid,d.get("second_parent")) if pid}
  if cat.ID in pending or (other_cat and other_cat.ID in pending):return
  before=set(clan.pregnancy_data)
  before_cats=set(Cat.all_cats)
  result=_original_zero_moon_pregnant(cat, other_cat, clan)
  if any(k.ID not in before_cats and cat.ID in (k.parent1,k.parent2) for k in Cat.all_cats.values()):
    for parent in (cat,other_cat):
      if parent:parent.birth_cooldown=max(parent.birth_cooldown,game.config["pregnancy"]["birth_cooldown"])
  for cid in set(clan.pregnancy_data)-before:
    parents=[p for p in (cat,other_cat) if p is not None]
    intents=[_parenthood_intent(p) for p in parents]
    kind="planned" if all(intents) else "accidental" if any(intents) else "unwanted"
    clangensim_data.setdefault("parenthood_pregnancies_v1",{})[cid]={"kind":kind,"secret":any(p.status=="medicine cat" for p in parents)}
  return result

Pregnancy_Events.get_balanced_kit_chance = staticmethod(_survival_balanced_kit_chance)
Pregnancy_Events.handle_zero_moon_pregnant = staticmethod(_survival_zero_moon_pregnant)

_original_family_second_parent=Pregnancy_Events.get_second_parent
def _family_second_parent(cat,clan):
  cat.mate[:]=[cid for cid in cat.mate if Cat.all_cats.get(cid) is not None]
  chosen,affair=_original_family_second_parent(cat,clan)
  def eligible(other):
    if not _survival_active(other) or other.ID not in clan.clan_cats or other.ID==cat.ID:return False
    if other.no_kits or other.moons<12 or other.birth_cooldown>0 or "recovering from birth" in other.injuries:return False
    if cat.is_related(other,clan.clan_settings["first cousin mates"]):return False
    adoption=cat.gender==other.gender and not clan.clan_settings["same sex birth"] and clan.clan_settings["same sex adoption"]
    if adoption:return True
    if cat.gender==other.gender and not clan.clan_settings["same sex birth"]:return False
    return _survival_fertility(other)[1]>0
  if clangensim_data.get("generations"):
    planned=[m for cid in cat.mate if (m:=Cat.all_cats.get(cid)) is not None and eligible(m) and _parenthood_intent(m) and cat.ID in m.mate]
    if planned:return random.choice(planned),False
  if chosen is not None and eligible(chosen):return chosen,affair
  mates=[Cat.all_cats.get(cid) for cid in cat.mate]
  available=[m for m in mates if eligible(m) and cat.ID in m.mate]
  if available:return random.choice(available),False
  # Preserve native no-single-parent behavior for cats with unavailable mates,
  # rather than silently turning a failed pairing into an unknown-parent litter.
  return chosen,affair
Pregnancy_Events.get_second_parent=staticmethod(_family_second_parent)
_original_family_check_second=Pregnancy_Events.check_second_parent
def _family_check_second(cat,other,single,affair,same_birth,same_adoption):
  if cat.moons<12 or (other is not None and other.moons<12):return False,False
  if not all(_parenthood_intent(p) for p in (cat,other) if p is not None):return False,False
  if other is not None:
    if not _training_member(other) or other.ID==cat.ID or cat.is_related(other,game.clan.clan_settings["first cousin mates"]):return False,False
    pending={pid for cid,d in game.clan.pregnancy_data.items() for pid in (cid,d.get("second_parent")) if pid}
    if cat.ID in pending or other.ID in pending:return False,False
  return _original_family_check_second(cat,other,single,affair,same_birth,same_adoption)
Pregnancy_Events.check_second_parent=staticmethod(_family_check_second)


# Medical expansion: register the same definitions in both engine dictionaries.
# All numbers are game-balance parameters, not veterinary advice.
from scripts.cat import cats as _medical_cats
from scripts.events_module.condition_events import Condition_Events as _MedicalEvents
from copy import deepcopy as _medical_copy

_MEDICAL_INJURIES = {
  # severity, untreated/treated duration, mortality denominator, risks, herbs
  "concussion": ("major",3,2,180, [("headache",6),("balance disorder",65)], ["poppy","thyme"]),
  "broken ribs": ("major",4,3,160,[("raspy lungs",70)],["poppy","comfrey"]),
  "broken pelvis": ("major",6,4,120,[("chronic back pain",40),("arthritis",65)],["comfrey","poppy"]),
  "difficult birth": ("major",4,3,150,[("blood loss",18),("an infected wound",25)],["raspberry","cobwebs","marigold"]),
  "miscarriage": ("major",2,1,0,[("blood loss",30),("grief stricken",12)],["raspberry","poppy","thyme"]),
  "muscle tear": ("major",3,2,0,[("chronic nerve pain",85)],["comfrey","ragwort","poppy"]),
  "torn claw": ("minor",2,1,0,[("an infected wound",20)],["marigold","cobwebs"]),
}
_MEDICAL_CHRONIC = {
  # severity, monthly mortality denominator, flare/complication risks, herbs
  "asthma": ("minor",0,[("whitecough",35)],["coltsfoot","lungwort"]),
  "arthritis": ("minor",0,[("joint pain",12)],["ragwort","juniper"]),
  "missing eye": ("minor",0,[],[]),
  "infertility": ("minor",0,[],[]),
  "balance disorder": ("minor",0,[("constantly dizzy",65)],["thyme"]),
  "chronic anxiety": ("minor",0,[("constant nightmares",20)],["thyme","poppy"]),
  "weakened immune system": ("minor",0,[("running nose",25),("whitecough",50)],["lungwort","juniper"]),
  "trauma-related nightmares": ("minor",0,[("constant nightmares",12)],["thyme","poppy"]),
  "chronic nerve pain": ("minor",0,[("phantom pain",15),("sore",20)],["poppy","ragwort"]),
  "dental disease": ("minor",0,[("stomachache",40),("an infected wound",75)],["marigold","poppy"]),
  "heart disease": ("minor",220,[("shock",75)],["juniper"]),
  "kidney disease": ("minor",250,[("dehydrated",30),("stomachache",45)],["moss"]),
  "chronic fatigue": ("minor",0,[("sore",18)],["thyme","ragwort"]),
  "chronic digestive problems": ("minor",0,[("stomachache",15),("diarrhea",25)],["juniper"]),
  "chronic back pain": ("minor",0,[("joint pain",18),("sore",15)],["comfrey","poppy"]),
  "partial hearing loss": ("minor",0,[],[]),
  "low vision": ("minor",0,[],[]),
  "limb difference": ("minor",0,[],[]),
  "joint instability": ("minor",0,[],[]),
  "persistent tremor": ("minor",0,[],[]),
  "seizure disorder": ("minor",0,[],[]),
  "chronic migraine": ("minor",0,[],[]),
  "persistent depressive symptoms": ("minor",0,[],[]),
  "panic disorder": ("minor",0,[],[]),
  "post-traumatic stress": ("minor",0,[],[]),
  "compulsive behaviors": ("minor",0,[],[]),
}
def _medical_mortality(n):
  return {age: (max(1,int(n*factor)) if n else 0) for age,factor in
          (("newborn",.45),("kitten",.6),("adolescent",.9),("young adult",1),
           ("adult",1),("senior adult",.8),("senior",.5))}
def _medical_risks(items):
  return [{"name":n,"chance":chance} for n,chance in items]
def _register_medical_expansion():
  for name,(severity,duration,treated,mortality,risks,herbs) in _MEDICAL_INJURIES.items():
    definition={"severity":severity,"duration":duration,"medicine_duration":treated,
      "mortality":_medical_mortality(mortality),"risks":_medical_risks(risks),
      "illness_infectiousness":[],"also_got":[],"cause_permanent":[],"herbs":herbs}
    _medical_cats.INJURIES[name]=_medical_copy(definition)
    _MedicalEvents.INJURIES[name]=_medical_copy(definition)
    _MedicalEvents.INJURY_HEALED_STRINGS[name]=[f"m_c has recovered from {name}.",f"m_c's {name} has healed."]
    _MedicalEvents.INJURY_DEATH_STRINGS[name]=[f"m_c died from complications of {name}."]
    _MedicalEvents.INJURY_RISK_STRINGS[name]={risk:[f"m_c develops {risk} while recovering from {name}.",f"m_c develops {risk} while recovering from {name}."] for risk,_ in risks}
  for name,(severity,mortality,risks,herbs) in _MEDICAL_CHRONIC.items():
    # Congenital incidence is handled by our explicit, rare rolls below.
    definition={"severity":severity,"congenital":"never","moons_until":0,
      "mortality":_medical_mortality(mortality),"risks":_medical_risks(risks),
      "illness_infectiousness":[],"herbs":herbs}
    if name in _medical_cats.PERMANENT:continue
    _medical_cats.PERMANENT[name]=_medical_copy(definition)
    _MedicalEvents.PERMANENT[name]=_medical_copy(definition)
    _MedicalEvents.CONGENITAL_CONDITION_GOT_STRINGS[name]=[f"m_c is diagnosed with {name}.",f"m_c is diagnosed with {name}."]
    _MedicalEvents.PERM_CONDITION_RISK_STRINGS[name]={risk:[f"m_c experiences {risk} related to {name}.",f"m_c experiences {risk} related to {name}."] for risk,_ in risks}
_register_medical_expansion()

_original_medical_herbs = _MedicalEvents.use_herbs
def _medical_herbs(cat, condition, conditions, source):
  if condition in _MEDICAL_INJURIES and condition in cat.injuries:
    conditions = cat.injuries
  elif condition in _MEDICAL_CHRONIC and condition in cat.permanent_condition:
    conditions = cat.permanent_condition
  return _original_medical_herbs(cat, condition, conditions, source)
_MedicalEvents.use_herbs = staticmethod(_medical_herbs)

_MEDICAL_ALIASES={"low vision":"failing eyesight","limb difference":"born without a leg","seizure disorder":"seizure prone","chronic migraine":"persistent headaches"}
def _medical_normalize(cat):
  for alias,canonical in _MEDICAL_ALIASES.items():
    if alias not in cat.permanent_condition:continue
    previous=cat.permanent_condition.pop(alias)
    cat.permanent_condition.setdefault(canonical,previous)
    known=clangensim_data.get("kit_disability_notices_v1",{}).get(cat.ID,[])
    if alias in known:
      known.remove(alias)
      if canonical not in known:known.append(canonical)

def _medical_add(cat,name,reason,born=False):
  name=_MEDICAL_ALIASES.get(name,name)
  if name in cat.injuries or name in cat.permanent_condition or cat.dead:
    return False
  if name in _MEDICAL_INJURIES:
    cat.get_injured(name,event_triggered=True)
  else:
    if not cat.get_permanent_condition(name,born_with=born,event_triggered=True):
      return False
    if name=="missing eye":
      if not any(s in cat.pelt.scars for s in ("LEFTBLIND","RIGHTBLIND","BOTHBLIND")):
        cat.pelt.scars.append(random.choice(("LEFTBLIND","RIGHTBLIND")))
  game.cur_events_list.append(Single_Event(f"{cat.name} {reason} ({name}).","health",[cat.ID]))
  return True

# Generate a cause at the moment a new custom injury or diagnosis occurs.
# Do not invent past causes or alter the original condition probabilities.
_MEDICAL_ACCIDENT_STORIES={
  "torn claw":("snags a claw on a tangled root while crossing rough ground","catches a claw between two stones","tears a claw while scrambling over fallen timber"),
  "muscle tear":("lands awkwardly after leaping over a fallen branch","overextends a muscle while scrambling up a steep slope","strains a muscle trying to free a trapped paw"),
  "concussion":("strikes their head after slipping on uneven ground","is struck on the head by a falling branch","hits their head while scrambling through a narrow rocky passage"),
  "broken ribs":("falls against a rock after losing their footing","is struck in the chest by a falling branch","is pinned briefly beneath a shifting log"),
  "broken pelvis":("falls from a rocky ledge and lands heavily on their hindquarters","is caught beneath a heavy fallen branch","slips down a steep bank and strikes their hip against a rock")
}
_MEDICAL_DIAGNOSIS_STORIES={
  "chronic anxiety":("has been struggling with persistent fear and restlessness, and the medicine cats recognize an ongoing condition",),
  "chronic fatigue":("continues to feel exhausted despite rest, prompting the medicine cats to investigate",),
  "chronic digestive problems":("has recurring stomach trouble that persists beyond ordinary illness",),
  "asthma":("has repeated bouts of wheezing and difficulty breathing, which the medicine cats recognize as a chronic condition",),
  "weakened immune system":("has been unusually susceptible to illness, leading the medicine cats to suspect a weakened immune system",),
  "arthritis":("develops persistent stiffness and joint pain, especially after resting",),
  "dental disease":("struggles to chew prey, and an examination reveals problems with their teeth",),
  "chronic back pain":("experiences persistent soreness along their back that does not resolve with rest",),
  "heart disease":("has recurring weakness and breathlessness, leading the medicine cats to suspect a heart condition",),
  "kidney disease":("shows persistent changes in thirst and energy, prompting concern about a chronic kidney condition",),
  "infertility":("is found to be unable to have biological kits",)
}
_MEDICAL_DIAGNOSIS_STORIES.update({
 "partial hearing loss":("has difficulty hearing calls from one side and is found to have reduced hearing",),
 "low vision":("has persistent difficulty seeing clearly, even in familiar surroundings",),
 "limb difference":("has a lasting difference in limb structure and learns to move in their own way",),
 "joint instability":("experiences recurring joint instability during ordinary movement",),
 "persistent tremor":("has recurring involuntary shaking that persists even at rest",),
 "seizure disorder":("experiences recurrent seizures and is placed under observation",),
 "chronic migraine":("has recurring episodes of head pain and sensitivity to light",),
 "persistent depressive symptoms":("has experienced a prolonged loss of interest and low mood, and receives ongoing support",),
 "panic disorder":("experiences repeated episodes of intense fear even in safe surroundings",),
 "post-traumatic stress":("continues to experience distressing reminders of a frightening event",),
 "compulsive behaviors":("struggles with repetitive behaviors that interfere with everyday routines",)
})
def _medical_reason(cat,name):
  # Known complications take precedence over a newly generated accident.
  if name=="concussion" and "head damage" in cat.injuries:
    return "shows signs of a concussion following their existing head injury"
  if name=="balance disorder" and "head damage" in cat.injuries:
    return "develops persistent balance difficulties after their head injury"
  if name=="missing eye" and "damaged eyes" in cat.injuries:
    return "loses an eye after their existing eye injury fails to heal"
  if name in ("chronic back pain","chronic nerve pain") and "broken back" in cat.injuries:
    return "develops persistent pain following their serious back injury"
  if name in ("trauma-related nightmares","chronic anxiety") and ("lingering shock" in cat.injuries or "lasting grief" in cat.permanent_condition):
    return "continues to struggle with the emotional aftermath of a distressing experience"
  if name=="infertility" and "recovering from birth" in cat.injuries and "blood loss" in cat.injuries:
    return "is found to have lasting reproductive complications following a difficult birth"
  choices=_MEDICAL_ACCIDENT_STORIES.get(name) or _MEDICAL_DIAGNOSIS_STORIES.get(name)
  return random.choice(choices) if choices else "is diagnosed with an ongoing condition of uncertain origin"

# Persistent progression for acquired illnesses, separate from stable disabilities.
# Values are fictional game balance, not real-world clinical probabilities.
_PROGRESSIVE_DISEASES=("dental disease","heart disease","kidney disease")
_FLARE_CONDITIONS=("asthma","arthritis","balance disorder","chronic anxiety","chronic nerve pain","chronic fatigue","chronic digestive problems","chronic back pain","trauma-related nightmares","joint instability","persistent tremor","seizure disorder","chronic migraine","persistent depressive symptoms","panic disorder","post-traumatic stress","compulsive behaviors")
_original_chronic_work=Cat.not_working
def _chronic_not_working(cat):
  if _original_chronic_work(cat):return True
  if game.clan is None or game.clan.game_mode=="classic":return False
  records=clangensim_data.get("chronic_progression_v1",{}).get(cat.ID,{})
  for name in _PROGRESSIVE_DISEASES+_FLARE_CONDITIONS:
    if name not in cat.permanent_condition:continue
    record=records.get(name,{})
    if record.get("flare",False) or cat.permanent_condition[name].get("severity")=="severe":return True
  return False
Cat.not_working=_chronic_not_working

def _chronic_prepare():
  # Managed heart and kidney conditions use one mortality roll below, not
  # both the native fixed roll and the new stage-dependent roll.
  if game.clan.game_mode=="classic":return
  for cat in Cat.all_cats.values():
    for name in ("heart disease","kidney disease"):
      if name in cat.permanent_condition:cat.permanent_condition[name]["mortality"]=0

def _chronic_tick():
  if game.clan.game_mode=="classic":return
  state=clangensim_data.setdefault("chronic_progression_v1",{})
  moon=game.clan.age
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  healers=[c for c in living if c.status=="medicine cat" and not c.not_working()]
  for cat in living:
    records=state.setdefault(cat.ID,{})
    fatal=[]
    for name in _PROGRESSIVE_DISEASES+_FLARE_CONDITIONS:
      condition=cat.permanent_condition.get(name)
      if condition is None:
        records.pop(name,None)
        continue
      onset=condition.get("moon_start",moon)
      age_with=max(0,moon-onset) if isinstance(onset,(int,float)) else 0
      old_age=max(0,min(1.5,(cat.moons-90)/65))
      herbs=_MEDICAL_CHRONIC[name][3]
      available=[h for h in herbs if game.clan.herbs.get(h,0)>0]
      cared=bool(available and any(h.ID!=cat.ID for h in healers))
      if name in ("persistent depressive symptoms","panic disorder","post-traumatic stress","compulsive behaviors"):
        cared=any(h.ID!=cat.ID for h in healers) or any(_survival_active(rel.cat_to) and rel.trust>=65 for rel in cat.relationships.values())
      if cat.ID in (h.ID for h in healers) and available:cared=True
      rec=records.get(name)
      if rec is None:
        # Existing saves start with a reasonable stage inferred from time ill,
        # not a fresh diagnosis, without inventing past events.
        burden=min(82,12+age_with*(1.7+old_age*.8)) if name in _PROGRESSIVE_DISEASES else 0
        rec={"burden":burden,"flare":False,"lastMoon":-1}
        records[name]=rec
      if rec.get("lastMoon")==moon:continue
      rec["lastMoon"]=moon
      previous=condition.get("severity","minor")
      old_flare=rec.get("flare",False)
      if name in _PROGRESSIVE_DISEASES:
        change=random.uniform(-1.5,3.5)+old_age*(1.5 if name!="dental disease" else 1.0)
        if cared:change-=1.2
        if name in ("heart disease","kidney disease") and any(n!=name and n in cat.permanent_condition for n in ("heart disease","kidney disease")):change+=.8
        rec["burden"]=max(8,min(100,rec["burden"]+change))
        burden=rec["burden"]
        severity="severe" if burden>=72 else "major" if burden>=40 else "minor"
        condition["severity"]=severity
        if name in ("heart disease","kidney disease"):condition["mortality"]=0
        flare_chance={"minor":.08,"major":.28,"severe":.65}[severity]
        if cared:flare_chance*=.70
        rec["flare"]=random.random()<flare_chance
        if severity!=previous:
          _justice_event_text=f"{cat.name}'s {name} "+("worsens" if ("minor","major","severe").index(severity)>("minor","major","severe").index(previous) else "stabilizes")+f" ({severity})."
          game.cur_events_list.append(Single_Event(_justice_event_text,"health",[cat.ID]))
        if name in ("heart disease","kidney disease"):
          risk={"minor":.004,"major":.025,"severe":.085}[severity]*(1+old_age*.6)
          if cared:risk*=.65
          if rec["flare"]:risk*=1.2
          fatal.append((name,min(.22,risk)))
      else:
        # Chronic symptoms fluctuate; most months remain manageable.
        flare_chance=(.12+old_age*.055)*(.65 if cared else 1)
        rec["flare"]=random.random()<flare_chance
        condition["severity"]="major" if rec["flare"] else "minor"
      if rec["flare"] and not old_flare:
        symptoms={"dental disease":"pain while eating","heart disease":"weakness and breathlessness","kidney disease":"exhaustion and dehydration"}
        game.cur_events_list.append(Single_Event(f"{cat.name} needs rest because of {symptoms.get(name,'a flare of '+name)}.","health",[cat.ID]))
      elif old_flare and not rec["flare"] and condition["severity"]!="severe":
        game.cur_events_list.append(Single_Event(f"{cat.name}'s symptoms of {name} ease.","health",[cat.ID]))
    # At most one disease-related life loss per cat per moon; leader lives
    # remain meaningful and a lost life does not cure a chronic disease.
    for name,risk in fatal:
      if cat.dead:break
      if random.random()>=risk:continue
      if cat.status=="leader":game.clan.leader_lives=max(0,game.clan.leader_lives-1)
      cat.die()
      event=f"{cat.name} "+("dies from complications of " if cat.dead else "loses a life to ")+name+"."
      History.add_death(cat,death_text=event)
      game.cur_events_list.append(Single_Event(event,["health","birth_death"],[cat.ID]))
      game.herb_events_list.append(event)
      break

def _medical_tick():
  if not _feature_enabled("medical expansion"):return
  # At most two spontaneous diagnoses/accidents per Clan moon. Existing
  # injury complications and pregnancy outcomes are separate.
  cats=[c for c in Cat.all_cats.values() if _training_member(c)]
  random.shuffle(cats)
  count=0
  congenital=clangensim_data.setdefault("medical_birth_checks",[])
  checked=set(congenital)
  congenital_options=[("asthma",.003),("weakened immune system",.003),("balance disorder",.002),("heart disease",.001),("chronic digestive problems",.002),("partial hearing loss",.002),("low vision",.002),("limb difference",.001),("joint instability",.001),("seizure disorder",.001),("persistent tremor",.001)]
  for cat in cats:
    _medical_normalize(cat)
    if cat.moons<=1 and cat.ID not in checked and game.clan.game_mode!="classic":
      checked.add(cat.ID)
      roll=random.random()
      genome=_genome(cat)
      for name,chance in congenital_options:
        chance*=1+genome["health"].get(_MEDICAL_ALIASES.get(name,name),0)*.5+genome["inbreeding"]*2
        if roll<chance:
          _medical_add(cat,name,"is born with a chronic condition",born=True)
          break
        roll-=chance
    if game.clan.game_mode!="classic" and cat.moons>=15 and _survival_fertility_index(cat)==len(_SURVIVAL_FERTILITY)-1:
      # Existing infertile fertility tier is a diagnosis, not a second 1% roll.
      _medical_add(cat,"infertility","is found to be unable to have biological kits")
    if count>=2 or cat.moons<6 or game.clan.game_mode=="classic":
      continue
    # Per-cat monthly base incidence; only one result per cat.
    options=[]
    if not cat.not_working() and cat.status in ("warrior","deputy","leader","apprentice","medicine cat","medicine cat apprentice"):
      options.extend([("torn claw",.0025),("muscle tear",.0018),("concussion",.0008),("broken ribs",.0005),("broken pelvis",.0002)])
    if cat.moons>=14:
      options.extend([("chronic anxiety",.0007),("chronic fatigue",.0005),("chronic digestive problems",.0005),("asthma",.0003),("weakened immune system",.0003)])
    if cat.moons>=6:
      options.extend([("chronic migraine",.0004),("seizure disorder",.0002),("joint instability",.0003),("persistent tremor",.0002),("compulsive behaviors",.0003)])
    if cat.moons>=14:
      options.extend([("persistent depressive symptoms",.0006),("panic disorder",.0004)])
    if cat.moons>=60:
      options.extend([("partial hearing loss",.001),("low vision",.001)])
      options.extend([("arthritis",.0015),("dental disease",.0014),("chronic back pain",.0010),("heart disease",.0005),("kidney disease",.0005)])
    if cat.moons>=100:
      options.extend([("arthritis",.002),("dental disease",.001),("heart disease",.001),("kidney disease",.001)])
    if "head damage" in cat.injuries:
      options.extend([("concussion",.06),("balance disorder",.015),("persistent tremor",.003),("seizure disorder",.002)])
    if "damaged eyes" in cat.injuries:
      options.append(("missing eye",.008))
    if "broken back" in cat.injuries:
      options.extend([("chronic back pain",.025),("chronic nerve pain",.015)])
    if "lingering shock" in cat.injuries or "lasting grief" in cat.permanent_condition:
      options.extend([("trauma-related nightmares",.025),("chronic anxiety",.015),("post-traumatic stress",.008)])
    if "recovering from birth" in cat.injuries and "blood loss" in cat.injuries:
      options.append(("infertility",.003))
    roll=random.random()
    for name,chance in options:
      if _MEDICAL_ALIASES.get(name,name) in cat.permanent_condition or name in cat.injuries:continue
      chance*=_difficulty_factor()
      if roll<chance:
        if _medical_add(cat,name,_medical_reason(cat,name)):
          count+=1
        break
      roll-=chance
  clangensim_data["medical_birth_checks"]=sorted(checked)

_original_medical_birth=Pregnancy_Events.handle_two_moon_pregnant
_original_medical_midpregnancy=Pregnancy_Events.handle_one_moon_pregnant
def _medical_midpregnancy(cat,clan):
  if clan.game_mode!="classic" and cat.ID in clan.pregnancy_data and not cat.dead and not cat.outside:
    risk=.025 + (.025 if cat.moons>=85 else 0) + (.02 if "heart disease" in cat.permanent_condition or "kidney disease" in cat.permanent_condition else 0)
    if random.random()<risk:
      clan.pregnancy_data.pop(cat.ID,None)
      cat.injuries.pop("pregnant",None)
      cat.birth_cooldown=game.config["pregnancy"]["birth_cooldown"]
      _medical_add(cat,"miscarriage","loses the expected litter and needs time to recover")
      return
  result=_original_medical_midpregnancy(cat,clan)
  if cat.status=="medicine cat" and cat.ID in clan.pregnancy_data and not cat.dead and not cat.outside:
    _medicine_pregnancy_case(cat)
  return result
# Litter size is independent of conception probability.
_LITTER_WEIGHTS=(10,18,23,22,13,7,3,2,1,.6,.3,.1)
_GENERATION_LITTER_WEIGHTS=(5,10,15,20,19,13,8,5,2.5,1.5,.7,.3)
def _litter_gene(cat,visiting=None):
  import hashlib
  genes=clangensim_data.setdefault("litter_genetics_v1",{})
  if cat.ID in genes:return genes[cat.ID]
  visiting=set() if visiting is None else visiting
  rng=random.Random(int(hashlib.sha256((game.clan.name+":"+cat.ID+":litter-v1").encode()).hexdigest()[:16],16))
  value=rng.choices(range(-2,3),weights=(5,15,60,15,5))[0]
  if cat.ID in visiting:return value
  visiting.add(cat.ID)
  parents=[Cat.all_cats[p] for p in (cat.parent1,cat.parent2) if p in Cat.all_cats and p not in visiting]
  if parents and rng.random()<.65:value=_litter_gene(rng.choice(parents),visiting)
  visiting.discard(cat.ID)
  genes[cat.ID]=value
  return value

def _litter_history(cat):
  return clangensim_data.setdefault("litter_records_v1",{}).get(cat.ID,{})

def _litter_amount(cat):
  weights=_GENERATION_LITTER_WEIGHTS if clangensim_data.get("generations") else _LITTER_WEIGHTS
  age=cat.moons
  shift=_litter_gene(cat)*.22
  shift+=-.35 if age<18 else -.15 if age<24 else 0 if age<=60 else -.20 if age<85 else -.40
  if not cat.get_children():shift-=.15
  if cat.not_working() and any(k!="pregnant" for k in cat.injuries):shift-=.15
  if cat.illnesses:shift-=.20
  pile=getattr(game.clan,"freshkill_pile",None)
  nutrition=pile.nutrition_info.get(cat.ID) if pile else None
  if nutrition and nutrition.percentage<75:shift-=.30
  return random.choices(range(1,13),weights=[w*math.exp(shift*(n-4)) for n,w in enumerate(weights,1)])[0]

import math
Pregnancy_Events.get_amount_of_kits=staticmethod(_litter_amount)

def _medical_birth(cat,clan):
  pregnant=cat.ID in clan.pregnancy_data and not cat.dead
  amount=max(1,clan.pregnancy_data.get(cat.ID,{}).get("amount",0))
  result=_original_medical_birth(cat,clan)
  if pregnant and cat.ID not in clan.pregnancy_data and not cat.outside:
    records=clangensim_data.setdefault("litter_records_v1",{})
    rec=records.setdefault(cat.ID,{"largest":0,"litters":0})
    rec["largest"]=max(rec["largest"],amount)
    rec["litters"]+=1
    record=clangensim_data.setdefault("largest_litter_v1",{"amount":0})
    if amount>record["amount"]:
      record.update(amount=amount,parentID=cat.ID,moon=clan.age)
      if amount>=8:game.cur_events_list.append(Single_Event(f"{cat.name} sets a new Clan record with {amount} kits in one litter!", "birth_death",[cat.ID]))
    if amount>=8:
      game.cur_events_list.append(Single_Event(f"{cat.name} welcomes an extraordinary litter of {amount} kits!", "birth_death",[cat.ID]))
    if clan.game_mode!="classic" and not cat.dead:
      support=sum(c.ID!=cat.ID and _training_member(c) and not c.not_working() and _parenthood_record(c)["career"] in ("permanent queen","nursery caretaker") for c in Cat.all_cats.values())
      gen=bool(clangensim_data.get("generations"))
      risk=.06+(.04 if amount>=5 else 0)+(.04 if cat.moons>=85 else 0)
      if not gen:risk+=.08 if amount>=11 else .04 if amount>=9 else 0
      else:risk*=.5
      risk*=max(.5,1-.15*support)
      if "blood loss" in cat.injuries or random.random()<risk:
        _medical_add(cat,"difficult birth","needs extended care after a difficult kitting")
      if amount>=(9 if gen else 6):
        _dev_emotion(_development_record(cat),stress=max(2,(amount-4)*2-support*3))
        game.cur_events_list.append(Single_Event(f"{cat.name} is exhausted after caring for {amount} newborns."+(" Nursery caretakers help with the litter." if support else ""), "health",[cat.ID]))
  return result
Pregnancy_Events.handle_one_moon_pregnant=staticmethod(_medical_midpregnancy)
Pregnancy_Events.handle_two_moon_pregnant=staticmethod(_medical_birth)

# Meaningful kit prefixes are chosen only at birth/adoption, never retroactively.
# Keep the original naming system for most kits and preserve each origin in saves.
_original_named_kits=Pregnancy_Events.get_kits
_NAME_HOPES=(
  ("Oak","grow strong and steady"),("Dawn","bring hope and new beginnings"),
  ("Willow","remain gentle and resilient"),("Storm","face hardship with courage"),
  ("Flame","carry a brave and determined spirit"),("River","adapt to whatever life brings"),
  ("Sage","grow wise and thoughtful"),("Finch","find joy and freedom"),
  ("Holly","stand firm in difficult times"),("Lark","live a joyful life"),
  ("Snow","find peace and clarity"),("Briar","learn to protect those they love"),
  ("Fern","flourish even in difficult surroundings"),("Sun","bring warmth to others"),
  ("Cloud","live freely and peacefully"),("Rose","grow kind without losing their strength"),
  ("Stone","be dependable in times of trouble"),("Hope","find a brighter future"))
_NAME_TRAITS={
  "protective":("Oak","Briar","Stone"),"bold":("Storm","Flame"),"loyal":("Oak","Stone","Holly"),
  "loving":("Rose","Sun","Willow"),"gentle":("Willow","Fern","Rose"),
  "compassionate":("Sun","Willow","Rose"),"calm":("River","Snow","Cloud"),
  "patient":("Sage","River","Oak"),"ambitious":("Flame","Dawn","Storm"),
  "playful":("Finch","Lark","Sun"),"responsible":("Stone","Sage","Oak")
}
# Simplified Mendelian coat loci, with persistent founder carrier inference.
def _gene_parents(cat):
  return [Cat.all_cats[p] for p in (cat.parent1,cat.parent2) if p in Cat.all_cats and p!=cat.ID]

def _gene_ancestors(cat,depth=4):
  result={}
  def walk(c,d,path):
    if d>depth or c.ID in path:return
    result[c.ID]=min(d,result.get(c.ID,d))
    for p in _gene_parents(c):walk(p,d+1,path|{c.ID})
  walk(cat,0,set())
  return result

def _gene_relatedness(a,b):
  x,y=_gene_ancestors(a),_gene_ancestors(b)
  return min(.5,sum(.5**(x[k]+y[k]+1) for k in x.keys()&y.keys()))

def _genome(cat,newborn=False):
  import hashlib
  store=clangensim_data.setdefault("genomes_v1",{})
  if cat.ID in store:return store[cat.ID]
  rng=random.Random(int(hashlib.sha256(f"{game.clan.name}:{cat.ID}:genome".encode()).hexdigest()[:16],16))
  p=cat.pelt
  def pair(recessive,frequency=.25):
    return [0,0] if recessive else [1,0 if rng.random()<frequency else 1]
  orange=p.colour in Pelt.ginger_colours
  tortie=p.name in Pelt.torties
  g={"length":pair(p.length=="long"),"dilution":pair(p.colour in ("GREY","PALEGREY","CREAM","LILAC")),
     "agouti":pair(p.name in Pelt.plain),"white":pair(not p.white),"orange":[1,0] if tortie else [int(orange)]*(2 if cat.gender=="female" else 1),
     "eye":[p.eye_colour,rng.choice(Pelt.eye_colours)],"shade":[p.colour,p.colour],
     "pattern":[p.name if not tortie else "Tabby",p.name if not tortie else "Tabby"],
     "health":{k:rng.randint(0,2) for k in ("asthma","joint instability","chronic anxiety","seizure prone")},
     "temperament":{k:rng.randint(25,75) for k in ("ambition","empathy","loyalty","courage","patience","sociability","impulsiveness")},"inbreeding":0}
  parents=_gene_parents(cat)
  if newborn and len(parents)==2:
    a,b=parents;ga,gb=_genome(a),_genome(b)
    for k in ("length","dilution","agouti","white","eye","shade","pattern"):
      g[k]=[rng.choice(ga[k]),rng.choice(gb[k])]
    mother=next((q for q in parents if q.gender=="female"),a)
    father=b if mother==a else a
    g["orange"]=[rng.choice(_genome(mother)["orange"])]
    if cat.gender=="female":g["orange"].append(rng.choice(_genome(father)["orange"]))
    for k in g["health"]:g["health"][k]=int(rng.random()<ga["health"][k]/2)+int(rng.random()<gb["health"][k]/2)
    for k in g["temperament"]:g["temperament"][k]=max(0,min(100,round((ga["temperament"][k]+gb["temperament"][k])/2+rng.randint(-18,18))))
    g["inbreeding"]=_gene_relatedness(a,b)
    p.length="long" if not any(g["length"]) else "medium" if sum(g["length"])==1 and rng.random()<.35 else "short"
    red=all(g["orange"]);mixed=len(set(g["orange"]))>1
    shades=Pelt.ginger_colours if red else Pelt.black_colours+Pelt.brown_colours
    dilute=not any(g["dilution"])
    palette=("CREAM","PALEGINGER") if red and dilute else ("GREY","PALEGREY","LILAC") if dilute else tuple(x for x in shades if x not in ("CREAM","PALEGINGER","GREY","PALEGREY","LILAC"))
    inherited=[x for x in g["shade"] if x in palette]
    p.colour=rng.choice(inherited or palette)
    white=any(g["white"])
    p.name=("Calico" if white else "Tortie") if mixed else ("TwoColour" if white else "SingleColour") if not any(g["agouti"]) else rng.choice([x for x in g["pattern"] if x in Pelt.tabbies+Pelt.spotted+Pelt.exotic] or Pelt.tabbies)
    p.tortiebase=None;p.pattern=None;p.white_patches=None;p.points=None
    p.init_white_patches(white,tuple(parents))
    p.init_sprite();p.init_pattern()
    if mixed:p.tortiecolour="CREAM" if dilute else "GINGER"
    p.eye_colour=rng.choice(g["eye"]);p.eye_colour2=None
    # Retain native heterochromia odds, without replacing the inherited primary eye.
    eye=p.eye_colour;p.init_eyes(tuple(parents));p.eye_colour=eye
    if p.eye_colour2==eye:p.eye_colour2=None
    p.init_tint()
  store[cat.ID]=g
  return g

def _outside_biological_parent(cat,clan):
  records=clangensim_data.setdefault("outside_parents_v1",{})
  admitted=set(clangensim_data.get("recruitment_members",[]))
  excluded=set(clangensim_data.get("declined_recruits",[]))|set(clangensim_data.get("pending_recruits",{}))|set(clangensim_data.get("war_prisoners",{}))
  candidates=[c for c in Cat.all_cats.values() if c.ID not in admitted and c.ID not in excluded and c.outside and not c.dead and not c.exiled and c.moons>=12 and c.gender!=cat.gender and not c.no_kits and (c.ID in records or c.birth_cooldown<=0) and clan.age-records.get(c.ID,{}).get("lastLitter",-100)>=6 and not cat.is_related(c,clan.clan_settings["first cousin mates"]) and _survival_fertility(c)[1]>0 and _parenthood_intent(c) and (c.ID in records or c.status in ("loner","rogue","kittypet"))]
  if candidates:
    parent=random.choice(candidates)
    records.setdefault(parent.ID,{"origin":parent.status,"clan":None})
    return parent
  origins=["loner","rogue","kittypet"]+(["other Clan"] if clan.all_clans else [])
  origin=random.choice(origins)
  parent=Cat(status="warrior" if origin=="other Clan" else origin,gender="male" if cat.gender=="female" else "female",moons=random.randint(18,72),backstory="clanborn")
  clan.add_cat(parent)
  parent.gone()
  parent.create_inheritance_new_cat()
  records[parent.ID]={"origin":origin,"clan":random.choice(clan.all_clans).name if origin=="other Clan" else None}
  _genome(parent)
  # A newly generated biological parent must be consistent with a successful conception.
  if _survival_fertility(parent)[1]<=0:
    clangensim_data.setdefault("survival_fertility",{})[str(parent.ID)]=2
  if not _parenthood_intent(parent):
    rec=_parenthood_record(parent)
    rec.update(desire=47,preference="modest")
  return parent

def _named_kits(kits_amount,cat=None,other_cat=None,clan=None,adoptive_parents=None):
  clan=clan or game.clan
  outside_parent=None
  if clan is not None and cat is not None and other_cat is None and not adoptive_parents and cat.ID in clangensim_data.get("recruitment_members",[]) and not cat.outside:
    outside_parent=_outside_biological_parent(cat,clan)
  kits=_original_named_kits(kits_amount,cat,outside_parent or other_cat,clan,adoptive_parents=adoptive_parents)
  if kits:
    for parent in (cat,other_cat,outside_parent):
      if parent:clangensim_data.setdefault("generations_last_litter_v1",{})[parent.ID]=clan.age
  if outside_parent and kits:
    for kit in kits:
      kit.backstory=("halfclan1" if "pregnant" in cat.injuries else "halfclan2") if clangensim_data["outside_parents_v1"][outside_parent.ID]["origin"]=="other Clan" else ("outsider_roots1" if "pregnant" in cat.injuries else "outsider_roots2")
    clangensim_data["outside_parents_v1"][outside_parent.ID]["lastLitter"]=clan.age
    outside_parent.birth_cooldown=max(outside_parent.birth_cooldown,6)
    game.cur_events_list.append(Single_Event(f"{cat.name}'s litter has an outside biological parent: {outside_parent.name}.","birth_death",[cat.ID,outside_parent.ID]))
  if clan is None:return kits
  admitted_ids=set(clangensim_data.get("recruitment_members",[]))
  kit_ids={k.ID for k in kits}
  existing=[c for c in Cat.all_cats.values() if not c.dead and c.ID not in kit_ids and (c.ID in admitted_ids or (c.ID in clan.clan_cats and not c.outside))]
  _unique_clan_names(existing+list(kits))
  for parent in (cat,other_cat):
    if parent and parent.status=="medicine cat" and any(parent.ID in (k.parent1,k.parent2) for k in kits):
      _forbidden_birth(parent,kits)
  admitted=set(clangensim_data.get("recruitment_members",[]))
  records=clangensim_data.setdefault("name_origins_v1",{})
  valid=set(Name.names_dict["normal_prefixes"])
  for kit in kits:
    _genome(kit,newborn=True)
    if random.random()>=.35:continue
    parents=[Cat.all_cats.get(cid) for cid in set(p for p in (kit.parent1,kit.parent2,*kit.adoptive_parents) if p)]
    parents=[p for p in parents if _survival_active(p) and p.ID in admitted]
    if not parents:continue
    parent=random.choice(parents)
    # Avoid duplicate names in the litter or shared prefixes with living members.
    used={c.name.prefix.casefold() for c in Cat.all_cats.values() if c.ID!=kit.ID and not c.dead and (c.ID in admitted or c.ID in clan.clan_cats or c in kits)}
    memorial=[]
    for tid,rel in parent.relationships.items():
      target=Cat.all_cats.get(tid)
      if target is None or target.ID not in admitted or not target.dead or target.exiled:continue
      if target.name.prefix.casefold() in used or target.name.prefix not in valid:continue
      if rel.dislike>=40 or max(rel.platonic_like,rel.romantic_love)<65:continue
      memorial.append((target,max(rel.platonic_like,rel.romantic_love)+rel.trust*.4))
    # Direct family, former mentors and close friends may inspire a remembrance name.
    if memorial and random.random()<.60:
      target=random.choices([x[0] for x in memorial],weights=[x[1] for x in memorial])[0]
      prefix=target.name.prefix
      kind="remembrance"
      if target.ID in parent.get_parents():relation="parent"
      elif target.ID in parent.get_children():relation="kit"
      elif target.ID in parent.mate:relation="mate"
      elif target.ID==parent.mentor or parent.ID in target.former_apprentices:relation="mentor"
      elif parent.is_sibling(target):relation="sibling"
      else:relation="dear friend"
      description=f"{parent.name} chose the name {prefix} in memory of {target.name}, their {'late' if target.dead else 'absent'} {relation}."
      source=target.ID
    else:
      hopes=[(p,h) for p,h in _NAME_HOPES if p in valid and p.casefold() not in used]
      if not hopes:continue
      preferred=_NAME_TRAITS.get(_survival_trait_label(parent),())
      prefix,hope=random.choices(hopes,weights=[4 if p in preferred else 1 for p,h in hopes])[0]
      kind="hope"
      description=f"{parent.name} chose the name {prefix}, hoping their kit would {hope}."
      source=None
    kit.name.prefix=prefix
    kit.name.suffix="" if "dawn" in clangensim_data else _natural_suffix(prefix,kit.name.suffix)
    if "dawn" in clangensim_data:kit.name.specsuffix_hidden=not clangensim_data["dawn"].get("youngNamingEstablished",clangensim_data["dawn"].get("starNamingEstablished",False))
    records[kit.ID]={"kind":kind,"prefix":prefix,"text":description,"parentID":parent.ID,"sourceID":source,"moon":clan.age}
    game.cur_events_list.append(Single_Event(f"{kit.name}: {description}","misc",[kit.ID,parent.ID]))
  return kits
Pregnancy_Events.get_kits=staticmethod(_named_kits)




# Independent learned skills and stable, partly inherited aptitudes.
_SKILL_NAMES=("hunting","combat","herbs","healing","tracking","stealth","agility","endurance","teaching","leadership","diplomacy","kit care")
_NEW_SKILLS=("fishing","defense","ambush","evasion","climbing","swimming","diagnosis","emergency care","midwifery","organization","strategy","persuasion","emotional support","patience","navigation","foraging","shelter building","kit protection","active listening","empathy","trauma support","grief counseling","emotional regulation","family counseling","confidentiality")
_SKILL_NAMES+=_NEW_SKILLS
_SKILL_APTITUDES=(("struggles",.55),("slow learner",.8),("average",1.0),("gifted",1.4),("prodigy",1.8))
_SKILL_ROLE={
  "warrior":("hunting","combat","tracking","stealth","agility","endurance"),
  "apprentice":("hunting","combat","tracking","stealth","agility","endurance"),
  "medicine cat":("herbs","healing","tracking","teaching"),
  "medicine cat apprentice":("herbs","healing","tracking"),
  "mediator":("diplomacy","teaching","leadership"),
  "mediator apprentice":("diplomacy","teaching"),
  "leader":("leadership","diplomacy","combat","hunting"),
  "deputy":("leadership","teaching","combat","hunting"),
  "elder":("teaching","kit care"),
}
def _special_skill_record(cat, visiting=None):
  import hashlib
  records=clangensim_data.setdefault("specialized_skills_v1",{})
  cid=str(cat.ID)
  if cid in records:
    rec=records[cid]
    for skill in _NEW_SKILLS:
      rec["aptitude"].setdefault(skill, int(hashlib.sha256((cid+skill).encode()).hexdigest()[:8],16)%5)
      rec["points"].setdefault(skill,0)
    return rec
  visiting=set() if visiting is None else set(visiting)
  visiting.add(cid)
  rng=random.Random(int(hashlib.sha256((game.clan.name+":"+cid+":specialized-v1").encode()).hexdigest()[:16],16))
  parents=[Cat.all_cats.get(p) for p in (cat.parent1,cat.parent2) if p and p not in visiting]
  parents=[p for p in parents if p and p.ID!=cat.ID]
  aptitude={}
  for skill in _SKILL_NAMES:
    tier=rng.choices(range(5),weights=(5,20,50,20,5))[0]
    if parents and rng.random()<.30:
      tier=_special_skill_record(rng.choice(parents),visiting)["aptitude"][skill]
    aptitude[skill]=tier
  # Initial levels represent approximate prior training, not inherited skill.
  # Only the initial snapshot is age-derived; all later progress is earned.
  roles=_SKILL_ROLE.get(cat.status,())
  points={}
  for skill in _SKILL_NAMES:
    if cat.moons<6 or cat.status in ("newborn","kitten"): value=0
    elif skill in roles:
      value=min(65,max(0,(cat.moons-6)*.65)*_SKILL_APTITUDES[aptitude[skill]][1]+rng.randint(0,3))
    else:
      value=min(20,max(0,(cat.moons-6)*.12)+rng.randint(0,2))
    points[skill]=round(value,2)
  # Choose a role-relevant specialization, weighted by aptitude.
  focus=rng.choices(roles,weights=[_SKILL_APTITUDES[aptitude[s]][1]**3 for s in roles])[0] if roles else None
  rec={"aptitude":aptitude,"points":points,"focus":focus,"lastRole":cat.status}
  records[cid]=rec
  return rec

_THERAPY_SPECIALTIES=("general mediator","matchmaker","conflict mediator","therapist","family therapist","diplomat")
_THERAPY_FOCUS={"Grief counseling":"grief counseling","Trauma support":"trauma support","Emotional regulation":"emotional regulation","Confidence building":"empathy","Supportive listening":"active listening"}
def _therapy_state():
  return clangensim_data.setdefault("emotional_care_v1",{})

def _therapy_cases(c):
  return _therapy_state().get(c.ID,[])

def _therapy_open(c,kind,cause):
  rows=_therapy_state().setdefault(c.ID,[])
  if any(x["kind"]==kind and x["recovery"]<100 for x in rows):return
  rows.append({"kind":kind,"cause":cause,"moon":game.clan.age,"recovery":0,"sessions":0,"requested":False,"lastSession":-1})
  game.cur_events_list.append(Single_Event(f"{c.name} is struggling with {kind.lower()}.",["misc"],[c.ID]))

def _therapy_tick():
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    rec=_development_record(c)
    e=rec["emotions"]
    severe=c.illnesses.get("grief stricken",{}).get("severity")=="severe"
    if severe and not any(x["kind"]=="Severe grief" and (x["recovery"]<100 or x["moon"]>=game.clan.age-1) for x in _therapy_cases(c)):
      _therapy_open(c,"Severe grief","Recorded severe grief illness")
    recent=[m for m in rec["memories"] if m["moon"]==game.clan.age and m["kind"]=="negative"]
    for m in recent:
      t=m["text"].lower()
      if e["fear"]>=35 and ("developed " in t or "lost " in t) and random.random()<.35:
        _therapy_open(c,"Traumatic stress",m["text"])
      elif e["grief"]>=65 and t.startswith("lost "):
        _therapy_open(c,"Severe grief",m["text"])
      elif e["confidence"]<=25 and e["stress"]>=55:
        _therapy_open(c,"Low self-esteem",m["text"])
    for row in _therapy_cases(c):
      if row["recovery"]>=100:continue
      delta=random.randint(2,7) if e["stress"]<65 else random.randint(-3,3)
      row["recovery"]=max(0,min(100,row["recovery"]+delta))
      if row["recovery"]>=100:
        game.cur_events_list.append(Single_Event(f"{c.name} feels they have made meaningful progress recovering from {row['kind'].lower()}.",["misc"],[c.ID]))
      elif not row["requested"] and random.random()<.18:
        row["requested"]=True
        game.cur_events_list.append(Single_Event(f"{c.name} asks for emotional support from a mediator.",["misc"],[c.ID]))

def therapy_session(mid,cid,index,focus):
  m,c=Cat.all_cats.get(mid),Cat.all_cats.get(cid)
  if m is None or c is None or m==c or not _training_member(c) or not _can_mediate(m):raise ValueError("Choose an available mediator and a living patient.")
  if m.status!="mediator":raise ValueError("Individual therapy requires a graduated mediator.")
  rows=_therapy_cases(c)
  if not isinstance(index,int) or index<0 or index>=len(rows) or focus not in _THERAPY_FOCUS:raise ValueError("Invalid therapy session.")
  row=rows[index]
  if row["recovery"]>=100 or row["lastSession"]==game.clan.age:raise ValueError("Case recovered or already seen this moon.")
  rel=c.relationships.get(m.ID)
  trust=rel.trust if rel else 0
  skill=_THERAPY_FOCUS[focus]
  points=_special_skill_record(m)["points"]
  specialty=_career_specialty(m)
  willingness=min(.95,.35+trust/200+(.15 if row["requested"] else 0)+(.10 if specialty=="therapist" else 0))
  _mediator_spend(m,1,focus)
  row["lastSession"]=game.clan.age
  row["sessions"]+=1
  if random.random()>willingness:
    message=f"{c.name} is not ready to open up to {m.name}."
  else:
    matching=(row["kind"]=="Severe grief" and focus=="Grief counseling") or (row["kind"]=="Traumatic stress" and focus=="Trauma support") or (row["kind"]=="Low self-esteem" and focus=="Confidence building")
    gain=round(3+points[skill]/12+points["active listening"]/20+(5 if specialty=="therapist" else 0)+(4 if matching else 0))
    gain=max(1,round(gain*(1-_mediator_work(m)["burnout"]/200)))
    row["recovery"]=min(100,row["recovery"]+gain)
    row["requested"]=False
    _dev_emotion(_development_record(c),stress=-min(8,gain),fear=-min(5,gain),grief=-min(5,gain),confidence=3)
    _survival_change_relation(c,m,{"trust":3})
    _special_skill_gain(m,skill,2.5)
    _special_skill_gain(m,"active listening",1.5)
    message=f"{c.name} makes progress during {focus.lower()} with {m.name}. Recovery: {row['recovery']}%."
  _dev_memory(c,message,"neutral")
  game.cur_events_list.append(Single_Event(message,["misc"],[c.ID,m.ID]))
  return message

def _family_related(a,b):
  rel=a.relationships.get(b.ID)
  rev=b.relationships.get(a.ID)
  return bool((rel and (rel.family or rel.mates)) or (rev and (rev.family or rev.mates)) or b.ID in a.mate or b.ID in a.get_parents() or a.ID in b.get_parents() or b.ID in a.adoptive_parents or a.ID in b.adoptive_parents or a.is_sibling(b))

def _family_cases():
  return clangensim_data.setdefault("family_care_v1",{})

def _family_tick():
  for row in _family_cases().values():
    if row["status"]!="ongoing":continue
    cats=[Cat.all_cats.get(cid) for cid in row["members"]]
    if any(c is None or not _training_member(c) for c in cats):
      row["status"]="closed";continue
    if row["lastSession"]<game.clan.age-1:
      row["requested"]=True

def get_family_cases():
  return to_js(list(_family_cases().values()),dict_converter=js.Object.fromEntries)

def family_session(mid,members,focus):
  ids=sorted(set(str(x) for x in (members.to_py() if hasattr(members,"to_py") else members)))
  m=Cat.all_cats.get(mid)
  cats=[Cat.all_cats.get(cid) for cid in ids]
  if len(ids)<2 or len(ids)>5 or mid in ids or m is None or m.status!="mediator" or not _can_mediate(m) or any(c is None or not _training_member(c) for c in cats):raise ValueError("Choose an available mediator and two to five living family members.")
  if focus not in ("Family conflict","Parenting support","Shared grief","Adoption support"):raise ValueError("Invalid focus.")
  connected={ids[0]}
  for _ in ids:
    for a in cats:
      if a.ID in connected:
        connected.update(b.ID for b in cats if b.ID!=a.ID and _family_related(a,b))
  if len(connected)!=len(ids):raise ValueError("All participants must belong to the connected family.")
  if _mediator_work(m)["used"]+2>_mediator_capacity(m):raise ValueError("Family counseling needs two available slots.")
  base="|".join(ids)+":"+focus
  rows=_family_cases()
  matching=[x for x in rows.values() if x["members"]==ids and x["focus"]==focus]
  if any(x["lastSession"]==game.clan.age for x in matching):raise ValueError("Already seen this moon.")
  ongoing=next((x for x in matching if x["status"]=="ongoing"),None)
  key=ongoing["id"] if ongoing else base+":"+str(game.clan.age)
  if key not in rows:
    rows[key]={"id":key,"members":ids,"focus":focus,"moon":game.clan.age,"lastSession":-1,"sessions":0,"progress":0,"status":"ongoing","requested":False,"history":[]}
  row=rows[key]
  before=_bond_snapshot()
  _mediator_spend(m,2,focus)
  skill=_special_skill_record(m)["points"]["family counseling"]
  willing=[]
  for c in cats:
    rel=c.relationships.get(mid)
    trust=rel.trust if rel else 0
    if random.random()<min(.95,.45+trust/200+skill/400):willing.append(c)
  gain=0
  if len(willing)>=2:
    gain=max(1,round((4+skill/10+(5 if _career_specialty(m)=="family therapist" else 0))*(1-_mediator_work(m)["burnout"]/200)))
    for c in willing:
      _dev_emotion(_development_record(c),stress=-4,grief=-2 if focus=="Shared grief" else 0)
      for b in willing:
        if c!=b and _family_related(c,b) and b.ID in c.relationships:
          _survival_change_relation(c,b,{"dislike":-3,"trust":2})
          c.relationships[b.ID].log.append(f"{c.name} participates in family counseling with {b.name}.")
    _special_skill_gain(m,"family counseling",3)
  row["progress"]=min(100,row["progress"]+gain)
  row["lastSession"]=game.clan.age;row["sessions"]+=1;row["requested"]=False
  if row["progress"]>=100:row["status"]="completed"
  message=f"{m.name} holds a family counseling session. {len(willing)} of {len(cats)} participants engage; progress {row['progress']}%."
  row["history"].append({"moon":game.clan.age,"text":message,"participants":[{"id":c.ID,"engaged":c in willing} for c in cats]})
  row["history"]=row["history"][-60:]
  _bond_capture(before)
  game.cur_events_list.append(Single_Event(message,["misc"],[mid]+ids))
  return message

def set_mediator_specialty(cid,specialty):
  c=Cat.all_cats.get(cid)
  if c is None or not _training_member(c) or c.status not in ("mediator","mediator apprentice") or specialty not in _THERAPY_SPECIALTIES:raise ValueError("Invalid mediator specialty.")
  clangensim_data.setdefault("career_specialties_v1",{})[cid]={"role":c.status,"specialty":specialty}
  return f"{c.name} begins focusing on {specialty} training."

def _career_specialty(cat):
  if cat.status not in ("warrior","mediator","mediator apprentice") or _queen_duty(cat):return None
  old=clangensim_data.get("career_specialties_v1",{}).get(cat.ID)
  return old["specialty"] if old and old["role"]==cat.status else None

def _career_specialty_tick():
  records=clangensim_data.setdefault("career_specialties_v1",{})
  for c in Cat.all_cats.values():
    if not _training_member(c) or c.status not in ("warrior","mediator","mediator apprentice") or _queen_duty(c) or _recovery_blocks_learning(c):continue
    if c.ID in records and records[c.ID]["role"]==c.status:continue
    if c.status=="mediator" and records.get(c.ID,{}).get("role")=="mediator apprentice":
      records[c.ID]["role"]="mediator";continue
    interest=_development_record(c)["enjoys"]
    options={"hunting":"hunter","tracking":"hunter","combat":"fighter","defense":"fighter"} if c.status=="warrior" else {"emotional support":"therapist","persuasion":"matchmaker","diplomacy":"diplomat","patience":"family therapist","empathy":"therapist","active listening":"therapist"}
    specialty=options.get(interest)
    if not specialty and random.random()<.12:specialty=random.choice(_THERAPY_SPECIALTIES if c.status!="warrior" else sorted(set(options.values())))
    if not specialty:continue
    records[c.ID]={"role":c.status,"specialty":specialty}
    game.cur_events_list.append(Single_Event(f"{c.name} chooses to specialize as a {specialty}.",["ceremony"],[c.ID]))

def _special_skill_focus(cat,rec):
  roles=_SKILL_ROLE.get(cat.status,())
  preferred={"hunter":"hunting","fighter":"combat","romance specialist":"emotional support","conflict specialist":"diplomacy"}.get(_career_specialty(cat))
  if preferred:
    rec["focus"]=preferred
    rec["lastRole"]=cat.status
    return preferred
  if rec["focus"] not in roles:
    rec["focus"]=max(roles,key=lambda s:(rec["aptitude"][s],rec["points"][s])) if roles else None
  rec["lastRole"]=cat.status
  return rec["focus"]

def _recovery_blocks_learning(cat):
  return bool(cat.injuries or cat.illnesses or cat.not_working() or clangensim_data.get("cat_development_v1",{}).get(cat.ID,{}).get("restUntil",-1)>_autonomy_clock() or cat.ID in _learning_recovery_snapshot)

_learning_recovery_snapshot=set()

def _special_skill_gain(cat,skill,base,mentor=None):
  if not _survival_active(cat) or cat.moons<6 or _recovery_blocks_learning(cat): return 0
  rec=_special_skill_record(cat)
  focus=_special_skill_focus(cat,rec)
  before=rec["points"][skill]
  gain=base*_SKILL_APTITUDES[rec["aptitude"][skill]][1]
  gain*=1.25 if focus==skill else 1
  gain*=max(.25,1-before/120)
  gain*=_survival_trait_factor(cat,"practice")
  gain*=_development_skill_factor(cat,skill)
  gain*=.85+.003*_individuality(cat)["axes"]["discipline"]
  if cat.status in _SURVIVAL_APPRENTICES:
    gain*=_survival_learning(cat)[1]
    if _survival_active(mentor) and not mentor.not_working():
      mr=_special_skill_record(mentor)
      gain*=1+min(.30,mr["points"][skill]/250)
      gain*=.85+mr["points"]["teaching"]/200
      gain*=_survival_trait_factor(mentor,"teaching")
      ma=_individuality(mentor)["axes"]
      gain*=.85+.0015*(ma["patience"]+ma["empathy"])
  rec["points"][skill]=round(min(100,before+gain),2)
  return round(rec["points"][skill]-before,2)

def _special_skill_tick():
  for cat in list(Cat.all_cats.values()):
    if not _survival_active(cat) or cat.ID not in game.clan.clan_cats: continue
    rec=_special_skill_record(cat)
    if cat.moons<6:
      _kit_play_skill(cat,rec)
      continue
    if cat.not_working(): continue
    if _warrior_disqualified(cat) and cat.status=="warrior" and not _queen_duty(cat):continue
    focus=_special_skill_focus(cat,rec)
    roles=("kit care",) if _queen_duty(cat) else _SKILL_ROLE.get(cat.status,())
    mentor=Cat.fetch_cat(cat.mentor) if cat.mentor else None
    for skill in roles:
      if cat.status in _DEV_ASSESSMENTS and skill in _DEV_ASSESSMENTS[cat.status]:
        # Regular education develops core skills even without manual patrols.
        base=3.0 if skill==focus else 2.4
      else:
        base=1.8 if skill==focus else .85
      _special_skill_gain(cat,skill,base,mentor)
    practice={"warrior":("defense","ambush","evasion","navigation","foraging","climbing","shelter building"),"apprentice":("defense","evasion","navigation","climbing"),"medicine cat":("diagnosis","emergency care","midwifery","foraging"),"medicine cat apprentice":("diagnosis","foraging"),"leader":("organization","strategy","persuasion"),"deputy":("organization","strategy","navigation"),"mediator":("persuasion","emotional support","patience"),"mediator apprentice":("emotional support","patience"),"elder":("patience","emotional support")}.get(cat.status,())
    if _queen_duty(cat):practice=("kit protection","patience","emotional support")
    if practice:_special_skill_gain(cat,random.choice(practice),1.6,mentor)
    if cat.status=="apprentice" and _parenthood_record(cat)["career"]=="nursery apprentice":
      for skill in ("kit care","kit protection","patience","emotional support","midwifery","teaching"):_special_skill_gain(cat,skill,2.5)
    if _career_specialty(cat)=="romance specialist":_special_skill_gain(cat,"emotional support",2.5)
    if cat.status in ("mediator","mediator apprentice"):
      specialty=_career_specialty(cat)
      skills={"therapist":("active listening","empathy","trauma support","grief counseling","emotional regulation"),"family therapist":("family counseling","empathy","active listening"),"matchmaker":("empathy","persuasion"),"conflict mediator":("emotional regulation","diplomacy"),"diplomat":("diplomacy","persuasion")}.get(specialty,("active listening","confidentiality"))
      for skill in skills:_special_skill_gain(cat,skill,1.4,mentor)
    if cat.apprentice and not _queen_duty(cat):
      _special_skill_gain(cat,"teaching",1.5)
    if any(Cat.all_cats.get(cid) and not Cat.all_cats[cid].dead and not Cat.all_cats[cid].outside and Cat.all_cats[cid].moons<6 for cid in cat.get_children()):
      _special_skill_gain(cat,"kit care",1.5)

def _special_skill_display(cat):
  rec=_special_skill_record(cat)
  _special_skill_focus(cat,rec)
  return [{"name":"parenting" if s=="kit care" else s,"level":round(rec["points"][s],1),"aptitude":_SKILL_APTITUDES[rec["aptitude"][s]][0],"multiplier":_SKILL_APTITUDES[rec["aptitude"][s]][1],"specialty":s==rec["focus"]} for s in _SKILL_NAMES]

_SPECIAL_PATROL_SKILLS={"hunting":("hunting","stealth","tracking","ambush","foraging"),"border":("combat","tracking","endurance","defense","navigation"),"training":("combat","agility","endurance","evasion","climbing"),"med":("herbs","healing","tracking","diagnosis","foraging")}
_original_special_patrol_success=Patrol.calculate_success
def _special_patrol_success(self,success_outcome,fail_outcome):
  skills=_SPECIAL_PATROL_SKILLS.get(getattr(self,"survival_skill_type",""),())
  active=[c for c in self.patrol_cats if _survival_active(c)]
  if not skills or not active:
    return _original_special_patrol_success(self,success_outcome,fail_outcome)
  # Up to +10 on the native 120-point roll; preserve native traits and skills.
  average=sum(sum(_special_skill_record(c)["points"][s] for s in skills)/len(skills) for c in active)/len(active)
  old=self.patrol_event.chance_of_success
  try:
    self.patrol_event.chance_of_success=min(115,old+round(average/5)+round(max(sum(_special_skill_record(c)["points"][s] for s in skills)/len(skills) for c in active)/10))
    outcome,success=_original_special_patrol_success(self,success_outcome,fail_outcome)
    self.survival_skill_success=success
    return outcome,success
  finally:
    self.patrol_event.chance_of_success=old
Patrol.calculate_success=_special_patrol_success


# Persistent life development; memories come from actual state transitions.
_DEV_ASSESSMENTS={
 "apprentice":{"hunting":20,"combat":20,"tracking":15},
 "medicine cat apprentice":{"herbs":20,"healing":20,"tracking":15},
 "mediator apprentice":{"diplomacy":20,"teaching":15},
}
_DEV_PARENT_STYLES=("nurturing","protective","strict","neglectful","permissive","demanding","overprotective","encouraging")
def _development_record(cat):
  import hashlib
  records=clangensim_data.setdefault("cat_development_v1",{})
  if cat.ID in records: return records[cat.ID]
  rng=random.Random(int(hashlib.sha256((game.clan.name+":"+cat.ID+":development-v1").encode()).hexdigest()[:16],16))
  trait=_survival_trait_label(cat)
  weights=[1]*8
  for style in {"loving":("nurturing","protective"),"compassionate":("nurturing","encouraging"),"cruel":("neglectful","demanding"),"strict":("strict","demanding"),"protective":("protective","overprotective"),"playful":("permissive","encouraging"),"responsible":("nurturing","strict")}.get(trait,()):
    weights[_DEV_PARENT_STYLES.index(style)]=5
  skill=_special_skill_record(cat)
  liked=rng.choices(_SKILL_NAMES,weights=[1+skill["aptitude"][s]*.35 for s in _SKILL_NAMES])[0]
  disliked=rng.choice([s for s in _SKILL_NAMES if s!=liked])
  rec={"emotions":{"happiness":rng.randint(45,75),"stress":rng.randint(10,35),"grief":0,"confidence":rng.randint(30,65),"loneliness":rng.randint(10,35),"loyalty":rng.randint(55,85),"fear":0},
    "memories":[],"fears":{},"parenting":rng.choices(_DEV_PARENT_STYLES,weights=weights)[0],
    "enjoys":liked,"dislikes":disliked,"career":None,"careerAchieved":False,"assessment":None,"lastEvolution":game.clan.age,
    "upbringing":{"support":0,"pressure":0,"neglect":0}}
  records[cat.ID]=rec
  return rec

_INDIVIDUAL_AXES=("ambition","empathy","loyalty","courage","patience","sociability","impulsiveness","confidence","independence","curiosity","honesty","aggression","sensitivity","discipline","forgiveness","jealousy","playfulness","adaptability","protectiveness","traditionalism")
_INDIVIDUAL_TRAITS={
 "ambitious":("ambition",1),"compassionate":("empathy",1),"reckless":("impulsiveness",1),"clingy":("sociability",1),"independent":("sociability",-1),"protective":("loyalty",1),"dutiful":("loyalty",1),"patient":("patience",1),"bold":("courage",1),"insecure":("courage",-1),"stubborn":("patience",-1),"reserved":("sociability",-1),"cold":("empathy",-1),"calm":("impulsiveness",-1),"curious":("ambition",1),"gentle":("empathy",1)}
def _individuality(cat):
  import hashlib
  records=clangensim_data.setdefault("individuality_v1",{})
  if cat.ID not in records:
    rng=random.Random(int(hashlib.sha256(f"{game.clan.name}:{cat.ID}:individuality".encode()).hexdigest()[:16],16))
    axes=dict(_genome(cat)["temperament"])
    trait=_survival_trait_label(cat)
    if trait in _INDIVIDUAL_TRAITS:
      k,d=_INDIVIDUAL_TRAITS[trait];axes[k]=max(0,min(100,axes[k]+25*d))
    records[cat.ID]={"axes":axes,"lastMoon":game.clan.age,"beliefs":{k:rng.randint(25,75) for k in ("outsider acceptance","cross-clan mates","medicine cat parenthood","early apprenticeships")}}
  record=records[cat.ID]
  for axis in _INDIVIDUAL_AXES:
    if axis in record["axes"]:continue
    rng=random.Random(int(hashlib.sha256(f"{game.clan.name}:{cat.ID}:{axis}:personality-v2".encode()).hexdigest()[:16],16))
    tier=rng.choices(range(5),weights=(5,20,50,20,5))[0]
    record["axes"][axis]=rng.randint(tier*20,min(100,tier*20+19))
  return record

def _individual_display(cat):
  r=_individuality(cat);axes=r["axes"]
  combinations={
    "clingy":("sociability","-independence"),"reckless":("courage","impulsiveness"),
    "manipulative":("-honesty","ambition","-impulsiveness"),"nurturing":("empathy","patience","protectiveness"),
    "overprotective":("protectiveness","-confidence"),"cruel":("-empathy","aggression"),
    "charismatic":("sociability","confidence"),"perfectionist":("discipline","ambition","sensitivity"),
    "rebellious":("independence","-traditionalism"),"selfless":("empathy","loyalty","-ambition"),
    "vindictive":("-forgiveness","aggression"),"obedient":("discipline","loyalty","traditionalism"),
    "anxious":("-confidence","sensitivity"),"mischievous":("playfulness","curiosity","impulsiveness"),
    "calculating":("discipline","-impulsiveness"),"gentle":("empathy","-aggression")}
  scores={}
  for label,keys in combinations.items():
    values=[100-axes[k[1:]] if k.startswith("-") else axes[k] for k in keys]
    if min(values)>=55:scores[label]=sum(values)/len(values)
  for label,(axis,direction) in _INDIVIDUAL_TRAITS.items():
    scores.setdefault(label,axes[axis] if direction>0 else 100-axes[axis])
  secondary=[k for k in sorted(scores,key=scores.get,reverse=True) if scores[k]>=65 and k!=_survival_trait_label(cat)][:4]
  return {"axes":axes,"secondary":secondary,"beliefs":dict(r["beliefs"],**{"warrior code":_justice_beliefs(cat)["tradition"],"fair punishment":_justice_beliefs(cat)["justice"]})}

def _individual_tick(cat,rec,old,dead_now):
  r=_individuality(cat)
  if r["lastMoon"]==game.clan.age:return
  r["lastMoon"]=game.clan.age
  axes=r["axes"]
  def change(k,v):axes[k]=max(0,min(100,axes[k]+v))
  if cat.moons<6:
    parents=[Cat.all_cats.get(pid) for pid in set(cat.get_parents())|set(cat.adoptive_parents)]
    for parent in parents:
      if not _survival_active(parent):continue
      style=_development_record(parent)["parenting"]
      if style in ("nurturing","encouraging"):change("empathy",1);change("courage",1)
      elif style in ("strict","demanding"):change("patience",1);change("impulsiveness",-1)
      elif style=="neglectful":change("sociability",-1)
      elif style=="overprotective":change("courage",-1)
  elif cat.moons<15:
    mentor=_training_mentor(cat)
    if mentor and not mentor.not_working():
      other=_individuality(mentor)["axes"]
      k=random.choice(_INDIVIDUAL_AXES)
      direction=1 if other[k]>axes[k] else -1 if other[k]<axes[k] else 0
      change(k,direction if random.random()<.8 else -direction)
  elif old:
    if set(old["mates"]) & dead_now:
      _dev_emotion(rec,loneliness=8 if axes["sociability"]>=70 else 0,stress=4 if axes["impulsiveness"]>=70 else 0)
      change("sociability",-2 if axes["sociability"]<45 else 1)
    if old["rank"]!=cat.status:change("ambition",2)
    if rec["emotions"]["stress"]>=70 and random.random()<.2:change("patience",-1)
    if rec["emotions"]["confidence"]>=80 and random.random()<.2:change("courage",1)

def _dev_emotion(rec,**changes):
  for key,value in changes.items():
    rec["emotions"][key]=max(0,min(100,rec["emotions"][key]+value))

# Routine training belongs in event history and assessment records, not life memories.
# Ordinary mourning does not prevent duties. Only unusually severe grief
# remains a disabling illness; preserve native healing and complication logic.
_original_grief=Cat.grief
_original_grief_get_ill=Cat.get_ill
_grief_context=[]
def _severe_grief_chance(cat,deceased):
  rel=cat.relationships.get(deceased.ID) if deceased else None
  rec=_development_record(cat)
  existing=rec["emotions"]["grief"]
  close=bool(deceased and (deceased.ID in cat.mate or deceased.ID in cat.get_children() or deceased.ID in cat.get_parents() or cat.is_sibling(deceased)))
  bond=max(rel.platonic_like,rel.romantic_love) if rel else 0
  trusted=rel.trust if rel else 0
  # Ordinary positive relationships alone never qualify.
  if not close and not (bond>=85 and trusted>=70) and existing<60:return 0
  chance=.06+(.12 if close else 0)+(.12 if bond>=85 else 0)+(.12 if existing>=60 else 0)
  if cat.personality.stability<5:chance+=.08
  return min(.48,chance)
def _grief_get_ill(self,name,event_triggered=False,lethal=True,severity="default"):
  if name!="grief stricken":
    return _original_grief_get_ill(self,name,event_triggered,lethal,severity)
  prior=self.illnesses.get(name)
  deceased=_grief_context[-1] if _grief_context else None
  severe=severity=="severe" or (prior is not None and prior.get("severity")=="severe")
  if not severe and severity!="minor" and game.clan is not None:
    severe=random.random()<_severe_grief_chance(self,deceased)
  result=_original_grief_get_ill(self,name,event_triggered,lethal,"severe" if severe else "minor")
  condition=self.illnesses.get(name)
  if condition:
    condition["severity"]="severe" if severe else "minor"
  return result
Cat.get_ill=_grief_get_ill

# Respiratory infections start at entry stage except during native progression.
_COUGH_STAGES=("running nose","kittencough","whitecough","greencough","yellowcough","redcough")
_COUGH_NEXT={"running nose":"whitecough","kittencough":"whitecough","whitecough":"greencough","greencough":"yellowcough","yellowcough":"redcough"}
_COUGH_RATE={"running nose":.10,"kittencough":.16,"whitecough":.18,"greencough":.24,"yellowcough":.25,"redcough":.28}
_COUGH_ADVANCE={"running nose":12,"kittencough":10,"whitecough":14,"greencough":20,"yellowcough":25}
_COUGH_PROGRESS=set()
for _name in _COUGH_STAGES:
  for _registry in (_medical_cats.ILLNESSES,_MedicalEvents.ILLNESSES):
    _d=_registry[_name]
    _d["infectiousness"]=round(1/_COUGH_RATE[_name])
    if _name=="yellowcough":_d["severity"]="severe"
    if _name=="redcough":_d["duration"]=5;_d["medicine_duration"]=4
    if _name in _COUGH_NEXT:_d["risks"]=[{"name":_COUGH_NEXT[_name],"chance":_COUGH_ADVANCE[_name]}]
for _season in _MedicalEvents.ILLNESSES_SEASON_LIST.values():
  for _name in ("whitecough","greencough","yellowcough","redcough"):
    if _name in _season:_season["running nose"]=_season.get("running nose",0)+_season.pop(_name)

def _cough_stage(c):
  return next((n for n in reversed(_COUGH_STAGES) if n in c.illnesses),None)
def _cough_entry(c):
  return "kittencough" if c.status=="kitten" else "running nose"
def _cough_state():
  return clangensim_data.setdefault("respiratory_v1",{"isolated":[],"immunity":{},"lastMoon":-1})
def _cough_isolated(c):
  return c.ID in clangensim_data.get("respiratory_v1",{}).get("isolated",[]) and bool(_cough_stage(c))
def _cough_immune(c):
  return clangensim_data.get("respiratory_v1",{}).get("immunity",{}).get(c.ID,-1)>game.clan.age
def _cough_get_ill(c,name,event_triggered=False,lethal=True,severity="default"):
  if name in _COUGH_STAGES and game.clan is not None and game.clan.game_mode!="classic":
    if c.ID not in _COUGH_PROGRESS:
      if _cough_stage(c) or _cough_immune(c):return
      name=_cough_entry(c)
    severity="default"
  return _grief_get_ill(c,name,event_triggered,lethal,severity)
Cat.get_ill=_cough_get_ill
_original_cough_risks=_MedicalEvents.give_risks
def _cough_risks(cat,event_list,condition,progression,conditions,dictionary):
  advancing=condition in _COUGH_NEXT and dictionary is cat.illnesses
  if advancing:_COUGH_PROGRESS.add(cat.ID)
  try:return _original_cough_risks(cat,event_list,condition,progression,conditions,dictionary)
  finally:
    if advancing:_COUGH_PROGRESS.discard(cat.ID)
_MedicalEvents.give_risks=staticmethod(_cough_risks)

# Disable duplicate native respiratory transmission, preserve other infections.
_original_cough_contact=Cat.contact_with_ill_cat
def _cough_contact(cat,other):
  if other is None or game.clan is None or game.clan.game_mode=="classic":return _original_cough_contact(cat,other)
  saved={n:d["infectiousness"] for n,d in other.illnesses.items() if n in _COUGH_STAGES}
  try:
    for n in saved:other.illnesses[n]["infectiousness"]=0
    return _original_cough_contact(cat,other)
  finally:
    for n,value in saved.items():
      if n in other.illnesses:other.illnesses[n]["infectiousness"]=value
Cat.contact_with_ill_cat=_cough_contact
_original_cough_outbreak=type(events_class).handle_outbreaks
def _cough_outbreak(self,cat):
  if game.clan.game_mode=="classic":return _original_cough_outbreak(self,cat)
  saved={n:d["infectiousness"] for n,d in cat.illnesses.items() if n in _COUGH_STAGES}
  try:
    for n in saved:cat.illnesses[n]["infectiousness"]=0
    return _original_cough_outbreak(self,cat)
  finally:
    for n,value in saved.items():
      if n in cat.illnesses:cat.illnesses[n]["infectiousness"]=value
type(events_class).handle_outbreaks=_cough_outbreak
_original_isolation_work=Cat.not_working
def _isolation_work(cat):
  return _original_isolation_work(cat) or _cough_isolated(cat)
Cat.not_working=_isolation_work
def set_quarantine(cid,enabled):
  cat=Cat.all_cats.get(cid)
  if game.clan.game_mode=="classic" or not _training_member(cat) or not _cough_stage(cat):raise ValueError("Only living respiratory patients can be isolated in expanded modes")
  ids=_cough_state()["isolated"]
  if enabled and cid not in ids:ids.append(cid);_end_patrol_containing(cid)
  elif not enabled and cid in ids:ids.remove(cid)
def _cough_prepare():
  if game.clan.game_mode=="classic":return {}
  before={}
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    stage=_cough_stage(c)
    if not stage:continue
    before[c.ID]=stage
    d=c.illnesses[stage]
    d["infectiousness"]=round(1/_COUGH_RATE[stage])
    if stage=="yellowcough":d["severity"]="severe"
    if stage=="redcough":d["duration"]=min(d["duration"],5)
    if stage in _COUGH_NEXT:d["risks"]=[{"name":_COUGH_NEXT[stage],"chance":_COUGH_ADVANCE[stage]}]
  return before
def _cough_tick(before):
  if game.clan.game_mode=="classic":return
  state=_cough_state();moon=game.clan.age
  if state["lastMoon"]==moon:return
  state["lastMoon"]=moon
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  for c in living:
    if c.ID in before and not _cough_stage(c):
      state["immunity"][c.ID]=moon+random.randint(3,6)
      if before[c.ID] in ("greencough","yellowcough","redcough") and random.random()<.08:
        _medical_add(c,"asthma","develops lasting breathing difficulties after a severe respiratory infection")
  state["isolated"]=[c.ID for c in living if _cough_isolated(c)]
  state["immunity"]={cid:end for cid,end in state["immunity"].items() if end>moon}
  sources=[c for c in living if _cough_stage(c)]
  for c in living:
    if _cough_stage(c) or _cough_immune(c):continue
    exposures=[]
    for source in sources:
      risk=_COUGH_RATE[_cough_stage(source)]
      if _cough_isolated(source):risk*=.12 if c.status in ("medicine cat","medicine cat apprentice") else .025
      if c.status in ("kitten","newborn") and source.status in ("kitten","newborn"):risk*=1.5
      if c.moons>=120 or "weakened immune system" in c.permanent_condition:risk*=1.25
      if game.clan.current_season in ("Leaf-bare","Leaf-fall"):risk*=1.2
      exposures.append((source,min(.35,risk*min(1,5/max(1,len(living))))))
    if not exposures:continue
    survival=1
    for _,risk in exposures:survival*=1-risk
    if random.random()>=1-survival:continue
    source=random.choices([x[0] for x in exposures],weights=[x[1] for x in exposures])[0]
    stage=_cough_entry(c)
    c.get_ill(stage,event_triggered=True)
    if stage in c.illnesses:game.cur_events_list.append(Single_Event(f"{c.name} catches {stage} after contact with {source.name}.","health",[c.ID,source.ID]))

def _balanced_grief(self,body):
  if game.clan is not None and (self.ID in clangensim_data.get("declined_recruits",[]) or self.ID in clangensim_data.get("pending_recruits",{})):return
  counts={cid:len(entries) for cid,entries in Cat.grief_strings.items()}
  _grief_context.append(self)
  try:
    result=_original_grief(self,body)
  finally:
    _grief_context.pop()
  for cid,entries in Cat.grief_strings.items():
    cat=Cat.all_cats.get(cid)
    if not cat:continue
    condition=cat.illnesses.get("grief stricken",{})
    for i in range(counts.get(cid,0),len(entries)):
      text,ids,kind=entries[i]
      if kind!="major":continue
      if condition.get("severity")=="severe":
        text=f"{cat.name} is overwhelmed by the loss of {self.name} and needs time away from duties (severe grief)."
      else:
        text=f"{cat.name} is grieving the loss of {self.name}, but continues to help the Clan (ordinary grief)."
      entries[i]=(text,ids,kind)
  return result
Cat.grief=_balanced_grief

def _migrate_grief_severity():
  for cat in Cat.all_cats.values():
    illness=cat.illnesses.get("grief stricken")
    if illness and illness.get("severity") not in ("minor","severe"):
      rec=clangensim_data.get("cat_development_v1",{}).get(cat.ID,{})
      grief=rec.get("emotions",{}).get("grief",0)
      illness["severity"]="severe" if grief>=65 else "minor"

def _dev_keep_memory(memory):
  text=memory.get("text","")
  if text.startswith("Began training with "):
    return False
  if " session (" in text and " completes " in text and " with " in text:
    return False
  if " receives a failed in their promotion assessment with " in text:
    return False
  if text=="Early upbringing influenced their developing personality.":
    return False
  return True

def _dev_memory(cat,text,kind="neutral"):
  if not _dev_keep_memory({"text":text}):
    return
  rec=_development_record(cat)
  rec["memories"].append({"moon":game.clan.age,"age":cat.moons,"text":text,"kind":kind})
  rec["memories"]=rec["memories"][-120:]

def _dev_fear(cat,kind,amount):
  rec=_development_record(cat)
  rec["fears"][kind]=min(100,rec["fears"].get(kind,0)+amount)
  _dev_emotion(rec,fear=amount//2,stress=amount//3)

def _development_snapshot(cat):
  return {"name":str(cat.name),"rank":cat.status,"dead":cat.dead,"outside":cat.outside,
    "mates":list(cat.mate),"kids":list(cat.get_children()),"mentor":cat.mentor,
    "conditions":list(cat.injuries)+list(cat.illnesses)+list(cat.permanent_condition),
    "trait":_survival_trait_label(cat)}
_dev_before={}
def _development_before_moon():
  global _dev_before
  _dev_before={}
  for cat in list(Cat.all_cats.values()):
    if cat.ID not in game.clan.clan_cats or cat.dead: continue
    if _survival_active(cat):
      _development_record(cat)
    _dev_before[cat.ID]=_development_snapshot(cat)

def _generations_training_target(cat):
  return {"Exceptional":4,"Quick learner":5,"Average learner":6,"Slow learner":7,"Needs extra practice":8}.get(_survival_learning(cat)[0],6)

def _generations_training_elapsed(cat):
  starts=clangensim_data.setdefault("apprenticeship_starts_v1",{})
  # Existing apprentices have no recorded ceremony age; use a conservative estimate.
  start=starts.setdefault(cat.ID,min(6,cat.moons))
  return max(0,cat.moons-start)

def _early_graduation_eligible(cat):
  if clangensim_data.get("generations"):
    return cat.moons>=6 and _generations_training_elapsed(cat)>=_generations_training_target(cat)
  if cat.moons>=12:return True
  if cat.moons<8:return False
  learning=_survival_learning(cat)[0]
  # Exceptional learners may graduate from eight; quick learners from eleven.
  return learning=="Exceptional" if cat.moons<=10 else learning in ("Exceptional","Quick learner")

def _assessment_multiplier(cat):
  if clangensim_data.get("generations"):return 1.0
  return 1.90 if cat.moons<=8 else 1.75 if cat.moons==9 else 1.60 if cat.moons<=10 else 1.30 if cat.moons==11 else 1.0

def _dev_assessment(cat):
  req=_DEV_ASSESSMENTS.get(cat.status)
  if not req:return None
  points=_special_skill_record(cat)["points"]
  rec=_development_record(cat)
  return {"requirements":[{"name":s,"level":round(points[s],1),"required":round(n*_assessment_multiplier(cat),1)} for s,n in req.items()],
    "ready":_early_graduation_eligible(cat) and all(points[s]>=n*_assessment_multiplier(cat) for s,n in req.items()),
    "last":rec.get("assessment")}

def _dev_career(cat,rec):
  if cat.moons<6:return
  roles=_SKILL_ROLE.get(cat.status,())
  if rec["career"] is None and roles:
    skill=_special_skill_record(cat)
    rec["career"]=max(roles,key=lambda s:skill["aptitude"][s]+(2 if s==rec["enjoys"] else 0))
  target=rec["career"]
  if target and not rec["careerAchieved"] and _special_skill_record(cat)["points"][target]>=85:
    rec["careerAchieved"]=True
    label="parenting" if target=="kit care" else target
    _dev_memory(cat,f"Achieved career ambition: excel at {label}.","positive")
    _dev_emotion(rec,happiness=12,confidence=10)
    game.cur_events_list.append(Single_Event(f"{cat.name} has achieved their career ambition in {label}.","misc",[cat.ID]))

def _development_after_moon():
  from scripts.cat.personality import Personality
  living=[c for c in Cat.all_cats.values() if _survival_active(c) and c.ID in game.clan.clan_cats]
  dead_now={cid for cid,old in _dev_before.items() if not old["dead"] and Cat.all_cats.get(cid) and Cat.all_cats[cid].dead}
  for cat in living:
    rec=_development_record(cat)
    old=_dev_before.get(cat.ID)
    # Gentle recovery toward baseline; serious events can outweigh it.
    for k,base in (("happiness",60),("stress",20),("confidence",50),("loneliness",20),("loyalty",70),("fear",0),("grief",0)):
      cur=rec["emotions"][k]
      rec["emotions"][k]=cur+max(-2,min(2,base-cur))
    if old is None and cat.moons<=1:
      _dev_memory(cat,"Born into the Clan.","positive")
    if old:
      if old["rank"]!=cat.status:
        _dev_memory(cat,f"Became {cat.status} as {cat.name}.","positive")
        _dev_emotion(rec,happiness=8,confidence=9)
      for mid in set(cat.mate)-set(old["mates"]):
        mate=Cat.all_cats.get(mid)
        if mate:
          _dev_memory(cat,f"Became mates with {mate.name}.","positive")
          _dev_emotion(rec,happiness=10,loneliness=-10)
      for mid in set(old["mates"])-set(cat.mate)-dead_now:
        _dev_memory(cat,f"Relationship with {_dev_before.get(mid,{}).get('name','a former mate')} ended.","negative")
        _dev_emotion(rec,grief=8,stress=8,happiness=-7)
      newkids=set(cat.get_children())-set(old["kids"])
      if newkids:
        _dev_memory(cat,f"Welcomed {len(newkids)} new kits into the family.","positive")
        _dev_emotion(rec,happiness=8,confidence=4)
      if old["mentor"]!=cat.mentor and cat.mentor and Cat.all_cats.get(cat.mentor):
        _dev_memory(cat,f"Began training with {Cat.all_cats[cat.mentor].name}.","neutral")
      for condition in set(list(cat.injuries)+list(cat.illnesses)+list(cat.permanent_condition))-set(old["conditions"]):
        _dev_memory(cat,f"Developed {condition}.","negative")
        _dev_emotion(rec,stress=5,happiness=-3)
        if condition in ("broken bone","broken pelvis","broken ribs","mangled leg","concussion","head damage","severe burn","snake bite","water in their lungs","miscarriage"):
          fear={"severe burn":"fire","snake bite":"snakes","water in their lungs":"deep water","miscarriage":"pregnancy complications"}.get(condition,"serious injury")
          _dev_fear(cat,fear,25)
      close=set(old["mates"]+old["kids"]+[p for p in (cat.parent1,cat.parent2,old["mentor"]) if p])
      for cid in dead_now:
        if cid not in clangensim_data.get("recruitment_members",[]):continue
        rel=cat.relationships.get(cid)
        if cid in close or (rel and rel.platonic_like>=75):
          _dev_memory(cat,f"Lost {_dev_before[cid]['name']}.","negative")
          _dev_emotion(rec,grief=24,happiness=-12,stress=10,loneliness=8)
      if old["trait"]!=_survival_trait_label(cat):
        _dev_memory(cat,f"Personality changed from {old['trait']} to {_survival_trait_label(cat)}.","neutral")
    if cat.not_working():_dev_emotion(rec,stress=3,happiness=-2)
    hostile=sum(1 for r in cat.relationships.values() if _survival_active(r.cat_to) and r.dislike>=60)
    if hostile:_dev_emotion(rec,stress=min(6,hostile*2),loyalty=-min(3,hostile))
    if cat.moons<6:
      parents=[Cat.all_cats.get(p) for p in list(cat.get_parents())+list(cat.adoptive_parents)]
      parents={p.ID:p for p in parents if _survival_active(p)}
      for parent in parents.values():
        style=_development_record(parent)["parenting"]
        if style in ("nurturing","encouraging","protective","permissive"):
          rec["upbringing"]["support"]+=1
          _dev_emotion(rec,happiness=3,confidence=2,stress=-2)
          _survival_change_relation(cat,parent,{"trust":2,"comfortable":2})
        elif style in ("strict","demanding","overprotective"):
          rec["upbringing"]["pressure"]+=1
          _dev_emotion(rec,stress=3,confidence=-1)
        else:
          rec["upbringing"]["neglect"]+=1
          _dev_emotion(rec,loneliness=4,confidence=-2)
    elif cat.moons>=6 and cat.moons<15 and not rec.get("upbringingApplied"):
      rec["upbringingApplied"]=True
      up=rec["upbringing"]
      # Bounded facet change; let engine choose a valid matching trait.
      if sum(up.values())>=3:
        p=cat.personality
        p.stability=max(0,min(16,p.stability+(2 if up["support"]>=up["pressure"]+up["neglect"] else -2)))
        p.sociability=max(0,min(16,p.sociability+(1 if up["support"]>up["neglect"] else -1)))
        if not p.is_trait_valid():p.choose_trait()
        _dev_memory(cat,"Early upbringing influenced their developing personality.","neutral")
    if cat.moons>=15 and game.clan.age-rec["lastEvolution"]>=12 and random.random()<.035:
      e=rec["emotions"]
      if e["stress"]>=65 or e["grief"]>=65 or e["confidence"]>=80:
        before=_survival_trait_label(cat)
        p=cat.personality
        p.stability=max(0,min(16,p.stability+(-2 if max(e["stress"],e["grief"])>=65 else 2)))
        if not p.is_trait_valid():p.choose_trait()
        rec["lastEvolution"]=game.clan.age
        after=_survival_trait_label(cat)
        if before!=after:
          _dev_memory(cat,f"Life experiences changed their personality from {before} to {after}.","neutral")
          game.cur_events_list.append(Single_Event(f"{cat.name}'s experiences have changed their personality to {after}.","misc",[cat.ID]))
    for fear in list(rec["fears"]):
      rec["fears"][fear]=max(0,rec["fears"][fear]-(2 if rec["emotions"]["stress"]<40 else 1))
      if rec["fears"][fear]==0:del rec["fears"][fear]
    _individual_tick(cat,rec,old,dead_now)
    _dev_career(cat,rec)

def _development_skill_factor(cat,skill):
  rec=_development_record(cat)
  e=rec["emotions"]
  factor=(1.15 if skill==rec["enjoys"] else .85 if skill==rec["dislikes"] else 1)
  factor*=.85 if e["stress"]>=70 else 1.08 if e["confidence"]>=75 else 1
  if rec["career"]==skill and not rec["careerAchieved"]:factor*=1.12
  return factor

def _development_display(cat):
  rec=_development_record(cat)
  return dict(rec, memories=[m for m in rec['memories'] if _dev_keep_memory(m)], enjoys="parenting" if rec["enjoys"]=="kit care" else rec["enjoys"], dislikes="parenting" if rec["dislikes"]=="kit care" else rec["dislikes"], career="parenting" if rec["career"]=="kit care" else rec["career"], assessmentDetails=_dev_assessment(cat),careerProgress=round(_special_skill_record(cat)["points"].get(rec["career"],0),1))


# Clan bloodline generation: the longest known biological line from an
# admitted founder. Preserve known depths if ancestors are later faded.
def _clan_generation(cat, visiting=None):
  admitted=set(clangensim_data.get("recruitment_members",[]))
  records=clangensim_data.setdefault("clan_generations_v1",{})
  if cat.ID not in admitted and visiting is None:
    if not any(cat.ID in (child.parent1,child.parent2) for child in Cat.all_cats.values() if child.ID in admitted):return None
  visiting=set() if visiting is None else visiting
  if cat.ID in visiting:return None
  visiting.add(cat.ID)
  depths=[]
  for pid in (cat.parent1,cat.parent2):
    if not pid:continue
    parent=Cat.all_cats.get(pid)
    value=_clan_generation(parent,visiting) if parent is not None else records.get(pid)
    if value is not None:depths.append(value)
    elif parent is not None or pid not in admitted:depths.append(1)
  visiting.remove(cat.ID)
  previous=records.get(cat.ID)
  if depths:
    value=max(max(depths)+1,previous or 1)
  elif previous is not None:
    value=previous
  elif any(pid in admitted for pid in (cat.parent1,cat.parent2) if pid):
    # Missing clan ancestry cannot be reliably reconstructed.
    return None
  else:
    value=1
  records[cat.ID]=value
  return value

# Nursery duty is derived from the save rather than changing native ranks.
# Native ClanGen does not support queen as a permanent status.
def _queen_duty(cat):
  if game.clan is None or not _survival_active(cat) or cat.ID not in game.clan.clan_cats or cat.status != "warrior":
    return False
  if _parenthood_record(cat)["career"] in ("training","permanent queen","nursery caretaker"):
    return True
  if cat.ID in game.clan.pregnancy_data:
    return True
  for kit in Cat.all_cats.values():
    if not _survival_active(kit) or kit.ID not in game.clan.clan_cats or kit.status not in ("newborn", "kitten"):
      continue
    # Biological mothers and adoptive caregivers take nursery duty.
    if cat.ID in (kit.parent1, kit.parent2) and cat.gender == "female":
      return True
    if cat.ID in kit.adoptive_parents:
      return True
  return False

def cat_to_dict(cat, depth=1, preview=False):
  if cat is None:
    return None

  if cat.status in ['kittypet', 'loner', 'rogue', 'former Clancat']:
    backstory = cat.status
  elif cat.backstory:
    backstory = 'Clanborn'
    for category in BACKSTORIES["backstory_categories"]:
      if cat.backstory in BACKSTORIES["backstory_categories"][category]:
        backstory = BACKSTORIES["backstory_display"][category]
        break
  else:
    backstory = 'Clanborn'

  preview = preview or game.clan is None
  if not cat.inheritance:
    cat.create_inheritance_new_cat()
  if "leader" in cat.status and not cat.dead and not preview and ("dawn" not in clangensim_data or clangensim_data["dawn"].get("lifeCeremony",{}).get("lives",1)>1):
    leader_lives = game.clan.leader_lives
  else:
    leader_lives = None

  if cat.pronouns:
    pronouns = f"{cat.pronouns[0]["subject"]}/{cat.pronouns[0]["object"]}"
  else:
    pronouns = "they/then"

  if depth <= 0:
    former_apprentices = cat.former_apprentices
    mates = cat.mate
    apprentices = cat.apprentice
    mentor = cat.mentor
    description = cat.describe_cat(True)
    parents = list(cat.get_parents())
    adoptive_parents = cat.inheritance.get_adoptive_parents()
  else:
    former_apprentices = id_list_to_dict_list(cat.former_apprentices)
    mates = id_list_to_dict_list(cat.mate)
    apprentices = id_list_to_dict_list(cat.apprentice)
    mentor = cat_to_dict(Cat.fetch_cat(cat.mentor), 0)
    parents = id_list_to_dict_list(cat.get_parents())
    description = cat.describe_cat()
    adoptive_parents = id_list_to_dict_list(cat.inheritance.get_adoptive_parents())

  return {
    'dawnEnergy': _dawn_energy(cat)["energy"] if not preview and "dawn" in clangensim_data else None,
    'dawnPatrols': dict(_dawn_energy(cat)["used"]) if not preview and "dawn" in clangensim_data else None,
    'ID': cat.ID,
    'name': {
      'prefix': cat.name.prefix,
      'suffix': cat.name.suffix,
      'display': str(cat.name),
      'specSuffixHidden': cat.name.specsuffix_hidden
    },
    'description': description,
    'age': cat.age,
    'moons': cat.moons,
    'conduct': _justice_cat_display(cat) if not preview and depth>0 else None,
    'generation': _clan_generation(cat) if not preview and depth>0 else None,
    'nameOrigin': clangensim_data.get('name_origins_v1',{}).get(cat.ID) if not preview and depth>0 else None,
    'ambition': (_survival_goal(cat) or None) if not preview else None,
    'ambitionProgress': _survival_goal_progress(cat) if not preview else '',
    'reputationLabels': _survival_reputation_labels(cat) if depth > 0 and not preview else [],
    'fertility': _survival_fertility(cat)[0] if cat.moons >= 14 and not preview else None,
    'litterTendency': ("very small","small","average","large","very large")[_litter_gene(cat)+2] if not preview and depth>0 else None,
    'largestLitter': _litter_history(cat).get("largest",0) if not preview else None,
    'fertilityMultiplier': round(_survival_fertility(cat)[1], 2) if cat.moons >= 14 and not preview else None,
    'gender': cat.genderalign,
    'sex': cat.gender,
    'pronouns': pronouns,
    'status': cat.status,
    'outsideParentOrigin': clangensim_data.get("outside_parents_v1",{}).get(cat.ID),
    'careerRole': (_career_specialty(cat) or _nursery_role(cat)) if not preview else cat.status,
    'queenDuty': not preview and _queen_duty(cat),
    'parenthood': _parenthood_display(cat) if not preview and depth>0 and cat.moons>=6 else None,
    'outside': cat.outside,
    'prisonerClan': clangensim_data.get('war_prisoners', {}).get(cat.ID, {}).get('clan') if not preview else None,
    'pendingRecruit': not preview and cat.ID in clangensim_data.get('pending_recruits', {}) and not cat.dead and not cat.exiled,
    'exiled': cat.exiled,
    'isDrivenOff': cat.driven_out,
    'backstory': backstory,
    'dead': cat.dead,
    'inDarkForest': cat.df,
    'trait': _survival_trait_label(cat),
    'individuality': _individual_display(cat) if not preview and depth>0 else None,
    'genetics': _genome(cat) if not preview and depth>0 else None,
    'specializedSkills': _special_skill_display(cat) if depth > 0 and not preview else [],
    'development': _development_display(cat) if depth > 0 and not preview else None,
    'emotionalCare': _therapy_cases(cat) if depth > 0 and not preview else [],
    'skillString': cat.skills.skill_string() + ((' | ' + _survival_learning(cat)[0].lower()) if cat.status in _SURVIVAL_APPRENTICES else ''),
    'mentor': mentor,
    'apprentices': apprentices,
    'formerApprentices': former_apprentices,
    'parents': parents,
    'adoptiveParents': adoptive_parents,
    'mates': mates,
    'experience': cat.experience,
    'experienceLevel': cat.experience_level,
    'thought': cat.thought,
    'canWork': not cat.not_working(),
    'visiblyUnwell': not preview and not cat.dead and bool(any(name != 'grief stricken' or illness.get('severity') != 'minor' for name, illness in cat.illnesses.items()) or cat.injuries or _chronic_not_working(cat)),
    'lives': leader_lives,
    'pelt': {
      'name': cat.pelt.name,
      'colour': cat.pelt.colour,
      'skin': cat.pelt.skin,
      'pattern': cat.pelt.pattern,
      'tortieBase': cat.pelt.tortiebase,
      'tortiePattern': cat.pelt.tortiepattern,
      'tortieColour': cat.pelt.tortiecolour,
      'spritesName': cat.pelt.get_sprites_name(),
      'whitePatches': cat.pelt.white_patches,
      'points': cat.pelt.points,
      'vitiligo': cat.pelt.vitiligo,
      'eyeColour': cat.pelt.eye_colour,
      'eyeColour2': cat.pelt.eye_colour2,
      'scars': cat.pelt.scars,
      'tint': cat.pelt.tint,
      'whitePatchesTint': cat.pelt.white_patches_tint,
      'accessory': cat.pelt.accessory,
      'catSprites': cat.pelt.cat_sprites,
      'reverse': cat.pelt.reverse
    },
    'toggles': {
      'preventKits': cat.no_kits,
      'preventRetire': cat.no_retire,
      'preventMates': cat.no_mates
    }
  }

def save_clangensim_data():
  clangensim_data["clan_settings_v1"]=dict(game.clan.clan_settings)
  path = f"{get_save_dir()}/{game.clan.name}/.clangensim.json"
  with open(path+".tmp", "w", encoding="utf8") as f:
    json.dump(clangensim_data, f)
  os.replace(path+".tmp",path)


# Organization dashboards: read native state, archive observed history only.
def _org_state():
  return clangensim_data.setdefault("organization_v1",{"started":game.clan.age,"months":{},"favorites":[],"births":[],"deaths":[]})
def _org_members():
  admitted=set(clangensim_data.get("recruitment_members",[]))
  return [c for c in Cat.all_cats.values() if c.ID in admitted]
def _org_living(c):
  return _survival_active(c) and c.ID in game.clan.clan_cats
def _org_ref(c):
  return {"id":c.ID,"name":str(c.name),"age":c.moons,"role":_career_specialty(c) or _nursery_role(c),"dead":bool(c.dead),"outside":bool(c.outside or c.exiled)}
def _org_snapshot():
  state=_org_state()
  admitted=set(clangensim_data.get("recruitment_members",[]))
  state["deaths"][:]=[d for d in state["deaths"] if d.get("id") in admitted]
  cats=_org_members()
  living=[c for c in cats if _org_living(c)]
  state["months"][str(game.clan.age)]={"moon":game.clan.age,"population":len(living),"kits":sum(c.moons<6 for c in living),"apprentices":sum(c.status in _SURVIVAL_APPRENTICES for c in living),"births":sum(b["moon"]==game.clan.age for b in state["births"]),"deaths":sum(d["moon"]==game.clan.age for d in state["deaths"]),"events":[{"text":e.text,"types":list(e.types),"ids":list(e.cats_involved or [])} for e in game.cur_events_list if _clan_event_visible(e)],"leader":str(game.clan.leader.name) if _survival_active(game.clan.leader) else None,"war":game.clan.war.get("enemy") if game.clan.war.get("at_war") else None}
def _org_after_moon(before):
  state=_org_state()
  for c in _org_members():
    if c.ID not in before and c.moons==0 and c.ID in clangensim_data.get("recruitment_members",[]):
      state["births"].append(dict(_org_ref(c),moon=game.clan.age))
    elif c.ID in before and not before[c.ID] and c.dead:
      state["deaths"].append(dict(_org_ref(c),moon=game.clan.age))
  _org_snapshot()
def _org_conditions(c):
  result=[]
  for kind,conditions in (("condition",c.permanent_condition),("illness",c.illnesses),("injury",c.injuries)):
    for name,d in conditions.items():
      start=d.get("moon_start")
      duration=d.get("duration")
      result.append({"name":name,"kind":kind,"severity":d.get("severity","unknown"),"moons":max(0,game.clan.age-start) if isinstance(start,(int,float)) else None,"remaining":max(0,duration) if kind!="condition" and isinstance(duration,(int,float)) else None,"infectious":bool(d.get("infectiousness",0))})
      if "dawn" in clangensim_data:
        state=clangensim_data["dawn"]
        row=result[-1];row["unit"]="days"
        rec=None
        if kind!="condition" and name in _DAWN_RECOVERY_DAYS:
          key=f"{c.ID}:{kind}:{name}"
          records=state.setdefault("recoveryDays",{})
          if key not in records:
            low,high=_DAWN_RECOVERY_DAYS[name]
            records[key]={"remaining":random.randint(low,high),"lastDay":state["day"],"startedDay":state["day"]}
          rec=records[key]
          row["remaining"]=rec["remaining"]
        else:
          row["remaining"]=None
        row["moons"]=max(0,state["day"]-rec["startedDay"]) if rec and "startedDay" in rec else None
        if kind=="condition":row["remaining"]=None

  return result

def _family_readiness(living):
  clan=game.clan
  pending={pid for cid,d in clan.pregnancy_data.items() for pid in (cid,d.get("second_parent")) if pid}
  def blockers(c):
    reasons=[]
    if c.moons<12 or c.age in ("newborn","kitten","adolescent"):reasons.append("Too young")
    if c.no_kits:reasons.append("Kits disabled")
    if c.ID in pending:reasons.append("Already expecting a litter")
    if c.birth_cooldown>0:reasons.append(f"Birth cooldown: {c.birth_cooldown} moons")
    if "recovering from birth" in c.injuries:reasons.append("Recovering from birth")
    if _survival_fertility(c)[1]<=0:reasons.append("Infertile")
    return reasons
  pairs=[]
  seen=set()
  for c in living:
    for tid in c.mate:
      other=Cat.all_cats.get(tid)
      if not _survival_active(other) or other.ID not in clan.clan_cats or c.ID not in other.mate:continue
      key=tuple(sorted((c.ID,other.ID)))
      if key in seen:continue
      seen.add(key)
      adoption=c.gender==other.gender and not clan.clan_settings["same sex birth"] and clan.clan_settings["same sex adoption"]
      reasons=[f"{p.name}: {why}" for p in (c,other) for why in blockers(p) if not (adoption and why=="Infertile")]
      if c.gender==other.gender and not clan.clan_settings["same sex birth"] and not adoption:reasons.append("Biological pairing unavailable; adoption disabled")
      if c.is_related(other,clan.clan_settings["first cousin mates"]):reasons.append("Related pair")
      pairs.append({"a":_org_ref(c),"b":_org_ref(other),"reasons":reasons,"adoption":adoption})
  singles=[{"cat":_org_ref(c),"reasons":blockers(c)+([] if clan.clan_settings["single parentage"] else ["Single parentage disabled"])} for c in living if c.moons>=12 and not any(_survival_active(Cat.all_cats.get(tid)) for tid in c.mate)]
  return {"pairs":pairs,"singles":singles,"singleParentage":bool(clan.clan_settings["single parentage"]),"affairs":bool(clan.clan_settings["affair"])}

def _nursery_tick():
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  kits=[c for c in living if c.status in ("kitten","newborn") and 1<=c.moons<6]
  for c in kits:
    if _recovery_blocks_learning(c):continue
    rec=_development_record(c)
    seen=rec.setdefault("childhoodMilestones",[])
    milestone={1:"Begins exploring the nursery",2:"Shows an individual personality",3:"Develops interests through play",4:"Discovers early talents",5:"Prepares for apprenticeship"}.get(c.moons)
    if milestone and milestone not in seen:
      seen.append(milestone)
      _dev_memory(c,milestone,"positive")
    if random.random()>.35:continue
    peers=[p for p in kits if p.ID!=c.ID and not _recovery_blocks_learning(p)]
    caregivers=[p for p in living if (p.ID in (c.parent1,c.parent2,*c.adoptive_parents) or _queen_duty(p)) and not _recovery_blocks_learning(p)]
    if peers and random.random()<.5:
      other=random.choice(peers)
      _survival_change_relation(c,other,{"platonic_like":4,"trust":2})
      _survival_change_relation(other,c,{"platonic_like":4,"trust":2})
      msg=f"{c.name} and {other.name} spend the day playing together."
      ids=[c.ID,other.ID]
      _dev_emotion(rec,happiness=4,confidence=2)
    elif caregivers:
      other=random.choice(caregivers)
      _survival_change_relation(c,other,{"trust":4,"comfortable":4})
      _special_skill_gain(other,"kit care",1)
      _dev_emotion(rec,happiness=4,stress=-3)
      msg=f"{other.name} spends time comforting and caring for {c.name}."
      ids=[c.ID,other.ID]
    else:
      msg=f"{c.name} explores camp and discovers new interests."
      ids=[c.ID]
      _dev_emotion(rec,confidence=3)
    _dev_memory(c,msg,"positive")
    game.cur_events_list.append(Single_Event(msg,["nursery"],ids))

def _nursery_family(c):
  rec=_parenthood_record(c)
  target={"childfree":0,"small":2,"modest":4,"large":8,"very large":12,"lifelong parent":None}[rec["preference"]]
  return dict(_org_ref(c),preference=rec["preference"],children=_parenthood_count(c),target=target,wants=_parenthood_intent(c),parenting=round(_special_skill_record(c)["points"]["kit care"],1))

def get_organization():
  _org_snapshot()
  state=_org_state()
  members=_org_members()
  living=[c for c in members if _org_living(c)]
  byid={c.ID:c for c in Cat.all_cats.values()}
  def ref(cid):
    c=byid.get(cid)
    return _org_ref(c) if c else None
  pregnancies=[]
  for cid,d in game.clan.pregnancy_data.items():
    c=byid.get(cid)
    if not c or not _org_living(c):continue
    pregnancies.append({"cat":_org_ref(c),"parent":ref(d.get("second_parent")),"moons":d.get("moons",0),"due":max(0,2-d.get("moons",0)),"parenthood":clangensim_data.get("parenthood_pregnancies_v1",{}).get(cid),"conditions":[x["name"] for x in _org_conditions(c) if x["name"]!="pregnant"]})
  litters={}
  for c in living:
    if c.status not in ("kitten","newborn"):continue
    parents=sorted(set(p for p in (c.parent1,c.parent2) if p))
    key=(tuple(parents),c.moons,c.ID if not parents else "")
    group=litters.setdefault(key,{"parents":[ref(p) for p in parents if ref(p)],"kits":[],"age":c.moons})
    rec=_development_record(c)
    group["kits"].append(dict(_org_ref(c),emotions=rec["emotions"],trait=_survival_trait_label(c),interest=rec.get("enjoys"),milestones=rec.get("childhoodMilestones",[]),health=[x["name"] for x in _org_conditions(c)],adoptive=[ref(p) for p in c.adoptive_parents if ref(p)]))
  patients=[dict(_org_ref(c),canWork=not c.not_working(),quarantined=_cough_isolated(c),respiratory=_cough_stage(c),conditions=_org_conditions(c)) for c in living if c.illnesses or c.injuries or c.permanent_condition]
  family=[dict(_org_ref(c),parents=[p for p in (c.parent1,c.parent2) if p],adoptive=list(c.adoptive_parents)) for c in Cat.all_cats.values()]
  dead=[c for c in members if c.dead]
  return to_js({"moon":game.clan.age,"started":state["started"],"readiness":_family_readiness(living),"mateReport":_mate_report(living),"queens":[_org_ref(c) for c in living if _queen_duty(c) or (c.status=="apprentice" and _parenthood_record(c)["career"]=="nursery apprentice")],"nurseryFamilies":[_nursery_family(c) for c in living if c.moons>=12],"nurseryNews":[e.text for e in game.cur_events_list if "nursery" in e.types],"pregnancies":pregnancies,"litters":list(litters.values()),"patients":patients,"respiratoryImmunity":sum(_cough_immune(c) for c in living),"healers":[_org_ref(c) for c in living if c.status in ("medicine cat","medicine cat apprentice")],"herbs":dict(game.clan.herbs),"classic":game.clan.game_mode=="classic","family":family,"favorites":state["favorites"],"months":sorted(state["months"].values(),key=lambda m:m["moon"]),"births":state["births"],"deaths":state["deaths"],"living":len(living),"knownDead":len(dead),"averageLifespan":round(sum(c.moons for c in dead)/len(dead),1) if dead else None},dict_converter=js.Object.fromEntries)
def toggle_favorite(cid):
  if cid not in Cat.all_cats:raise ValueError("Cat not found")
  favorites=_org_state()["favorites"]
  if cid in favorites:favorites.remove(cid)
  else:favorites.append(cid)
  return cid in favorites
def get_favorites():
  return to_js(list(_org_state()["favorites"]))

def save_game():
  _repair_admitted_members()
  _restore_manual_mentors()
  _unique_clan_names()
  for cid in clangensim_data.get("pending_recruits",{}):
    c=Cat.all_cats.get(cid)
    if c and not c.dead:game.clan.add_cat(c)
  _story_archive()
  _org_snapshot()
  game.save_cats()
  game.clan.save_clan()
  game.clan.save_pregnancy(game.clan)
  game.save_events()
  if clangensim_data:
    save_clangensim_data()

def initialize_starting_cats():
  cats = []
  # Starter previews are mode-neutral, even while a Dawn save is loaded.
  dawn_state=clangensim_data.pop("dawn",None)
  try:
    create_example_cats()
  finally:
    if dawn_state is not None:clangensim_data["dawn"]=dawn_state
  for cat in game.choose_cats.values():
    if not cat.name.suffix:cat.name.suffix=_natural_suffix(cat.name.prefix,None)
    cat.name.specsuffix_hidden=False
  _unique_clan_names(game.choose_cats.values())
  for cat in game.choose_cats.values():
    cats.append(cat_to_dict(cat, preview=True))
  return to_js(cats, dict_converter=js.Object.fromEntries)

def create_clan(clan_name, leader, deputy, med_cat, biome, camp, game_mode, members, season):
  generations = game_mode=="generations"
  if generations:game_mode="expanded"
  dawn = game_mode.startswith("dawn:")
  background = game_mode.split(":",1)[1] if dawn else None
  if dawn: game_mode = "expanded"
  erase_clan()
  clangensim_data.clear()

  game.mediated.clear()
  game.patrolled.clear()
  game.cat_to_fade.clear()
  Cat.outside_cats.clear()
  Patrol.used_patrols.clear()
  game.clan = Clan(
    name=clan_name,
    leader=Cat.all_cats[leader],
    deputy=None if dawn else Cat.all_cats[deputy],
    medicine_cat=None if dawn else Cat.all_cats[med_cat],
    biome=biome,
    camp_bg=camp,
    game_mode=game_mode,
    starting_members=[] if dawn else list(map(lambda cat_id : Cat.all_cats[cat_id], members)),
    starting_season=season
  )
  if not dawn:
    for c in [game.clan.leader,game.clan.deputy,game.clan.medicine_cat,*[Cat.all_cats[cid] for cid in members]]:
      if c is not None:
        if not c.name.suffix:c.name.suffix=_natural_suffix(c.name.prefix,None)
        c.name.specsuffix_hidden=False
  game.clan.chosen_symbol = clan_symbol_sprite(game.clan, return_string=True)
  game.clan.create_clan()
  if dawn:
    founder=Cat.all_cats[leader]
    game.clan.all_clans.clear()
    clangensim_data["dawn"]={"day":0,"founder":leader,"background":background,"research":{}}
    game.clan.leader_lives=1
    if game.clan.freshkill_pile:
      _dawn_sync_pile(game.clan.freshkill_pile,[])
      game.clan.freshkill_pile.add_freshkill(3)
    founder.name.suffix=""
    founder.name.specsuffix_hidden=True
  # Survival edition defaults; existing saves keep their player settings.
  game.clan.clan_settings.update({
    "single parentage": True,
    "deputy": True,
    "showxp": True,
    "fading": False,
    "same sex adoption": False,
  })
  if generations:
    clangensim_data["generations"]=True
    game.clan.clan_settings.update({key:False for key in ("justice system","clan politics","mate formation","story arcs","social drama","career events","medical expansion","rival simulation","war captures","cross clan relationships","elite teams","cat autonomy")})
    game.clan.clan_settings.update({"single parentage":True,"medicine cat relationships":True,"difficulty easy":True,"difficulty hard":False})
  _initialize_closed_clan()
  #game.clan.starclan_cats.clear()
  game.cur_events_list.clear()
  game.herb_events_list.clear()
  Cat.grief_strings.clear()
  Cat.sort_cats()
  current_patrols.clear()
  if dawn:
    game.cur_events_list.append(Single_Event(f"{founder.name}, a {background}, dreams of StarClan asking them to found a new Clan.", "misc", [leader]))
    _dawn_life_ceremony(game.clan,founder)
    game.clan.leader_lives=1
    clangensim_data["dawn"]["lifeCeremony"]["lives"]=1

def get_cat(cat_id):
  cat = Cat.all_cats[cat_id]
  return to_js(cat_to_dict(cat), dict_converter=js.Object.fromEntries)

def _dawn_life_ceremony(clan,leader):
  state=clangensim_data["dawn"]
  lineage=state.setdefault("leaderLineage",[])
  for cid in [state.get("founder"),*list(clan.starclan_cats)]:
    c=Cat.all_cats.get(cid)
    if c and (cid==state.get("founder") or c.status=="leader") and cid not in lineage:lineage.append(cid)
  if leader.ID not in lineage:lineage.append(leader.ID)
  ids=[cid for cid in lineage if cid!=leader.ID and cid in clan.starclan_cats and cid in Cat.all_cats and Cat.all_cats[cid].dead and not Cat.all_cats[cid].df][:8]
  count=1+len(ids)
  if leader.ID==state.get("founder"):
    clan.leader_lives=1
    state["lifeCeremony"]={"leader":leader.ID,"text":None,"lives":1}
    return
  clan.leader_lives=count
  if ids:
    state["starNamingEstablished"]=True
    if not state.get("youngNamingEstablished"):
      state["youngNamingEstablished"]=True
      for c in Cat.all_cats.values():
        if _training_member(c) and c.status in ("newborn","kitten","apprentice","medicine cat apprentice","mediator apprentice"):
          c.name.specsuffix_hidden=False
      game.cur_events_list.append(Single_Event("Inspired by the first gifted life, the Clan establishes new names for its young: kits bear the suffix -kit, and apprentices bear -paw.",["ceremony"],[leader.ID]))
  if state.get("starNamingEstablished"):
    leader.name.specsuffix_hidden=False
  else:
    leader.name.specsuffix_hidden=True
  first_nine=count==9 and not state.get("nineLivesEstablished")
  if count==9:state["nineLivesEstablished"]=True
  if ids:
    line=f"{leader.name} dreams of the ancestors and receives {len(ids)} gifted "+("life" if len(ids)==1 else "lives")+f", bringing their total to {count} lives."
    line+=" Former leaders giving lives: "+", ".join(str(Cat.all_cats[cid].name) for cid in ids)+"."
  else:
    line=f"{leader.name} seeks guidance from the ancestors, but no deceased former leader is present to grant a life. They lead with their natural life."
  if ids and not state.get("starNamingAnnounced"):
    state["starNamingAnnounced"]=True
    line+=f" {leader.name} becomes the first leader to bear the star suffix, honoring the gift of the ancestors."
  if first_nine:line+=" For the first time, a leader carries nine lives. A new Clan tradition is born."
  state["lifeCeremony"]={"leader":leader.ID,"text":line,"lives":count}
  game.cur_events_list.append(Single_Event(line,["ceremony"],[leader.ID]+ids))

_dawn_original_new_leader=Clan.new_leader
def _dawn_new_leader(self,leader):
  if "dawn" in clangensim_data:
    state=clangensim_data["dawn"]
    previous=self.leader
    lineage=state.setdefault("leaderLineage",[])
    if previous and previous.ID not in lineage:lineage.append(previous.ID)
  result=_dawn_original_new_leader(self,leader)
  if leader and "dawn" in clangensim_data:_dawn_life_ceremony(self,leader)
  return result
Clan.new_leader=_dawn_new_leader

def get_leader_ceremony():
  if "dawn" in clangensim_data:
    rec=clangensim_data["dawn"].get("lifeCeremony")
    if rec and game.clan.leader and rec["leader"]==game.clan.leader.ID:return rec["text"]
    return None
  if game.clan.leader:
    return History.get_lead_ceremony(game.clan.leader)
  return None

def get_random_cat_name(cat_id):
  cat = Cat.all_cats[cat_id]
  n = Name(
    prefix=None,
    suffix=None,
    biome=game.clan.biome,
    cat=cat,
  )
  name_obj = {
    "prefix": n.prefix,
    "suffix": n.suffix,
    "display": str(n),
    "specSuffixHidden": False
  }
  return to_js(name_obj, dict_converter=js.Object.fromEntries)

def edit_cat(cat_id, editObj):
  edit = editObj.to_py()
  cat = Cat.all_cats[cat_id]
  requested_role=edit.get("status") or cat.status
  if requested_role not in ("nursery apprentice","newborn","kitten","apprentice","warrior","medicine cat apprentice","medicine cat","mediator apprentice","mediator","elder","leader","deputy","queen","loner","rogue","kittypet","former Clancat"):
    raise ValueError("Invalid cat rank; select a valid role.")
  edit["status"]=requested_role
  if requested_role=="nursery apprentice":
    if not _training_member(cat) or cat.status not in ("apprentice","medicine cat apprentice","mediator apprentice"):
      raise ValueError("Only Clan apprentices can choose nursery training.")
    edit["status"]="apprentice"
    _parenthood_record(cat)["career"]="nursery apprentice"
  elif requested_role=="queen":
    if not _training_member(cat) or cat.moons<12 or cat.status not in ("warrior","elder","mediator"):
      raise ValueError("Only eligible adult Clan members can become nursery caretakers.")
    edit["status"]="warrior"
    parent=_parenthood_record(cat)
    parent["career"]="permanent queen" if cat.gender=="female" else "nursery caretaker"
    parent["training"]=0
  elif _parenthood_record(cat)["career"] in ("nursery apprentice","training","permanent queen","nursery caretaker"):
    _parenthood_record(cat)["career"]=None
    _parenthood_record(cat)["training"]=0
  if cat.status != edit["status"]:
    if edit["status"] == "leader":
      # if they're deputy, remove them from deputy
      if game.clan.deputy and cat.ID == game.clan.deputy.ID:
        game.clan.deputy = None
      # demote current leader if alie
      if game.clan.leader and not game.clan.leader.dead:
        game.clan.leader.status_change("warrior", resort=True)
      game.clan.new_leader(cat)
      Cat.sort_cats()
    elif edit["status"] == "deputy":
      # demote current deputy if alive
      if game.clan.deputy and not game.clan.deputy.dead:
        game.clan.deputy.status_change("warrior")
      game.clan.deputy = cat
      cat.status_change("deputy", resort=True)
    else:
      cat.status_change(edit["status"], resort=True)

  if "prefix" in edit and edit["prefix"] != cat.name.prefix:
    cat.name.prefix = edit["prefix"]

  if "suffix" in edit and edit["suffix"] != cat.name.suffix:
    cat.name.suffix = edit["suffix"]

  if "hideSpecialSuffix" in edit:
    cat.name.specsuffix_hidden = edit["hideSpecialSuffix"]

  _unique_clan_names()

  if "mentor" in edit:
    clangensim_data.setdefault("manual_mentors_v1",{}).pop(cat.ID,None)
    new_mentor = Cat.fetch_cat(edit["mentor"])
    old_mentor = Cat.fetch_cat(cat.mentor)
    if old_mentor:
      if cat.ID in old_mentor.apprentice:
        old_mentor.apprentice.remove(cat.ID)
      if cat.moons > 6 and cat.ID not in old_mentor.former_apprentices:
        old_mentor.former_apprentices.append(cat.ID)
    if new_mentor:
      cat.patrol_with_mentor = 0
      cat.mentor = new_mentor.ID
      clangensim_data.setdefault("manual_mentors_v1",{})[cat.ID]=new_mentor.ID
      if cat.ID not in new_mentor.apprentice:
        new_mentor.apprentice.append(cat.ID)
      if cat.ID in new_mentor.former_apprentices:
        new_mentor.former_apprentices.remove(cat.ID)
    else:
      cat.mentor = None

  if "mates" in edit:
    for mateID in edit["mates"]:
      if mateID not in cat.mate:
        cat.set_mate(Cat.fetch_cat(mateID))
        _survival_record_origin(cat, Cat.fetch_cat(mateID), "player choice")

    cat_mates = cat.mate.copy()
    for mateID in cat_mates:
      if mateID not in edit["mates"]:
        cat.unset_mate(Cat.fetch_cat(mateID))

  if "adoptiveParents" in edit:
    for parentID in edit["adoptiveParents"]:
      if parentID not in cat.adoptive_parents:
        cat.adoptive_parents.append(parentID)
        cat.create_inheritance_new_cat()

    adoptive_parents = cat.adoptive_parents.copy()
    for parentID in adoptive_parents:
      if parentID not in edit["adoptiveParents"] and parentID in cat.adoptive_parents:
        while parentID in cat.adoptive_parents: # if there are any dupes
          cat.adoptive_parents.remove(parentID)
        cat.create_inheritance_new_cat()
        Cat.fetch_cat(parentID).create_inheritance_new_cat()

  if "toggles" in edit:
    toggles = edit["toggles"]

    cat.no_kits = toggles["preventKits"]
    cat.no_retire = toggles["preventRetire"]
    cat.no_mates = toggles["preventMates"]

  if "gender" in edit:
    cat.genderalign = edit["gender"]

  if "pronouns" in edit:
    pronounStr = edit["pronouns"]
    if pronounStr == "they/them":
      cat.pronouns = [Cat.default_pronouns[0]]
    elif pronounStr == "she/her":
      cat.pronouns = [Cat.default_pronouns[1]]
    elif pronounStr == "he/him":
      cat.pronouns = [Cat.default_pronouns[2]]

  if "afterlife" in edit:
    afterlife = edit["afterlife"]
    if afterlife == "starclan":
      cat.df = False
      cat.outside = False
      game.clan.add_to_starclan(cat)
    elif afterlife == "dark forest":
      cat.df = True
      cat.outside = False
      game.clan.add_to_darkforest(cat)
    elif afterlife == "unknown residence":
      cat.df = False
      cat.outside = True
      game.clan.add_to_unknown(cat)

  if "notes" in edit:
    clanname = game.clan.name
    notes = edit["notes"]
    if not notes:
      return

    notes_directory = get_save_dir() + '/' + clanname + '/notes'
    notes_file_path = notes_directory + '/' + cat_id + '_notes.json'

    if not os.path.exists(notes_directory):
      os.makedirs(notes_directory)

    new_notes = {str(cat_id): notes}

    with open(notes_file_path, "w", encoding="utf8") as f:
      json.dump(new_notes, f)

  _end_patrol_containing(cat_id)

def get_cat_notes(cat_id):
  clanname = game.clan.name
  notes_directory = get_save_dir() + '/' + clanname + '/notes'
  notes_file_path = notes_directory + '/' + cat_id + '_notes.json'

  try:
    with open(notes_file_path, "r", encoding="utf8") as f:
      output = json.load(f)
    return output[cat_id]
  except (FileNotFoundError, KeyError):
    return None

def destroy_accessory(cat_id):
  cat = Cat.all_cats[cat_id]
  cat.pelt.accessory = None
  _end_patrol_containing(cat_id)

def exile_cat(cat_id):
  cat = Cat.all_cats[cat_id]
  cat.exile()
  _end_patrol_containing(cat_id)

def kill_cat(cat_id, history, take_nine_lives):
  cat = Cat.all_cats[cat_id]
  if (cat.status == "leader"):
    if take_nine_lives:
      game.clan.leader_lives = 0
    else:
      game.clan.leader_lives -= 1

    history = "{VERB/m_c/were/was} " + history
  else:
    history = "This cat {VERB/m_c/were/was} " + history
  cat.die()
  History.add_death(cat, history)
  _end_patrol_containing(cat_id)

def get_cats():
  _repair_admitted_members()
  _repair_outsider_afterlife()
  _unique_clan_names()
  Cat.sort_cats()
  cats = []
  for cat in Cat.all_cats_list:
    cats.append(cat_to_dict(cat))
  return to_js(cats, dict_converter=js.Object.fromEntries)

def get_potential_mates(cat_id):
  valid_mates = []

  single_only = False
  have_kits_only = False

  cat = Cat.all_cats[cat_id]

  valid_mates = [cat_to_dict(i, 0) for i in Cat.all_cats_list if
                  not i.faded
                  and cat.is_potential_mate(
                      i, for_love_interest=False,
                      age_restriction=False, ignore_no_mates=True)
                  and i.outside == cat.outside
                  and (not single_only or not i.mate)
                  and (not have_kits_only 
                      or game.clan.clan_settings["same sex birth"]
                      or i.gender != cat.gender)]

  return to_js(valid_mates, dict_converter=js.Object.fromEntries)

def get_potentional_adoptive_parents(cat_id):
    cat = Cat.all_cats[cat_id]
    def not_related_to_mate(possible_parent) -> bool:
      if len(cat.mate) > 0:
        for mate_id in cat.mate:
          mate = Cat.fetch_cat(mate_id)
          mate_relatives = mate.get_relatives()
          if possible_parent.ID in mate_relatives:
            return False
      return True

    valid_parents = [cat_to_dict(inter_cat, 0) for inter_cat in Cat.all_cats_list if
                      not (inter_cat.dead or inter_cat.outside or inter_cat.exiled) and  # Adoptive parents cant be dead or outside
                      inter_cat.ID != cat.ID and # Can't be your own adoptive parent
                      inter_cat.moons - cat.moons >= 14 and # Adoptive parent must be at least 14 moons older. -> own child can't adopt you
                      inter_cat.ID not in cat.mate and # Can't set your mate your adoptive parent. 
                      inter_cat.ID not in cat.get_parents() and # Adoptive parents can't already be their parent
                      not_related_to_mate(inter_cat) #and # quick fix TODO: change / remove later
                      #(not self.mates_current_parents or self.is_parent_mate(cat, inter_cat)) and #Toggle for only mates of current parents
                      #(not self.unrelated_only or inter_cat.ID not in cat.get_relatives()) #Toggle for only not-closely-related. 
                    ]
    return to_js(valid_parents, dict_converter=js.Object.fromEntries)


_TRAINING_LESSONS={
 "apprentice":{"Hunting lessons":("hunting","stealth"),"Combat lessons":("combat","agility"),"Tracking lessons":("tracking",)},
 "medicine cat apprentice":{"Herb identification":("herbs","tracking"),"Medical treatment":("healing","herbs")},
 "mediator apprentice":{"Conflict resolution":("diplomacy","teaching"),"Teaching practice":("teaching","diplomacy")}
}
_TRAINING_MENTORS={"apprentice":("warrior","leader","deputy"),"medicine cat apprentice":("medicine cat",),"mediator apprentice":("mediator",)}
_TRAINING_PROMOTION={"apprentice":"warrior","medicine cat apprentice":"medicine cat","mediator apprentice":"mediator"}
def _training_turn():
  turn=clangensim_data.get("training_turn_v1")
  day=clangensim_data.get("dawn",{}).get("day")
  if not turn or turn.get("moon")!=game.clan.age or turn.get("day")!=day:
    turn={"moon":game.clan.age,"day":day,"used":[]}
    clangensim_data["training_turn_v1"]=turn
  return turn
def _training_used(cid):
  return cid in _training_turn()["used"]
def _training_spend(cats):
  if "dawn" in clangensim_data:
    if any(_dawn_energy(c)["energy"]<20 for c in cats):raise ValueError("Not enough energy for this duty.")
    for c in cats:
      rec=_dawn_energy(c);rec["energy"]-=20;rec["used"]["other"]=rec["used"].get("other",0)+1
  used=_training_turn()["used"]
  for c in cats:
    if c.ID not in used:used.append(c.ID)
    if c.ID not in game.patrolled:game.patrolled.append(c.ID)
def _training_member(c):
  return _survival_active(c) and c.ID in game.clan.clan_cats
def _training_busy(c):
  return c.ID in game.patrolled or _training_used(c.ID) or any(c.ID==p.ID for patrol in current_patrols.values() for p in patrol.patrol_cats)
def _mentor_record(c):
  return clangensim_data.setdefault("mentorship_v1",{}).setdefault(c.ID,{"blocked":False,"sessions":0,"successful":0,"reassigned":0,"history":[]})
def _mentor_allowed(c):
  return c is not None and _training_member(c) and not _mentor_record(c)["blocked"] and "mentor restriction" not in _justice_restrictions(c)
def get_mentorship():
  mentors=[]
  for c in Cat.all_cats.values():
    if not _training_member(c) or not any(c.status in roles for roles in _TRAINING_MENTORS.values()):continue
    r=_mentor_record(c)
    mentors.append(dict(r,id=c.ID,name=str(c.name),role=c.status,skill=_special_skill_record(c)["points"]["teaching"],eligible=_mentor_allowed(c) and not _queen_duty(c),graduates=sum(a.status not in _TRAINING_MENTORS for a in Cat.all_cats.values() if a.ID in c.former_apprentices)))
  return to_js(mentors,dict_converter=js.Object.fromEntries)
def set_mentor_blacklist(cid,blocked):
  c=Cat.all_cats[cid]
  if not _training_member(c):raise ValueError("Not a Clan member")
  r=_mentor_record(c);r["blocked"]=bool(blocked)
  r["history"].append({"moon":game.clan.age,"text":"Mentorship blacklisted" if blocked else "Mentorship reinstated"})
  if blocked:
    for apprentice in list(Cat.all_cats.values()):
      if apprentice.mentor==c.ID:apprentice.update_mentor()
  return str(c.name)+" mentorship restriction updated."
def _set_persistent_mentor(c,m):
  old=Cat.all_cats.get(c.mentor)
  if old and old.ID!=m.ID:
    c._Cat__remove_mentor()
  if c.mentor!=m.ID:
    c._Cat__add_mentor(m.ID)
  if c.ID not in m.apprentice:m.apprentice.append(c.ID)
  clangensim_data.setdefault("manual_mentors_v1",{})[c.ID]=m.ID

def _restore_manual_mentors():
  records=clangensim_data.get("manual_mentors_v1",{})
  for cid,mid in list(records.items()):
    c=Cat.all_cats.get(cid);m=Cat.all_cats.get(mid)
    if not _training_member(c) or not _mentor_allowed(m) or m.status not in _TRAINING_MENTORS.get(c.status,()):
      records.pop(cid,None)
      continue
    _set_persistent_mentor(c,m)

def assign_training_mentor(cid,mid):
  c=Cat.all_cats[cid];m=Cat.all_cats[mid]
  if not _training_member(c):raise ValueError("The apprentice is not an active Clan member.")
  if not _mentor_allowed(m):raise ValueError("This mentor is not an active Clan member or has a mentorship restriction.")
  if m.status not in _TRAINING_MENTORS.get(c.status,()):raise ValueError("The mentor must have the appropriate role for this apprentice.")
  if _queen_duty(m):raise ValueError("This cat is currently on nursery duty.")
  old=Cat.all_cats.get(c.mentor)
  if old and old.ID!=mid:
    r=_mentor_record(old);r["reassigned"]+=1;r["history"].append({"moon":game.clan.age,"text":str(c.name)+" reassigned by player"})
  _set_persistent_mentor(c,m)
  if c.mentor!=mid:raise ValueError("The engine rejected this mentor assignment. Check the cat’s role and availability.")
  return str(c.name)+" assigned to "+str(m.name)
# Player approval is required before a permanent mentor is assigned.
_native_update_mentor=Cat.update_mentor
def _manual_update_mentor(self,new_mentor=None):
  if self.dead or self.outside or self.exiled or self.status not in ("apprentice","medicine cat apprentice","mediator apprentice"):
    return _native_update_mentor(self,new_mentor)
  if new_mentor:
    m=Cat.all_cats.get(new_mentor)
    if _mentor_allowed(m) and m.status in _TRAINING_MENTORS.get(self.status,()):
      _set_persistent_mentor(self,m)
    return
  saved=Cat.all_cats.get(clangensim_data.get("manual_mentors_v1",{}).get(self.ID))
  if _mentor_allowed(saved) and saved.status in _TRAINING_MENTORS.get(self.status,()):
    _set_persistent_mentor(self,saved)
    return
  current=Cat.all_cats.get(self.mentor)
  if _mentor_allowed(current) and current.status in _TRAINING_MENTORS.get(self.status,()):
    _set_persistent_mentor(self,current)
    return
  if self.mentor:self._Cat__remove_mentor()
Cat.update_mentor=_manual_update_mentor

def _training_mentor(cat):
  mentor=Cat.all_cats.get(cat.mentor)
  return mentor if _mentor_allowed(mentor) and mentor.status in _TRAINING_MENTORS.get(cat.status,()) else None
def _training_skills_met(cat):
  req=_DEV_ASSESSMENTS.get(cat.status)
  if not req:return False
  points=_special_skill_record(cat)["points"]
  # Standard targets end classroom training, even before assessment age.
  return all(points[s]>=n for s,n in req.items())

def _training_needed_lessons(cat):
  if cat.status not in _TRAINING_LESSONS:return []
  points=_special_skill_record(cat)["points"]
  req=_DEV_ASSESSMENTS[cat.status]
  return [lesson for lesson,skills in _TRAINING_LESSONS[cat.status].items()
          if any(s in req and points[s]<req[s] for s in skills)]

def _training_available(cat):
  mentor=_training_mentor(cat)
  if not _training_member(cat):return "Not a living Clan member"
  if _training_pass(cat) or _training_skills_met(cat):return "Core lessons complete; ready for field experience"
  if not mentor:return "No eligible assigned mentor"
  if _queen_duty(mentor):return "Mentor is on nursery duty"
  if _recovery_blocks_learning(cat) or _recovery_blocks_learning(mentor):return "Apprentice or mentor is unwell"
  if "mentor restriction" in _justice_restrictions(mentor):return "Mentor temporarily restricted"
  if _training_busy(cat):return "Apprentice has used their lesson allowance"
  taught=_training_turn().get("teaching_pairs",{}).get(mentor.ID,[])
  if _training_busy(mentor) and (not taught or cat.ID in taught or cat.mentor!=mentor.ID or any(mentor.ID==p.ID for patrol in current_patrols.values() for p in patrol.patrol_cats)):return "Mentor has used their duty allowance"
  if "dawn" in clangensim_data and any(_dawn_energy(c)["energy"]<20 for c in (cat,mentor)):return "Not enough energy for a lesson"
  return ""
def _training_history(cat):
  rec=_development_record(cat)
  return rec.setdefault("formalAssessments",[])
def _training_pass(cat):
  return any(a.get("role")==cat.status and a.get("passed") and a.get("moon",-1)>=_development_record(cat).get("retraining",{}).get("started",-1) for a in _training_history(cat))
def _training_review(cat):
  return cat.moons>=16 and not _development_record(cat).get("retraining")
def _training_assessor(cat):
  mentor=_training_mentor(cat)
  if mentor and not mentor.not_working() and not _queen_duty(mentor):return mentor
  candidates=[c for c in Cat.all_cats.values() if c.ID!=cat.ID and _training_member(c) and not c.not_working() and _mentor_allowed(c) and not _queen_duty(c)]
  specialists=[c for c in candidates if c.status in _TRAINING_MENTORS[cat.status]]
  if specialists:return max(specialists,key=lambda c:_special_skill_record(c)["points"]["teaching"])
  # Independent apprentices may demonstrate their own role skills under supervision.
  # This is an assessment only, not a permanent mentor assignment.
  for role in ("leader","deputy","warrior"):
    eligible=[c for c in candidates if c.status==role and c.moons>=12 and (role!="warrior" or c.moons>=24)]
    if eligible:return max(eligible,key=lambda c:_special_skill_record(c)["points"]["teaching"])
  return None

def _training_assessment_reason(cat):
  if not _training_member(cat) or cat.status not in _TRAINING_LESSONS:return "Not an eligible apprentice"
  retrain=_development_record(cat).get("retraining")
  if retrain:
    if retrain["healthyMoons"]<3:return "Retraining requires three healthy training moons"
    if not _training_skills_met(cat):return "New role skill requirements not met"
  if clangensim_data.get("generations"):
    if not _training_pass(cat) and not _early_graduation_eligible(cat):return f"Training duration: {_generations_training_elapsed(cat)}/{_generations_training_target(cat)} moons"
    if not _training_skills_met(cat):return "Skill requirements not met"
  elif cat.moons<8:return "Minimum age is 8 moons"
  if not clangensim_data.get("generations") and cat.moons<12 and not _training_pass(cat):
    points=_special_skill_record(cat)["points"]
    req=_DEV_ASSESSMENTS[cat.status]
    if not _early_graduation_eligible(cat):return "Standard assessment begins at 12 moons; early graduation requires exceptional learning aptitude"
    if not all(points[s]>=n*_assessment_multiplier(cat) for s,n in req.items()):return "Early assessment requires advanced skills"
  if _training_pass(cat):return "Passed; awaiting ceremony"
  if any(a["moon"]==game.clan.age for a in _training_history(cat)):return "Assessment already attempted this moon"
  if cat.not_working():return "Apprentice is unwell"
  if not _training_assessor(cat):return "No healthy assessor available"
  if not _training_review(cat):
    if cat.experience_level in ("untrained","trainee") and cat.moons<15:return "Needs more experience"
    if not _dev_assessment(cat)["ready"]:return "Skill requirements not met"
  return ""
def _training_run(cat,lesson):
  if cat.status not in _TRAINING_LESSONS or lesson not in _TRAINING_LESSONS[cat.status]:raise ValueError("Invalid lesson for this role")
  reason=_training_available(cat)
  if reason:raise ValueError(reason)
  if lesson not in _training_needed_lessons(cat):raise ValueError("This lesson no longer covers an unmet core skill")
  mentor=_training_mentor(cat)
  rec=_development_record(cat)
  rel=cat.relationships.get(mentor.ID)
  chance=_survival_learning(cat)[2]+(_special_skill_record(mentor)["points"]["teaching"]-30)/200
  chance+=(rec["emotions"]["confidence"]-50)/250-rec["emotions"]["stress"]/350
  if rel:chance+=(rel.trust-rel.dislike)/300
  chance=max(.15,min(.95,chance))
  roll=random.random()
  outcome="exceptional" if roll<chance*.15 else "successful" if roll<chance else "difficult"
  factor={"exceptional":1.5,"successful":1,"difficult":.65}[outcome]
  gains=[]
  for i,skill in enumerate(_TRAINING_LESSONS[cat.status][lesson]):
    gain=_special_skill_gain(cat,skill,(5 if i==0 else 3)*factor*_dawn_action_scale(),mentor)
    if gain:gains.append(f"+{gain:g} {skill}")
  record=_mentor_record(mentor);record["sessions"]+=1;record["successful"]+=int(outcome!="difficult")
  teaching=_special_skill_gain(mentor,"teaching",2*factor*_dawn_action_scale())
  before=cat.experience
  cat.experience+=max(0 if "dawn" in clangensim_data else 1,round(4*factor*_survival_learning(cat)[1]*_dawn_action_scale()))
  gained=cat.experience-before
  _training_spend([cat,mentor])
  _training_turn().setdefault("teaching_pairs",{}).setdefault(mentor.ID,[]).append(cat.ID)
  _dev_emotion(rec,confidence=4 if outcome!="difficult" else -2,stress=-2 if outcome!="difficult" else 3)
  details=", ".join(gains+[f"+{gained:g} experience",f"mentor +{teaching:g} teaching"])
  msg=f"{cat.name} completes {lesson.lower()} with {mentor.name}: {outcome} session ({details})."
  _dev_memory(cat,msg,"positive" if outcome!="difficult" else "neutral")
  game.cur_events_list.append(Single_Event(msg,"misc",[cat.ID,mentor.ID]))
  return msg
def train_apprentice(cid,lesson):
  return _training_run(Cat.all_cats[cid],lesson)
def train_all_apprentices():
  results=[]
  for cat in sorted(Cat.all_cats.values(),key=lambda c:(-c.moons,c.ID)):
    if cat.status not in _TRAINING_LESSONS or _training_available(cat):continue
    points=_special_skill_record(cat)["points"]
    req=_DEV_ASSESSMENTS[cat.status]
    lessons=_TRAINING_LESSONS[cat.status]
    lesson=max(_training_needed_lessons(cat),key=lambda l:sum(max(0,req.get(s,0)-points[s]) for s in lessons[l]))
    results.append(_training_run(cat,lesson))
  return to_js(results)
def assess_apprentice(cid):
  cat=Cat.all_cats[cid]
  reason=_training_assessment_reason(cat)
  if reason:raise ValueError(reason)
  rec=_development_record(cat)
  mentor=_training_assessor(cat)
  if mentor is None:raise ValueError("No healthy assessor available")
  review=_training_review(cat)
  points=_special_skill_record(cat)["points"]
  req=_DEV_ASSESSMENTS[cat.status]
  margin=sum(points[s]-n for s,n in req.items())/len(req)
  e=rec["emotions"]
  # A prepared average apprentice should usually pass on the first try.
  age_bonus=max(-.30,min(.10,(cat.moons-12)*.12))
  retries=sum(1 for a in _training_history(cat) if a.get("role")==cat.status and not a.get("passed"))
  chance=max(.35,min(.98,.92+age_bonus+min(.06,retries*.02)+margin/300+(e["confidence"]-50)/500-e["stress"]/800))
  roll=random.random()
  # Age-limit review is a formal supported assessment, not automatic graduation.
  result="supported pass" if review else "exceptional pass" if roll<chance*.12 else "pass" if roll<chance*.8 else "barely passed" if roll<chance else "failed"
  passed=result!="failed"
  item={"moon":game.clan.age,"age":cat.moons,"role":cat.status,"result":result,"passed":passed,"assessor":str(mentor.name)}
  _training_history(cat).append(item)
  rec["assessment"]={"moon":game.clan.age,"result":result}
  _dev_emotion(rec,confidence=8 if passed else -4,stress=-4 if passed else 6)
  if result=="exceptional pass":_survival_rep_add(cat,"helpful")
  msg=f"{cat.name} receives a {result} in their promotion assessment with {mentor.name}."
  _dev_memory(cat,msg,"positive" if passed else "negative")
  game.cur_events_list.append(Single_Event(msg,"ceremony",[cat.ID,mentor.ID]))
  # Eligible apprentices can graduate immediately, including at exactly 8 moons.
  if passed:
    events_class.load_ceremonies()
    events_class.ceremony(cat,_TRAINING_PROMOTION[cat.status],"early" if cat.moons<12 else "prepared")
    if cat.status not in _TRAINING_LESSONS:msg+=f" Now {cat.name}, officially promoted."
    else:msg+=" Awaiting ceremony."
  return msg
def get_training():
  rows=[]
  history=[]
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    rec=_development_record(c)
    for a in rec.get("formalAssessments",[]):history.append(dict(a,catID=c.ID,catName=str(c.name)))
    if c.status not in _TRAINING_LESSONS:continue
    mentor=_training_mentor(c)
    info=_dev_assessment(c)
    rows.append({"id":c.ID,"name":str(c.name),"role":c.status,"age":c.moons,"learning":_survival_learning(c)[0],"mentor":str(mentor.name) if mentor else None,"mentorID":mentor.ID if mentor else None,"requirements":[dict(s,required=_DEV_ASSESSMENTS[c.status][s["name"]]) for s in info["requirements"]],"skillsMet":_training_skills_met(c),"experience":c.experience_level,"experienceReady":c.moons>=15 or c.experience_level not in ("untrained","trainee"),"lessons":_training_needed_lessons(c),"trainingReason":_training_available(c),"assessmentReason":_training_assessment_reason(c),"passed":_training_pass(c),"review":_training_review(c),"history":rec.get("formalAssessments",[])})
  return to_js({"rows":rows,"history":sorted(history,key=lambda x:x["moon"],reverse=True)},dict_converter=js.Object.fromEntries)

def _warrior_disqualified(cat):
  return "paralyzed" in cat.permanent_condition

def _is_patrollable(the_cat):
  if _warrior_disqualified(the_cat):return False
  return _survival_active(the_cat) and the_cat.ID in game.clan.clan_cats and _development_record(the_cat).get("restUntil",-1)<=_autonomy_clock() and (_dawn_patrol_available(the_cat) if "dawn" in clangensim_data else not _training_busy(the_cat)) and not _queen_duty(the_cat) and the_cat.status not in [
          'newborn', 'elder', 'kitten', 'mediator', 'mediator apprentice'
      ] and not the_cat.outside and not _recovery_blocks_learning(the_cat)

def _end_patrol_containing(cat_id):
  for key, patrol in current_patrols.items():
    for cat in patrol.patrol_cats:
      if cat.ID == cat_id:
        if not getattr(patrol,"dawn_solo",False):patrol.proceed_patrol("decline")
        del current_patrols[key]
        return

def cancel_pending_patrols():
  current_patrols.clear()

# Temporary supervision is scoped to the patrol, never the family/mentor record.
def _patrol_mentor_score(cat, apprentice):
  skills=("herbs","healing","tracking") if apprentice.status=="medicine cat apprentice" else ("hunting","combat","tracking","stealth","agility","endurance")
  points=_special_skill_record(cat)["points"]
  return sum(points[s] for s in skills)/len(skills)*.7+points["teaching"]*.3

def _patrol_substitute(apprentice,excluded=()):
  if apprentice.status not in ("apprentice","medicine cat apprentice"):return None
  mentor=_training_mentor(apprentice)
  if mentor is not None and _is_patrollable(mentor) and "mentor restriction" not in _justice_restrictions(mentor):return None
  candidates=[c for c in Cat.all_cats.values()
    if c.ID not in excluded and c.status in _TRAINING_MENTORS[apprentice.status]
    and c.ID!=apprentice.ID and (mentor is None or c.ID!=mentor.ID) and _mentor_allowed(c) and _is_patrollable(c) and "mentor restriction" not in _justice_restrictions(c)]
  return max(candidates,key=lambda c:(not any(a.mentor==c.ID and _training_member(a) and a.status in _TRAINING_MENTORS for a in Cat.all_cats.values()),_patrol_mentor_score(c,apprentice),c.experience,c.moons,c.ID),default=None)

def get_patrollable_cats():
  _repair_admitted_members()
  cats = []
  for the_cat in Cat.all_cats_list:
    if _is_patrollable(the_cat):
      data=cat_to_dict(the_cat)
      mentor=_training_mentor(the_cat)
      if the_cat.status in ("apprentice","medicine cat apprentice") and (mentor is None or not _is_patrollable(mentor) or "mentor restriction" in _justice_restrictions(mentor)):
        data["mentorUnwell"]=True
        candidates=[]
        excluded=set()
        while True:
          substitute=_patrol_substitute(the_cat,excluded)
          if substitute is None:break
          excluded.add(substitute.ID)
          candidates.append(substitute.ID)
        data["patrolSubstitutes"]=candidates
      cats.append(data)
  return to_js(cats, dict_converter=js.Object.fromEntries)

def _mediator_work(c):
  records=clangensim_data.setdefault("mediator_work_v1",{})
  row=records.setdefault(c.ID,{"moon":game.clan.age,"used":0,"burnout":0,"history":[],"rest":False})
  if row["moon"]!=game.clan.age:
    row["burnout"]=max(0,row["burnout"]-(18 if row.get("rest") or row["used"]==0 else 7))
    row.update(moon=game.clan.age,used=0,rest=False)
  return row

def _mediator_capacity(c):
  row=_mediator_work(c)
  base={"untrained":3,"trainee":3,"prepared":3,"proficient":4,"expert":6,"master":7}.get(c.experience_level,3)
  if c.status=="mediator apprentice":base=1 if base<4 else 2
  return max(1,base-int(row["burnout"]>=45)-int(row["burnout"]>=75))

def _mediator_spend(c,cost,description):
  row=_mediator_work(c)
  if not _can_mediate(c) or row["used"]+cost>_mediator_capacity(c):raise ValueError("Not enough mediator capacity.")
  _training_spend([c])
  row["used"]+=cost
  row["burnout"]=min(100,row["burnout"]+cost*(9 if row["used"]>=_mediator_capacity(c) else 4))
  row["history"].append({"moon":game.clan.age,"text":description,"cost":cost})
  row["history"]=row["history"][-40:]
  if row["burnout"]>=75:
    _dev_emotion(_development_record(c),stress=5)
    if not row.get("warned")==game.clan.age:
      row["warned"]=game.clan.age
      game.cur_events_list.append(Single_Event(f"{c.name} feels emotionally exhausted and needs time away from counseling.",["misc"],[c.ID]))

def get_mediator_workloads():
  return to_js([dict(_mediator_work(c),id=c.ID,capacity=_mediator_capacity(c),available=_can_mediate(c)) for c in Cat.all_cats.values() if _training_member(c) and c.status in ("mediator","mediator apprentice")],dict_converter=js.Object.fromEntries)

def set_mediator_rest(cid,rest):
  c=Cat.all_cats.get(cid)
  if c is None or not _training_member(c) or c.status not in ("mediator","mediator apprentice"):raise ValueError("Invalid mediator.")
  _mediator_work(c)["rest"]=bool(rest)
  return "Rest preference updated."

def _mediator_autonomy():
  # Requests are processed once per moon, prioritizing existing care cases.
  if "dawn" in clangensim_data:return
  if not clangensim_data.get("mediator_auto_v1",False):return
  def choose(ids,cost,specialty):
    options=[m for m in Cat.all_cats.values() if m.ID not in ids and m.status=="mediator" and _can_mediate(m) and _mediator_work(m)["used"]+cost<=_mediator_capacity(m) and _mediator_work(m)["burnout"]<60]
    return max(options,key=lambda m:(10 if _career_specialty(m)==specialty else 0)+sum((Cat.all_cats[cid].relationships[m.ID].trust if m.ID in Cat.all_cats[cid].relationships else 0) for cid in ids)/len(ids)-10*_mediator_work(m)["used"],default=None)
  for c in list(Cat.all_cats.values()):
    if not _training_member(c):continue
    for index,row in enumerate(_therapy_cases(c)):
      if row["requested"] and row["recovery"]<100 and row["lastSession"]!=game.clan.age:
        m=choose([c.ID],1,"therapist")
        if m:therapy_session(m.ID,c.ID,index,{"Severe grief":"Grief counseling","Traumatic stress":"Trauma support","Low self-esteem":"Confidence building"}.get(row["kind"],"Supportive listening"))
  for row in list(_family_cases().values()):
    if row["status"]=="ongoing" and row["requested"] and row["lastSession"]!=game.clan.age:
      m=choose(row["members"],2,"family therapist")
      if m:
        try:family_session(m.ID,row["members"],row["focus"])
        except ValueError:continue

def get_mediator_auto():
  return bool(clangensim_data.get("mediator_auto_v1",False))

def set_mediator_auto(enabled):
  clangensim_data["mediator_auto_v1"]=bool(enabled)

def _can_mediate(the_cat):
  return _survival_active(the_cat) and the_cat.ID in game.clan.clan_cats and (not _training_busy(the_cat) or (_mediator_work(the_cat)["used"]>0 and not any(the_cat.ID==p.ID for patrol in current_patrols.values() for p in patrol.patrol_cats))) and not _mediator_work(the_cat)["rest"] and _mediator_work(the_cat)["used"]<_mediator_capacity(the_cat) and ("dawn" not in clangensim_data or _dawn_energy(the_cat)["energy"]>=20) and the_cat.status in [
            'mediator', 'mediator apprentice'
          ] and not the_cat.outside and not the_cat.not_working()

def _mediated_together(cat_id1, cat_id2):
  for pair in game.mediated + _training_turn().get("mediated",[]):
    if cat_id1 in pair and cat_id2 in pair:
      return True
  return False

def get_mediated_pairs():
  pairs={tuple(sorted(p)) for p in game.mediated + _training_turn().get("mediated",[]) if len(p)==2}
  return to_js([list(p) for p in sorted(pairs)])

# Directional history uses actual relationship logs, never invented past incidents.
def _bond_history(a,b):
  return clangensim_data.get("bond_history_v1",{}).get(a,{}).get(b,[])

def _bond_snapshot():
  return {(c.ID,bid): (len(rel.log), tuple(getattr(rel,k) for k in _EVENT_STATS)) for c in Cat.all_cats.values() if _training_member(c) for bid,rel in c.relationships.items()}

def _bond_capture(before):
  records=clangensim_data.setdefault("bond_history_v1",{})
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    for bid,rel in c.relationships.items():
      old=before.get((c.ID,bid))
      if old is None:continue
      logs=rel.log[old[0]:]
      if not logs:continue
      changes={k:getattr(rel,k)-v for k,v in zip(_EVENT_STATS,old[1]) if getattr(rel,k)!=v}
      negative=max(0,changes.get("dislike",0),changes.get("jealousy",0),-changes.get("trust",0))
      positive=max(0,changes.get("platonic_like",0),changes.get("trust",0),-changes.get("dislike",0))
      severity="serious" if negative>=20 else "moderate" if negative>=8 else "minor"
      rows=records.setdefault(c.ID,{}).setdefault(bid,[])
      rows.append({"moon":game.clan.age,"text":" | ".join(str(x) for x in logs[-4:]),"changes":changes,"severity":severity,"kind":"conflict" if negative>positive else "positive" if positive>negative else "mixed"})
      del rows[:-40]

def _bond_grudge(a,b):
  rows=_bond_history(a,b)
  for row in reversed(rows):
    if row["kind"]!="conflict":continue
    duration={"minor":3,"moderate":8,"serious":20}.get(row["severity"],3)
    if game.clan.age-row["moon"]<duration:return row
  return None

def _bond_reconcile():
  # A small number of autonomous attempts; actual outcomes become relationship logs.
  candidates=[]
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    for bid,rel in c.relationships.items():
      b=Cat.all_cats.get(bid)
      if b is None or not _training_member(b) or c.ID>=bid:continue
      reverse=b.relationships.get(c.ID)
      if reverse is None or max(rel.dislike,reverse.dislike)<35:continue
      if not (_bond_grudge(c.ID,bid) or _bond_grudge(bid,c.ID)):continue
      candidates.append((c,b))
  random.shuffle(candidates)
  for a,b in candidates[:3]:
    if random.random()>.25:continue
    if random.random()<.5:a,b=b,a
    if _survival_trait_label(a) in ("vengeful","cruel","bloodthirsty") and random.random()<.75:continue
    accepted=random.random() < (.2 if _survival_trait_label(b) in ("vengeful","cruel","bloodthirsty") else .65)
    message=f"{a.name} attempts to reconcile with {b.name}. "+(f"{b.name} accepts the gesture." if accepted else f"{b.name} is not ready to reconcile.")
    if accepted:
      _survival_role_event(b,a,message,{"dislike":-4,"trust":2})
      _survival_change_relation(a,b,{"dislike":-3})
      a.relationships[b.ID].log.append(message)
    else:
      game.cur_events_list.append(Single_Event(message,["relation"],[a.ID,b.ID]))
      a.relationships[b.ID].log.append(message)

def get_mediation_conflicts():
  # Read existing directional relationships only; do not create relationships
  # or treat absent relationships as distrust.
  living = {c.ID:c for c in Cat.all_cats_list if not c.dead and not c.outside and not c.exiled and c.ID in game.clan.clan_cats}
  pairs = set()
  for a in living.values():
    for bid in a.relationships:
      if bid in living and bid != a.ID:
        pairs.add(tuple(sorted((a.ID,bid))))
  def stats(rel):
    if rel is None:
      return None
    return {"dislike":rel.dislike,"jealousy":rel.jealousy,"trust":rel.trust,"comfort":rel.comfortable,"like":rel.platonic_like,"romance":rel.romantic_love,"family":bool(rel.family),"mates":bool(rel.mates)}
  def tension(s):
    if s is None: return 0
    # Low trust alone is not evidence of a dispute.
    if s["dislike"] < 20 and s["jealousy"] < 30: return 0
    return .60*s["dislike"]+.20*s["jealousy"]+.12*(100-s["trust"])+.08*(100-s["comfort"])
  result=[]
  for aid,bid in pairs:
    a,b=living[aid],living[bid]
    ab,ba=stats(a.relationships.get(bid)),stats(b.relationships.get(aid))
    scores=[tension(ab),tension(ba)]
    score=round(.75*max(scores)+.25*min(scores),1)
    if score<=0 and not _mediated_together(aid,bid) and not (ab and ba and (min(ab["like"],ba["like"])>=40 or min(ab["romance"],ba["romance"])>=20)): continue
    result.append({"a":aid,"b":bid,"ab":ab,"ba":ba,"score":score,"done":_mediated_together(aid,bid),"historyAB":_bond_history(aid,bid),"historyBA":_bond_history(bid,aid),"grudgeAB":_bond_grudge(aid,bid),"grudgeBA":_bond_grudge(bid,aid)})
  return to_js(sorted(result,key=lambda x:(-x["score"],x["a"],x["b"])),dict_converter=js.Object.fromEntries)

def get_possible_mediators():
  cats = []
  for the_cat in Cat.all_cats_list:
    if _can_mediate(the_cat):
      cats.append(cat_to_dict(the_cat))
  return to_js(cats, dict_converter=js.Object.fromEntries)

def get_possible_mediated():
  cats = []
  for the_cat in Cat.all_cats_list:
    if not _survival_active(the_cat) or the_cat.ID not in game.clan.clan_cats:
      continue
    cats.append(cat_to_dict(the_cat))
  return to_js(cats, dict_converter=js.Object.fromEntries)

def get_potential_mentors(apprentice_role):
  potential_mentors = []
  if apprentice_role=="nursery apprentice":apprentice_role="apprentice"

  for cat in Cat.all_cats_list:
    if _mentor_allowed(cat) and not _queen_duty(cat):
      if cat.status in ["warrior", "leader", "deputy"] and apprentice_role == "apprentice":
        potential_mentors.append(cat_to_dict(cat))
      elif cat.status == "medicine cat" and apprentice_role == "medicine cat apprentice":
        potential_mentors.append(cat_to_dict(cat))
      elif cat.status == "mediator" and apprentice_role == "mediator apprentice":
        potential_mentors.append(cat_to_dict(cat))
  return to_js(potential_mentors, dict_converter=js.Object.fromEntries)

# Directional relationship identities: computed from existing engine state.
# No relationship values or mate decisions are modified here.
def _survival_relationship_types(cat, rel):
  target = rel.cat_to
  tid = target.ID
  if not cat.inheritance:
    cat.create_inheritance_new_cat()
  if not target.inheritance:
    target.create_inheritance_new_cat()
  labels = []
  family = None
  if tid in cat.get_parents():
    family = "adoptive parent" if tid in cat.inheritance.get_adoptive_parents() else "parent"
  elif tid in cat.get_children():
    family = "adopted child" if cat.ID in target.inheritance.get_adoptive_parents() else "child"
  elif cat.is_sibling(target):
    family = "littermate" if cat.is_littermate(target) else "sibling"
  elif target.is_grandparent(cat):
    family = "grandparent"
  elif cat.is_grandparent(target):
    family = "grandkit"
  elif target.is_uncle_aunt(cat):
    family = "aunt / uncle"
  elif cat.is_uncle_aunt(target):
    family = "niece / nephew"
  elif cat.is_cousin(target):
    family = "cousin"
  elif rel.family or cat.is_related(target, False):
    family = "relative"
  if family:
    labels.append(family)
  if cat.mentor == tid:
    labels.append("mentor")
  elif tid in cat.apprentice:
    labels.append("apprentice")
  elif tid in cat.former_apprentices:
    labels.append("former apprentice")
  elif cat.ID in target.former_apprentices:
    labels.append("former mentor")

  love, like, dislike = rel.romantic_love, rel.platonic_like, rel.dislike
  admiration, comfort, jealousy, trust = rel.admiration, rel.comfortable, rel.jealousy, rel.trust
  reverse = target.relationships.get(cat.ID)
  other_love = reverse.romantic_love if reverse else 0
  mates = tid in cat.mate
  if mates:
    labels.append("mate")
    labels.append("origin: " + _survival_mate_origin(cat, target))
    if target.dead and not cat.dead:
      labels.append("late mate")
    elif love >= 85 and other_love >= 85 and trust >= 75 and reverse and reverse.trust >= 75 and dislike < 25 and reverse.dislike < 25:
      labels.append("soulmate")
    elif dislike >= 50 or (love < 25 and comfort < 25 and trust < 25):
      labels.append("strained mate bond")
    elif love >= 60 and other_love >= 60:
      labels.append("romantic bond")
    elif love < 30 and other_love < 30 and like >= 60 and reverse and reverse.platonic_like >= 60:
      labels.append("platonic bond")
    elif love >= 60:
      labels.append("strong romantic affection")
  elif not family and not cat.dead and not target.dead and cat.is_potential_mate(target, for_love_interest=True):
    if love >= 40:
      if other_love >= 40:
        labels.append("mutual crush")
      elif love >= 65 and other_love < 20:
        labels.append("unreturned affection")
      else:
        labels.append("crush")

  if like >= 85 and trust >= 75 and dislike < 25:
    labels.append("best friend")
  elif like >= 65 and dislike < 40:
    labels.append("close friend")
  elif like >= 40 and dislike < 40:
    labels.append("friend")
  elif like >= 25 and dislike < 40:
    labels.append("friendly acquaintance")
  if comfort >= 75 and trust >= 75 and dislike < 30:
    labels.append("confidant")
  elif comfort >= 65 and dislike < 40:
    labels.append("comforting companion")
  if admiration >= 75 and dislike < 40:
    labels.append("role model")
  elif admiration >= 50:
    labels.append("respected cat")
  if trust >= 70 and dislike < 40:
    if cat.mentor == tid:
      labels.append("trusted mentor")
    elif tid in cat.apprentice:
      labels.append("trusted apprentice")
    else:
      labels.append("trusted companion")
  if family and like >= 65 and trust >= 60 and dislike < 30:
    labels.append("close family bond")
  if family in ("sibling", "littermate") and dislike >= 35 and jealousy >= 35:
    labels.append("sibling rivalry")
  if dislike >= 75:
    labels.append("enemy")
  elif dislike >= 50 and jealousy >= 40:
    labels.append("bitter rival")
  elif dislike >= 40:
    labels.append("disliked cat")
  elif jealousy >= 35 and like >= 50:
    labels.append("friendly rival")
  if jealousy >= 50:
    labels.append("envy")
  if trust <= 20 and dislike >= 30:
    labels.append("distrust")
  if family and dislike >= 55:
    labels.append("strained family bond")
  return labels or ["acquaintance"]

def get_relationships(cat_id):
  rels = []
  cat = Cat.all_cats[cat_id]
  cat_rels = rel = sorted(cat.relationships.values(),
                          key=lambda x: sum(map(abs, [x.romantic_love, x.platonic_like, x.dislike,
                          x.admiration, x.comfortable, x.jealousy, x.trust])),
                          reverse=True)
  for rel in cat_rels:
    rels.append({
      'relationshipTypes': _survival_relationship_types(cat, rel),
      'cat_to_id': rel.cat_to.ID,
      'cat_to': cat_to_dict(Cat.all_cats[rel.cat_to.ID]),
      'cat_from_id': cat_id,
      'mates': rel.mates,
      'family': rel.family,
      'romantic_love': rel.romantic_love,
      'platonic_like': rel.platonic_like,
      'dislike': rel.dislike,
      'admiration': rel.admiration,
      'comfortable': rel.comfortable,
      'jealousy': rel.jealousy,
      'trust': rel.trust,
      'log': rel.log,
      'bondHistory': _bond_history(cat_id,rel.cat_to.ID),
      'grudge': _bond_grudge(cat_id,rel.cat_to.ID)
    })
  return to_js(rels, dict_converter=js.Object.fromEntries)

def get_family(cat_id):
  the_cat = Cat.fetch_cat(cat_id)
  if not the_cat.inheritance:
    the_cat.create_inheritance_new_cat()

  family = {
    "parents": id_list_to_dict_list(the_cat.get_parents()),
    "siblings": id_list_to_dict_list(the_cat.get_siblings()),
    "children": id_list_to_dict_list(the_cat.get_children())
  }
  return to_js(family, dict_converter=js.Object.fromEntries)

def get_conditions(cat_id):
  conditions = []
  cat = Cat.all_cats[cat_id]

  for name, condition in cat.permanent_condition.items():
    conditions.append({
      "type": "condition",
      "name": name,
      "moonStart": condition["moon_start"],
      "moonsWith": game.clan.age - condition["moon_start"],
      "severity": condition["severity"],
      "infectious": condition.get("infectiousness", 0) != 0
    })
  for name, condition in cat.illnesses.items():
    conditions.append({
      "type": "illness",
      "name": name,
      "moonStart": condition["moon_start"],
      "moonsWith": game.clan.age - condition["moon_start"],
      "severity": condition["severity"],
      "infectious": condition.get("infectiousness", 0) != 0
    })
  for name, condition in cat.injuries.items():
    conditions.append({
      "type": "injury",
      "name": name,
      "moonStart": condition["moon_start"],
      "moonsWith": game.clan.age - condition["moon_start"],
      "severity": condition["severity"],
      "infectious": condition.get("infectiousness", 0) != 0
    })
  return to_js(conditions, dict_converter=js.Object.fromEntries)

def get_prev_and_next_cats(current_cat_id):
  cat_index = -1
  previous_cat = "-1"
  next_cat = "-1"

  for i, cat in enumerate(Cat.all_cats_list):
    if cat.ID == current_cat_id:
      cat_index = i
      current_cat = cat

  if cat_index == -1:
    return [previous_cat, next_cat]

  # previous
  for i, cat in enumerate(Cat.all_cats_list[max(0, cat_index-1)::-1]):
    if (cat.dead == current_cat.dead and cat.outside == current_cat.outside
        and cat.df == current_cat.df and cat.ID != current_cat.ID):
      previous_cat = cat.ID
      break

  # next cat
  for i, cat in enumerate(Cat.all_cats_list[cat_index+1:]):
    if (cat.dead == current_cat.dead and cat.outside == current_cat.outside
        and cat.df == current_cat.df and cat.ID != current_cat.ID):
      next_cat = cat.ID
      break

  return [previous_cat, next_cat]


# Survival edition: contextual, narrative-only monthly events.
_SURVIVAL_EVENTS = {
  "kit": [
    "{a} tries to catch a drifting leaf and tumbles into the moss.",
    "{a} invents a new game using pebbles.",
    "{a} proudly presents a very small feather to the nursery.",
    "{a} practices a fierce battle cry that sounds more like a squeak.",
    "{a} asks why the moon changes shape.",
    "{a} makes a nest from leaves much too large to carry.",
    "{a} imagines becoming the greatest hunter in Clan history.",
    "{a} spends the afternoon counting pawprints.",
    "{a} attempts to imitate the leader's speaking voice.",
    "{a} falls asleep halfway through an imaginary patrol."
  ],
  "apprentice": [
    "{a} practices silent footsteps around camp.",
    "{a} wonders what their warrior name will be.",
    "{a} spends extra time studying the scents at the camp entrance.",
    "{a} admits that training is harder than expected.",
    "{a} invents a memory trick for remembering patrol lessons.",
    "{a} proudly recounts the first successful lesson they remember.",
    "{a} compares their progress with other apprentices.",
    "{a} practices balancing on a fallen branch.",
    "{a} asks for advice on staying calm under pressure.",
    "{a} reflects on how much has changed since the nursery."
  ],
  "mentor": [
    "{a} asks {b} to explain a difficult lesson again.",
    "{b} praises {a} for persistence during training.",
    "{a} and {b} discuss the difference between courage and recklessness.",
    "{b} demonstrates a quieter way to move through undergrowth to {a}.",
    "{a} admits a mistake to {b} instead of hiding it.",
    "{b} reminds {a} that patience is a skill too.",
    "{a} surprises {b} with a thoughtful question about the warrior code.",
    "{a} and {b} spend a quiet moment reviewing training goals.",
    "{b} shares a story of their own apprenticeship with {a}.",
    "{a} asks {b} what makes a truly good Clanmate."
  ],
  "family": [
    "{a} asks their parent {b} about the day they were born.",
    "{b} tells {a} a story from their own youth.",
    "{a} and their parent {b} share a quiet moment together.",
    "{b} notices how much {a} has grown.",
    "{a} asks {b} about their family's earliest memories.",
    "{b} tells {a} that mistakes are part of growing up.",
    "{a} proudly shows their parent {b} a favorite place in camp.",
    "{a} and {b} compare their favorite memories.",
    "{b} reflects on the hopes they have for {a}.",
    "{a} thanks their parent {b} for a small kindness."
  ],
  "siblings": [
    "{a} challenges their sibling {b} to a friendly staring contest.",
    "{a} and {b} laugh over an old family memory.",
    "{a} asks their sibling {b} for advice.",
    "{a} and {b} disagree about who was the more troublesome kit.",
    "{a} saves a comfortable spot beside their sibling {b}.",
    "{a} and {b} reminisce about games they played together.",
    "{a} notices a familiar expression on their sibling {b}.",
    "{a} and {b} compare their dreams for the future.",
    "{a} enjoys a peaceful silence beside their sibling {b}.",
    "{a} tells their sibling {b} a joke only they understand."
  ],
  "mates": [
    "{a} and {b} share a quiet moment away from the bustle of camp.",
    "{a} tells their mate {b} about a favorite memory.",
    "{a} and {b} discuss their hopes for the Clan's future.",
    "{a} leaves a soft feather near {b}'s nest.",
    "{a} notices their mate {b} seems tired and offers company.",
    "{a} and {b} remember how they first grew close.",
    "{a} and {b} watch the sky together.",
    "{a} tells their mate {b} something they appreciate about them.",
    "{a} and {b} spend time grooming each other.",
    "{a} and {b} enjoy a rare peaceful moment together."
  ],
  "pregnant": [
    "{a} wonders how many kits will arrive.",
    "{a} carefully rearranges their nesting material.",
    "{a} thinks about possible names for the coming litter.",
    "{a} reflects on the responsibilities of parenthood.",
    "{a} finds comfort in the quieter corners of camp.",
    "{a} wonders which family traits the kits might inherit.",
    "{a} watches the nursery with growing anticipation.",
    "{a} imagines telling their kits stories someday.",
    "{a} takes a break to rest and think about the future.",
    "{a} feels both nervous and excited about the coming litter."
  ],
  "elder": [
    "{a} reflects on the changes they have seen in the Clan.",
    "{a} remembers a particularly memorable greenleaf.",
    "{a} watches younger cats with quiet amusement.",
    "{a} recalls a lesson learned many moons ago.",
    "{a} wonders which of their stories will survive the generations.",
    "{a} enjoys a comfortable patch of moss.",
    "{a} thinks about old friends and familiar faces.",
    "{a} remembers their first day as an apprentice.",
    "{a} reflects on the meaning of loyalty.",
    "{a} takes pride in the Clan's perseverance."
  ],
  "medicine": [
    "{a} reviews the familiar scents of stored herbs.",
    "{a} reflects on the importance of patient care.",
    "{a} checks whether the herb storage is tidy.",
    "{a} thinks about how to make the medicine den more welcoming.",
    "{a} spends a quiet moment reviewing old healing lessons.",
    "{a} notices how much the seasons affect the work of a healer.",
    "{a} considers how to explain a treatment to a frightened patient.",
    "{a} reflects on the trust placed in medicine cats.",
    "{a} takes a moment to rest between duties.",
    "{a} considers which healing lessons are most important to pass on."
  ],
  "leader": [
    "{a} reflects on the responsibility of leading a closed Clan.",
    "{a} thinks about the needs of the youngest Clanmates.",
    "{a} considers how the Clan will preserve its history.",
    "{a} watches camp and reflects on how far the Clan has come.",
    "{a} thinks about the importance of fair decisions.",
    "{a} considers how to prepare the Clan for harder moons.",
    "{a} reflects on the difference between respect and fear.",
    "{a} wonders what future leaders will remember about this era.",
    "{a} considers how to maintain unity during disagreements.",
    "{a} takes a quiet moment to reflect on the Clan's future."
  ]
}

def _survival_story_events():
  if not _feature_enabled("story arcs"):return
  living = [cat for cat in Cat.all_cats.values()
            if not cat.dead and not cat.outside and not cat.exiled
            and cat.ID in game.clan.clan_cats]
  by_id = {cat.ID: cat for cat in living}
  choices = []
  def add(kind, a, b=None):
    choices.append((kind, a, b))
  for cat in living:
    if cat.status in ("kitten", "newborn") and cat.moons > 0:
      add("kit", cat)
    if cat.status in ("apprentice", "medicine cat apprentice", "mediator apprentice"):
      add("apprentice", cat)
      if cat.mentor in by_id:
        add("mentor", cat, by_id[cat.mentor])
    for parent_id in cat.get_parents():
      if parent_id in by_id and cat.moons > 0:
        add("family", cat, by_id[parent_id])
    for sibling_id in cat.get_siblings():
      if sibling_id in by_id and cat.ID < sibling_id and cat.moons > 0 and by_id[sibling_id].moons > 0:
        add("siblings", cat, by_id[sibling_id])
    for mate_id in cat.mate:
      if mate_id in by_id and cat.ID < mate_id and cat.ID in by_id[mate_id].mate:
        add("mates", cat, by_id[mate_id])
    if cat.ID in game.clan.pregnancy_data:
      add("pregnant", cat)
    if cat.status == "elder":
      add("elder", cat)
    if cat.status in ("medicine cat", "medicine cat apprentice"):
      add("medicine", cat)
    if cat.status == "leader":
      add("leader", cat)
  # Select different eligible categories and avoid reusing recent templates.
  recent = clangensim_data.get("survival_recent_events", [])
  for _ in range(2):
    kinds = sorted({item[0] for item in choices})
    if not kinds:
      break
    kind = random.choice(kinds)
    _, a, b = random.choice([item for item in choices if item[0] == kind])
    available = [i for i in range(len(_SURVIVAL_EVENTS[kind]))
                 if kind + ":" + str(i) not in recent]
    if not available:
      available = list(range(len(_SURVIVAL_EVENTS[kind])))
    index = random.choice(available)
    story = _SURVIVAL_EVENTS[kind][index].format(a=str(a.name), b=str(b.name) if b else "")
    category = "relation" if kind in ("family", "siblings", "mates", "mentor") else "misc"
    game.cur_events_list.append(Single_Event(story, category, [a.ID] + ([b.ID] if b else [])))
    recent.append(kind + ":" + str(index))
    choices = [item for item in choices if item[0] != kind]
  clangensim_data["survival_recent_events"] = recent[-30:]


# Stable learning aptitude, derived from cat identity rather than rerolled on reload.
_SURVIVAL_LEARNING = (
  ("Exceptional", 1.65, 0.85),
  ("Quick learner", 1.30, 0.72),
  ("Average learner", 1.00, 0.60),
  ("Slow learner", 0.70, 0.45),
  ("Needs extra practice", 0.45, 0.32),
)
_SURVIVAL_APPRENTICES = ("apprentice", "medicine cat apprentice", "mediator apprentice")

def _survival_learning(cat):
  import hashlib
  key = (game.clan.name if game.clan else "") + ":" + str(cat.ID) + ":learning-v1"
  roll = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100
  return _SURVIVAL_LEARNING[0 if roll < 5 else 1 if roll < 25 else 2 if roll < 75 else 3 if roll < 95 else 4]

_SURVIVAL_TRAINING_SUCCESS = (
  "{cat} finally understands a difficult lesson.",
  "{cat} remembers a technique after only a few attempts.",
  "{cat} notices a mistake and corrects it without prompting.",
  "{cat} makes impressive progress during training.",
  "{cat} surprises the Clan by mastering a challenging exercise.",
  "{cat} practices patiently until a new technique feels natural.",
  "{cat} finds a clever solution to a training problem.",
  "{cat} recalls an earlier lesson and puts it to good use.",
  "{cat} gains confidence after a productive practice session.",
  "{cat} discovers a more effective way to practice.",
)
_SURVIVAL_TRAINING_FAILURE = (
  "{cat} struggles to remember the day's lessons.",
  "{cat} needs more time to understand a difficult technique.",
  "{cat} gets distracted during practice.",
  "{cat} repeats a familiar mistake despite trying hard.",
  "{cat} has a frustrating training session.",
  "{cat} spends the day reviewing basics without making much progress.",
  "{cat} finds a new exercise harder than expected.",
  "{cat} decides to try a different approach next moon.",
  "{cat} loses focus halfway through a lesson.",
  "{cat} learns that some techniques take more than one moon to master.",
)

_original_apprentice_ex = type(events_class).handle_apprentice_EX

def _survival_apprentice_ex(self, cat):
  if _recovery_blocks_learning(cat):return
  before = cat.experience
  _original_apprentice_ex(self, cat)
  if cat.status not in _SURVIVAL_APPRENTICES or cat.dead or cat.outside or cat.exiled:
    return
  gained = cat.experience - before
  if gained <= 0:
    return
  label, speed, success = _survival_learning(cat)
  speed *= _survival_trait_factor(cat, 'practice')
  if _survival_goal(cat) in ('master a skill', 'become leader', 'become deputy'):
    speed *= 1.10
  mentor = Cat.fetch_cat(cat.mentor) if cat.mentor else None
  if _survival_active(mentor) and not mentor.not_working():
    speed *= _survival_trait_factor(mentor, 'teaching')
  mentor_rel = cat.relationships.get(cat.mentor)
  if mentor_rel and not mentor_rel.cat_to.dead and not mentor_rel.cat_to.outside and not mentor_rel.cat_to.exiled and not mentor_rel.cat_to.not_working():
    if mentor_rel.trust >= 70 and mentor_rel.dislike < 40:
      speed *= 1.15
      success = min(0.95, success + 0.08)
    elif mentor_rel.dislike >= 50:
      speed *= 0.85
      success = max(0.05, success - 0.08)
  cat.experience = before + max(1, round(gained * speed))
  if cat.not_working() or random.random() >= 0.35:
    return
  skill = getattr(cat.skills, "primary", None)
  if random.random() < success:
    bonus = random.randint(2, 4)
    old_points = skill.points if skill else 0
    if skill:
      skill.points += bonus
    old_exp = cat.experience
    cat.experience += 2
    actual_skill = skill.points - old_points if skill else 0
    message = random.choice(_SURVIVAL_TRAINING_SUCCESS)
    detail = f" (+{cat.experience - old_exp} experience, +{actual_skill} skill points)"
  else:
    message = random.choice(_SURVIVAL_TRAINING_FAILURE)
    detail = " (No bonus skill or experience gained)"
  game.cur_events_list.append(Single_Event(
    message.format(cat=str(cat.name)) + detail, "misc"
  ))

type(events_class).handle_apprentice_EX = _survival_apprentice_ex

# Relationship-specific interactions. One event per pair, with bounded changes.
# The direction is from a toward b; reciprocal changes require their own bond.
_SURVIVAL_SOCIAL_EVENTS = {
  "best friend": [
    ("{a} shares a favorite memory with {b}.", {"trust": 3, "comfortable": 3}, 0),
    ("{a} saves a comfortable spot beside {b}.", {"platonic_like": 3, "comfortable": 2}, 0)],
  "close friend": [
    ("{a} seeks out {b} to share news about the day.", {"trust": 3, "platonic_like": 2}, 0)],
  "confidant": [
    ("{a} confides a worry to {b} and feels understood.", {"trust": 4, "comfortable": 3, "dislike": -1}, 0)],
  "soulmate": [
    ("{a} reflects on how much their life with {b} means to them.", {"romantic_love": 3, "comfortable": 3, "dislike": -2}, 0)],
  "romantic bond": [
    ("{a} finds a quiet moment to spend with their mate {b}.", {"romantic_love": 3, "trust": 2}, 0)],
  "platonic bond": [
    ("{a} appreciates the dependable companionship of {b}.", {"platonic_like": 3, "trust": 3}, 0)],
  "mutual crush": [
    ("{a} looks forward to every chance to talk with {b}.", {"romantic_love": 4, "comfortable": 2}, 0)],
  "crush": [
    ("{a} hopes to make a good impression on {b}.", {"romantic_love": 2, "admiration": 2}, 0)],
  "unreturned affection": [
    ("{a} realizes that {b} may not return their feelings.", {"romantic_love": -4, "jealousy": 1}, 0)],
  "strained mate bond": [
    ("{a} and {b} struggle to find common ground.", {"dislike": 3, "trust": -2}, 0),
    ("{a} decides to listen to {b} instead of arguing.", {"dislike": -4, "trust": 3}, 0)],
  "close family bond": [
    ("{a} takes comfort in spending time with their relative {b}.", {"comfortable": 3, "trust": 3}, 0)],
  "strained family bond": [
    ("{a} finds it difficult to discuss an old disagreement with {b}.", {"dislike": 2, "comfortable": -2}, 0),
    ("{a} makes a small effort to reconnect with {b}.", {"dislike": -3, "trust": 2}, 0)],
  "sibling rivalry": [
    ("{a} compares their progress with their sibling {b}.", {"jealousy": 3, "admiration": 1}, 0)],
  "friendly rival": [
    ("{a} feels inspired to practice after watching {b} succeed.", {"admiration": 3, "platonic_like": 1}, 2)],
  "bitter rival": [
    ("{a} resents the praise that {b} receives.", {"jealousy": 3, "dislike": 2}, 0)],
  "enemy": [
    ("{a} chooses to keep their distance from {b} after a tense exchange.", {"dislike": 3, "trust": -2}, 0)],
  "distrust": [
    ("{a} hesitates to rely on {b}.", {"trust": -2}, 0)],
  "envy": [
    ("{a} struggles not to compare themselves with {b}.", {"jealousy": 2}, 0)],
  "role model": [
    ("{a} practices a technique they admire in {b}.", {"admiration": 2, "trust": 1}, 2)],
  "trusted mentor": [
    ("{a} feels comfortable asking their mentor {b} for extra help.", {"trust": 3, "comfortable": 2}, 2)],
  "trusted apprentice": [
    ("{a} praises the progress of their apprentice {b}.", {"admiration": 3, "trust": 2}, 0)],
  "former mentor": [
    ("{a} fondly recalls a lesson from their former mentor {b}.", {"admiration": 2, "platonic_like": 2}, 0)],
  "friend": [
    ("{a} enjoys a friendly conversation with {b}.", {"platonic_like": 3, "comfortable": 1}, 0)],
  "acquaintance": [
    ("{a} gets to know {b} a little better.", {"platonic_like": 2, "trust": 1}, 0)],
}

def _survival_social_events():
  if not _feature_enabled("social drama"):return
  living = [c for c in Cat.all_cats.values() if not c.dead and not c.outside
            and not c.exiled and c.moons > 0 and c.ID in game.clan.clan_cats]
  by_id = {c.ID: c for c in living}
  random.shuffle(living)
  used = set()
  recent = clangensim_data.get("survival_social_recent", [])
  # Cap added interactions at three per moon, with no cat involved twice.
  count = 0
  for a in living:
    if count >= 3:
      break
    if a.ID in used or random.random() >= min(0.85, 0.40 * _survival_trait_factor(a, 'social')):
      continue
    candidates = [(rel, by_id[tid]) for tid, rel in a.relationships.items()
                  if tid in by_id and tid != a.ID and tid not in used]
    random.shuffle(candidates)
    for rel, b in candidates:
      labels = _survival_relationship_types(a, rel)
      eligible = [label for label in labels if label in _SURVIVAL_SOCIAL_EVENTS]
      if not eligible:
        continue
      kind = random.choice(eligible)
      templates = _SURVIVAL_SOCIAL_EVENTS[kind]
      options = [i for i in range(len(templates)) if kind + ":" + str(i) not in recent]
      index = random.choice(options or list(range(len(templates))))
      template, changes, skill_bonus = templates[index]
      actual = []
      for stat, delta in changes.items():
        before = getattr(rel, stat)
        if stat == "jealousy" and delta > 0:
          delta = round(delta * _survival_trait_factor(a, "jealousy"))
        elif (stat == "dislike" and delta > 0) or (stat in ("trust", "comfortable", "platonic_like") and delta < 0):
          delta = round(delta * _survival_trait_factor(a, "conflict"))
        elif (stat in ("trust", "comfortable", "platonic_like", "romantic_love", "admiration") and delta > 0) or (stat == "dislike" and delta < 0):
          delta = round(delta * _survival_trait_factor(a, "warmth"))
        setattr(rel, stat, max(0, min(100, before + delta)))
        diff = getattr(rel, stat) - before
        if diff:
          actual.append(f"{diff:+g} {stat.replace('_', ' ')}")
      if skill_bonus and a.status in _SURVIVAL_APPRENTICES and not _recovery_blocks_learning(a):
        skill = getattr(a.skills, "primary", None)
        if skill:
          before = skill.points
          skill.points += skill_bonus
          if skill.points != before:
            actual.append(f"+{skill.points - before} skill points")
      if not actual:
        continue
      story = template.format(a=str(a.name), b=str(b.name))
      message = story + " (" + ", ".join(actual) + ")"
      rel.log.append(message)
      game.cur_events_list.append(Single_Event(message, "relation", [a.ID, b.ID]))
      recent.append(kind + ":" + str(index))
      used.update((a.ID, b.ID))
      count += 1
      break
  clangensim_data["survival_social_recent"] = recent[-12:]

# Mate origins are recorded separately from current feelings. Existing pairs
# are not assigned an invented history. All added partnerships are mutual.
def _survival_pair_key(a, b):
  return ":".join(sorted((str(a.ID), str(b.ID))))

def _survival_mate_pairs():
  return {_survival_pair_key(a, Cat.all_cats[tid])
          for a in Cat.all_cats.values() for tid in a.mate
          if tid in Cat.all_cats and a.ID in Cat.all_cats[tid].mate}

def _survival_record_origin(a, b, reason):
  key = _survival_pair_key(a, b)
  history = clangensim_data.setdefault("survival_mate_origins", {})
  history.setdefault(key, []).append({"reason": reason, "moon": game.clan.age})

def _survival_mate_origin(a, b):
  history = clangensim_data.get("survival_mate_origins", {}).get(_survival_pair_key(a, b), [])
  return history[-1]["reason"] if history else "unknown origin"

def _survival_population_pressure(living):
  adults = sum(c.status in ("warrior", "deputy", "leader") for c in living)
  young = sum(c.status in ("newborn", "kitten", "apprentice") for c in living)
  # A thriving nursery is not an extinction emergency.
  return max(0, min(3, 10 - adults - young))

_MATE_ADULT_ROLES=("warrior","deputy","leader","medicine cat","mediator","elder")

def _mate_active_partner(c):
  # Preserve deceased partners in the family history, but allow widows to remate.
  # Living partners outside the Clan still count as partners.
  return any(Cat.all_cats.get(tid) is not None and not Cat.all_cats[tid].dead for tid in c.mate)

def _mate_blockers(c):
  reasons=[]
  if c.moons<14 or c.status not in _MATE_ADULT_ROLES:reasons.append("Too young or not an adult rank")
  if c.no_mates:reasons.append("Prevent Mates enabled")
  if _mate_active_partner(c):reasons.append("Already has a living mate")
  return reasons

def _mate_pair_blockers(a,b):
  reasons=[]
  for c in (a,b):
    reasons.extend(f"{c.name}: {r}" for r in _mate_blockers(c))
  if a.is_related(b,game.clan.clan_settings["first cousin mates"]) or b.is_related(a,game.clan.clan_settings["first cousin mates"]):
    reasons.append("Related (family or adoption restriction)")
  if (game.config["mates"].get("override_same_age_group",False) or a.age!=b.age) and abs(a.moons-b.moons)>game.config["mates"]["age_range"]+1:
    reasons.append("Age gap exceeds game limit")
  if b.ID in a.apprentice or a.ID in b.apprentice:reasons.append("Current mentor/apprentice")
  if (b.ID in a.former_apprentices or a.ID in b.former_apprentices) and not game.clan.clan_settings["romantic with former mentor"]:
    reasons.append("Former mentor restriction")
  if not reasons and (not a.is_potential_mate(b) or not b.is_potential_mate(a)):
    reasons.append("Original game eligibility restriction")
  return reasons

def _mate_reasons(a,b,ab,ba,pressure):
  love = min(ab.romantic_love, ba.romantic_love)
  like = min(ab.platonic_like, ba.platonic_like)
  trust = min(ab.trust, ba.trust)
  comfort = min(ab.comfortable, ba.comfortable)
  admiration = min(ab.admiration, ba.admiration)
  # Survival partnerships require mutually positive feelings and a
  # potentially reproductive pair; this does not force a pregnancy.
  reasons = []
  if love >= 30 and trust >= 20 and like >= 25:
    reasons.append(("love", 0.12))
  if like >= 55 and trust >= 35:
    reasons.append(("friendship", 0.075))
  if comfort >= 45 and trust >= 35 and like>=30:
    reasons.append(("companionship", 0.065))
  if admiration >= 65 and trust >= 55 and like >= 40:
    reasons.append(("mutual respect", 0.018))
  if trust >= 65 and comfort >= 45 and like >= 45:
    reasons.append(("practicality", 0.018))
  if b.ID in a.previous_mates and a.ID in b.previous_mates and trust >= 55 and love >= 35:
    reasons.append(("reconciliation", 0.035))
  if pressure and _survival_fertility(a)[1] > 0 and _survival_fertility(b)[1] > 0 and not a.no_kits and not b.no_kits and a.gender != b.gender and a.moons < 120 and b.moons < 120 and trust >= 20 and like >= 25 and comfort >= 15:
    reasons.append(("Clan survival", 0.055 * pressure))
  if clangensim_data.get("generations"):
    if like>=20 and trust>=15 and comfort>=10 and _romantic_attraction(a,b) and _romantic_attraction(b,a):
      reasons.append(("companionship",.20))
    reasons=[(reason,min(.8,chance*2.5)) for reason,chance in reasons]
  for c in (a,b):
    if c.status=="medicine cat":
      restraint=max(.02,.15*(1-_justice_beliefs(c)["tradition"]/110))
      reasons=[(reason,chance*restraint) for reason,chance in reasons]
  return reasons

def _mate_report(living):
  adults=[c for c in living if c.moons>=14 and c.status in _MATE_ADULT_ROLES]
  singles=[c for c in adults if not _mate_active_partner(c)]
  pressure=_survival_population_pressure(living)
  rows=[]
  for a in singles:
    pairs=[]
    for b in adults:
      if a.ID==b.ID:continue
      blockers=_mate_pair_blockers(a,b)
      ab,ba=a.relationships.get(b.ID),b.relationships.get(a.ID)
      stats={name:min(getattr(ab,attr),getattr(ba,attr)) if ab and ba else 0 for name,attr in (("love","romantic_love"),("like","platonic_like"),("trust","trust"),("comfort","comfortable"),("admiration","admiration"))}
      stats["dislike"]=max(getattr(ab,"dislike",0),getattr(ba,"dislike",0))
      reasons=[] if blockers or not ab or not ba or stats["dislike"]>=30 else [r for r,_ in _mate_reasons(a,b,ab,ba,pressure)]
      state="blocked" if blockers else "conflict" if stats["dislike"]>=30 else "ready" if reasons else "developing"
      if not blockers:
        if state=="conflict":blockers=["Dislike is too high"]
        elif not ab or not ba:blockers=["Relationship not established yet"]
        elif not reasons:blockers=["Mutual feelings have not reached a partnership threshold"]
      pairs.append({"cat":_org_ref(b),"state":state,"reasons":blockers,"motives":reasons,"stats":stats})
    pairs.sort(key=lambda p:({"ready":0,"developing":1,"conflict":2,"blocked":3}[p["state"]],-p["stats"]["love"],-p["stats"]["like"],p["cat"]["name"]))
    rows.append({"cat":_org_ref(a),"widowed":any(Cat.all_cats.get(tid) is not None and Cat.all_cats[tid].dead for tid in a.mate),"blockers":_mate_blockers(a),"pairs":pairs})
  return {"adults":len(adults),"singles":rows,"tooYoung":sum(c.moons<14 for c in living),"firstCousins":bool(game.clan.clan_settings["first cousin mates"])}

def _survival_mate_formation():
  if not _feature_enabled("mate formation"):return
  living = [c for c in Cat.all_cats.values() if c.ID in game.clan.clan_cats
            and not c.dead and not c.outside and not c.exiled]
  pressure = _survival_population_pressure(living)
  candidates = [c for c in living if not _mate_blockers(c)]
  random.shuffle(candidates)
  choices = []
  for i, a in enumerate(candidates):
    for b in candidates[i+1:]:
      if not a.is_potential_mate(b) or not b.is_potential_mate(a):
        continue
      ab, ba = a.relationships.get(b.ID), b.relationships.get(a.ID)
      if not ab or not ba or max(ab.dislike, ba.dislike) >= 30:
        continue
      reasons = _mate_reasons(a,b,ab,ba,pressure)
      for reason, chance in reasons:
        motivation = 1.0
        for partner in (a, b):
          if _survival_goal(partner) == 'find true love' and reason == 'love':
            motivation *= 1.35
          elif _survival_goal(partner) == 'live peacefully':
            motivation *= 0.90
        if random.random() < chance * motivation * _survival_trait_factor(a, 'mate') * _survival_trait_factor(b, 'mate'):
          choices.append((a, b, reason))
  # Even when one couple forms, other compatible cats may get acquainted.
  # Never pair hostile cats or bypass native family, age or mentor restrictions.
  reserved=set()
  chosen=random.choice(choices) if choices else None
  if chosen:reserved.update((chosen[0].ID,chosen[1].ID))
  possible=[]
  for i,a in enumerate(candidates):
    for b in candidates[i+1:]:
      if a.ID in reserved or b.ID in reserved:continue
      if not a.is_potential_mate(b) or not b.is_potential_mate(a):continue
      ab,ba=a.relationships.get(b.ID),b.relationships.get(a.ID)
      if max(getattr(ab,"dislike",0),getattr(ba,"dislike",0))>=25:continue
      score=sum(min(getattr(ab,k,0),getattr(ba,k,0)) for k in ("platonic_like","trust","comfortable"))
      possible.append((a,b,score))
  # Scale modestly with population; at most one courtship interaction per cat.
  for _ in range(min(4,max(1,len(candidates)//4))):
    eligible=[p for p in possible if p[0].ID not in reserved and p[1].ID not in reserved]
    if not eligible or random.random()>=(.9 if pressure else .75):break
    a,b,_=random.choices(eligible,weights=[p[2]+20 for p in eligible])[0]
    reserved.update((a.ID,b.ID))
    for source,target in ((a,b),(b,a)):
      rel=source.relationships.get(target.ID) or source.create_one_relationship(target)
      if rel is None:continue
      warmth=max(1,round((7 if clangensim_data.get("generations") else 3)*_survival_trait_factor(source,"warmth")))
      _survival_role_event(source,target,f"{source.name} enjoys getting to know {target.name} better.",{"platonic_like":warmth+1,"trust":warmth,"comfortable":warmth,"romantic_love":2 if _romantic_attraction(source,target) and _romantic_attraction(target,source) and random.random()<.5 else 0})
  if not chosen:return
  a, b, reason = chosen
  # Preserve original romance scores for nonromantic origins; set_mate normally
  # adds romantic affection automatically, which would misrepresent the reason.
  ab, ba = a.relationships[b.ID], b.relationships[a.ID]
  old_love = (ab.romantic_love, ba.romantic_love)
  a.set_mate(b)
  if reason not in ("love", "reconciliation"):
    ab.romantic_love, ba.romantic_love = old_love
  _survival_record_origin(a, b, reason)
  stories = {
    "love": "{a} and {b} confess their feelings and become mates.",
    "friendship": "{a} and {b} decide to build a life together on the strength of their friendship.",
    "companionship": "{a} and {b} become mates, valuing the comfort of each other's company.",
    "mutual respect": "{a} and {b} become mates after growing to respect one another.",
    "practicality": "{a} and {b} agree that they would make dependable partners.",
    "reconciliation": "{a} and {b} decide to give their partnership another chance.",
    "Clan survival": "{a} and {b} agree to become mates, hoping to help secure the future of their Clan.",
  }
  message = stories[reason].format(a=str(a.name), b=str(b.name))
  ab.log.append(message)
  ba.log.append(message)
  game.cur_events_list.append(Single_Event(message, ["relation","new_mates"], [a.ID, b.ID]))

def _survival_record_native_mates(before):
  for key in _survival_mate_pairs() - before:
    aid, bid = key.split(":", 1)
    a, b = Cat.all_cats.get(aid), Cat.all_cats.get(bid)
    if a and b:
      # Native events do not expose a reliable reason; do not invent one.
      _survival_record_origin(a, b, "original game event")
      if _survival_active(a) and _survival_active(b):
        game.cur_events_list.append(Single_Event(f"{a.name} and {b.name} have become mates!", ["relation","new_mates"], [a.ID,b.ID]))

# Personality effects are keyed by the displayed trait, including custom aliases.
# Each entry: social frequency, positive gain, conflict gain, learning,
# mentor effectiveness, mate motivation, deputy weighting.
_SURVIVAL_PERSONALITY = {}
def _survival_trait_group(names, **effects):
  for name in names.split("|"):
    _SURVIVAL_PERSONALITY.setdefault(name, {}).update(effects)

_survival_trait_group("adventurous|restless|bold|daring|fearless|curious", practice=1.12, social=1.10)
_survival_trait_group("ambitious|competitive|proud|determined|perfectionist", practice=1.18, deputy=1.35, jealousy=1.25)
_survival_trait_group("arrogant|bloodthirsty|fierce|cold|vengeful|cruel|bullying", conflict=1.40, warmth=0.80)
_survival_trait_group("calm|patient|diplomatic|wise|thoughtful|gentle|gentle-hearted|empathetic|compassionate|forgiving", warmth=1.25, conflict=0.70, teaching=1.20)
_survival_trait_group("careful|observant|cautious|resourceful|cunning|calculating", practice=1.12, teaching=1.10, deputy=1.15)
_survival_trait_group("charismatic|flamboyant|charming|outgoing|attention-seeker|noisy|energetic|playful|optimistic", social=1.25, warmth=1.15)
_survival_trait_group("childish|mischievous|troublesome|unruly|impulsive|shameless", social=1.15, conflict=1.20, practice=0.92)
_survival_trait_group("confident|disciplined|responsible|obedient|polite", practice=1.15, teaching=1.12, deputy=1.20)
_survival_trait_group("faithful|loyal|devoted|loving|sweet|protective|sincere", warmth=1.20, mate=1.20, teaching=1.08)
_survival_trait_group("gloomy|grumpy|pessimistic|nervous|insecure|self-conscious|skittish", social=0.80, conflict=1.12, practice=0.92)
_survival_trait_group("lonesome|reserved|independent|quiet|shy|secretive", social=0.65, mate=0.70)
_survival_trait_group("oblivious|daydreamer|strange|imaginative", practice=0.92, social=1.05)
_survival_trait_group("rebellious|righteous|strict|stubborn|bossy|demanding|know-it-all", conflict=1.25, teaching=1.12)
_survival_trait_group("sneaky|skeptical", warmth=0.85, social=0.85)
_survival_trait_group("jealous|clingy", jealousy=1.50, mate=1.12)
_survival_trait_group("reckless", practice=1.12, conflict=1.30)
_survival_trait_group("inquisitive", practice=1.20, social=1.10)

def _survival_trait_factor(cat, key):
  return _SURVIVAL_PERSONALITY.get(_survival_trait_label(cat), {}).get(key, 1.0)

def _survival_active(cat):
  return cat is not None and not cat.dead and not cat.outside and not cat.exiled

def _survival_change_relation(a, b, changes):
  rel = a.relationships.get(b.ID)
  if rel is None:
    rel = a.create_one_relationship(b)
  if rel is None:
    return []
  actual = []
  for stat, delta in changes.items():
    before = getattr(rel, stat)
    setattr(rel, stat, max(0, min(100, before + delta)))
    diff = getattr(rel, stat) - before
    if diff:
      actual.append(f"{diff:+g} {stat.replace('_', ' ')}")
  return actual

def _survival_role_event(a, b, message, changes):
  actual = _survival_change_relation(a, b, changes)
  if not actual:
    return
  message += " (" + ", ".join(actual) + ")"
  a.relationships[b.ID].log.append(message)
  game.cur_events_list.append(Single_Event(message, "relation", [a.ID, b.ID]))

_original_survival_ceremony = type(events_class).ceremony
def _survival_ceremony(self, cat, promoted_to, preparedness="prepared"):
  assessment_result=None
  if promoted_to=="medicine cat apprentice" and cat.status in ("kitten","apprentice"):
    rec=_development_record(cat)
    beliefs=_justice_beliefs(cat)
    interested=rec.get("enjoys") in ("healing","herbs","herb knowledge","medicine","emotional support")
    if not interested:
      records=clangensim_data.setdefault("medicine_calling_v1",{})
      previous=records.get(cat.ID,{})
      if previous.get("moon")==game.clan.age and previous.get("response")=="refused":return
      refusal=max(.08,min(.65,(beliefs["courage"]+100-beliefs["tradition"])/250))
      leader=game.clan.leader
      forced=_survival_active(leader) and _survival_trait_label(leader) in ("strict","cruel","bloodthirsty","arrogant","ambitious") and random.random()<.65
      if not forced and random.random()<refusal:
        records[cat.ID]={"moon":game.clan.age,"response":"refused"}
        _dev_memory(cat,"Refused the medicine cat calling.","neutral")
        game.cur_events_list.append(Single_Event(f"{cat.name} refuses the medicine cat calling, insisting on choosing their own future.",["ceremony"],[cat.ID]))
        if cat.status=="kitten":return _original_survival_ceremony(self,cat,"apprentice",preparedness)
        return
      records[cat.ID]={"moon":game.clan.age,"response":"forced" if forced else "reluctant"}
      _dev_emotion(rec,stress=20 if forced else 12,happiness=-15 if forced else -8)
      if forced:
        _survival_change_relation(cat,leader,{"trust":-8,"dislike":5})
        game.cur_events_list.append(Single_Event(f"{leader.name} insists that {cat.name} must train as a medicine cat despite their wishes.",["ceremony"],[leader.ID,cat.ID]))
      _dev_memory(cat,"Accepted medicine training reluctantly under Clan pressure.","negative")
      game.cur_events_list.append(Single_Event(f"{cat.name} reluctantly accepts medicine training, but doubts this is the life they want.",["ceremony"],[cat.ID]))
  if promoted_to=="warrior" and _warrior_disqualified(cat):return
  if promoted_to in ("warrior","medicine cat","mediator") and cat.moons<(6 if clangensim_data.get("generations") else 8) and cat.status in ("newborn","kitten","apprentice","medicine cat apprentice","mediator apprentice"):return
  if cat.status in _TRAINING_PROMOTION and promoted_to==_TRAINING_PROMOTION[cat.status]:
    if cat.moons<(6 if clangensim_data.get("generations") else 8) or not _training_pass(cat) or cat.not_working() or "promotion delay" in _justice_restrictions(cat):return
    assessment_result="passed"
  leader = game.clan.leader
  if _survival_active(leader) and cat.status == "apprentice" and promoted_to == "warrior":
    trait = _survival_trait_label(leader)
    rel = leader.relationships.get(cat.ID)
    # A bounded delay, persisted per apprentice; never suppress graduation forever.
    delays = clangensim_data.setdefault("survival_graduation_delays", {})
    count = delays.get(cat.ID, 0)
    dislike = rel.dislike if rel else 0
    chance = 0.0
    if trait in ("cruel", "vengeful", "bloodthirsty") and dislike >= 30:
      chance = 0.65
    elif trait in ("strict", "perfectionist", "stubborn") and preparedness == "unprepared":
      chance = 0.35
    elif trait in ("arrogant", "jealous") and dislike >= 45:
      chance = 0.35
    maximum = game.config["graduation"]["max_apprentice_age"]["apprentice"]
    if count < 3 and cat.moons < maximum + 3 and random.random() < chance:
      delays[cat.ID] = count + 1
      if trait in ('cruel', 'vengeful', 'bloodthirsty', 'arrogant', 'jealous'):
        _survival_rep_add(leader, 'harsh')
      text = f"{leader.name} refuses to grant {cat.name} their warrior name, postponing the ceremony."
      game.cur_events_list.append(Single_Event(text, "ceremony", [leader.ID, cat.ID]))
      _survival_role_event(cat, leader, f"{cat.name} feels unfairly held back by {leader.name}.", {"trust": -4, "dislike": 4})
      return
  nursery_graduation=cat.status=="apprentice" and promoted_to=="warrior" and _parenthood_record(cat)["career"]=="nursery apprentice"
  if assessment_result and "dawn" not in clangensim_data:
    recent=clangensim_data.setdefault("recent_graduation_suffixes_v1",[])
    used={(str(c.name.prefix)+str(c.name.suffix)).lower() for c in Cat.all_cats.values() if c.ID!=cat.ID and not c.dead and not c.outside}
    used.update((str(cat.name.prefix)+suffix).lower() for suffix in recent[-8:])
    cat.name.suffix=_natural_suffix(cat.name.prefix,cat.name.suffix,used)
  previous_status=cat.status
  result=_original_survival_ceremony(self, cat, promoted_to, preparedness)
  if cat.status in _SURVIVAL_APPRENTICES and previous_status not in _SURVIVAL_APPRENTICES:
    clangensim_data.setdefault("apprenticeship_starts_v1",{})[cat.ID]=cat.moons
  if assessment_result and cat.status==promoted_to and "dawn" not in clangensim_data:
    recent=clangensim_data.setdefault("recent_graduation_suffixes_v1",[])
    recent.append(str(cat.name.suffix).lower())
    del recent[:-8]
  if nursery_graduation and cat.status=="warrior":
    parent=_parenthood_record(cat)
    parent["career"]="permanent queen" if cat.gender=="female" else "nursery caretaker"
    parent["training"]=0
    game.cur_events_list.append(Single_Event(f"{cat.name} graduates as a {parent['career']}.",["ceremony"],[cat.ID]))
  if "dawn" in clangensim_data and cat.status==promoted_to:
    if promoted_to in ("apprentice","medicine cat apprentice","mediator apprentice","kitten","newborn"):
      cat.name.specsuffix_hidden=not clangensim_data["dawn"].get("youngNamingEstablished",clangensim_data["dawn"].get("starNamingEstablished",False))
    elif promoted_to in ("warrior","medicine cat","mediator"):
      cat.name.suffix="";cat.name.specsuffix_hidden=True
  if assessment_result and cat.status==promoted_to:
    rec=_development_record(cat)
    retrain=rec.pop("retraining",None)
    if retrain:
      cat.name.suffix=retrain["suffix"]
      _dev_memory(cat,f"Completed retraining as {promoted_to}.","positive")
    if cat.moons<=11:
      _dev_memory(cat,f"Graduated exceptionally early at {cat.moons} moons.","positive")
  return result

type(events_class).ceremony = _survival_ceremony

_original_survival_perform_ceremonies = type(events_class).perform_ceremonies
def _survival_perform_ceremonies(self, cat):
  if clangensim_data.get("generations") and _training_member(cat) and cat.status in _TRAINING_PROMOTION and _early_graduation_eligible(cat) and _training_pass(cat) and not cat.not_working():
    previous=cat.status
    self.ceremony(cat,_TRAINING_PROMOTION[previous])
    if cat.status!=previous:return
    # Avoid a second ceremony attempt in the same moon after a delay.
    return
  if clangensim_data.get("generations") and game.clan.clan_settings.get("generations early apprenticeship",False) and _training_member(cat) and cat.status=="kitten" and (2 if game.clan.clan_settings.get("generations apprenticeship at two",False) else 3 if game.clan.clan_settings.get("generations apprenticeship at three",False) else 5 if game.clan.clan_settings.get("generations apprenticeship at five",False) else 4)<=cat.moons<6 and not cat.not_working():
    self.ceremony(cat,"apprentice")
    if cat.status=="apprentice":return
  leader=game.clan.leader
  if _survival_active(leader) and not clangensim_data.get("generations"):
    policy=clangensim_data.get("apprenticeship_law_v1")
    if not policy or policy.get("leader")!=leader.ID:
      previous=policy.get("age",6) if policy else 6
      trait=_survival_trait_label(leader)
      weights={"cruel":[2,4,8,16,30,40],"bloodthirsty":[1,3,6,15,25,50],"reckless":[0,0,0,5,20,75],"strict":[0,0,0,0,15,85]}.get(trait,[0,0,0,0,0,100])
      age=random.choices([1,2,3,4,5,6],weights=weights)[0]
      policy={"leader":leader.ID,"age":age}
      clangensim_data["apprenticeship_law_v1"]=policy
      if age!=previous:
        game.cur_events_list.append(Single_Event(f"{leader.name} establishes a Clan-wide law: all kits must begin apprenticeship at {age} moon{'s' if age!=1 else ''}.",["ceremony"],[leader.ID]))
        if age<6:_survival_rep_add(leader,"harsh")
    age=policy["age"]
    if _training_member(cat) and cat.status=="kitten" and age<=cat.moons<6:
      old_name=str(cat.name)
      self.ceremony(cat,"apprentice")
      if cat.status=="apprentice":
        game.cur_events_list.append(Single_Event(f"{old_name} begins training under the Clan's new apprenticeship law.",["ceremony"],[leader.ID,cat.ID]))
        _survival_role_event(cat,leader,f"{cat.name} feels pressured by the early apprenticeship law.",{"trust":-3,"comfortable":-3})
  return _original_survival_perform_ceremonies(self,cat)

type(events_class).perform_ceremonies = _survival_perform_ceremonies

_original_survival_deputy = type(events_class).check_and_promote_deputy
def _survival_choose_deputy(self):
  leader, deputy = game.clan.leader, game.clan.deputy
  if not _survival_active(leader) or (_survival_active(deputy) and deputy.status != "elder") or not game.clan.clan_settings.get("deputy"):
    return _original_survival_deputy(self)
  eligible = [c for c in Cat.all_cats_list if _survival_active(c) and c.status == "warrior" and not _warrior_disqualified(c) and not _queen_duty(c) and (c.apprentice or c.former_apprentices)]
  if not eligible:
    return _original_survival_deputy(self)
  weights = []
  trait = _survival_trait_label(leader)
  for c in eligible:
    weight = _survival_trait_factor(c, "deputy")
    if _survival_goal(c) in ("become deputy", "become leader"):
      weight *= 1.35
    if "respected" in _survival_reputation_labels(c) and trait not in ("cruel", "vengeful", "jealous", "arrogant"):
      weight *= 1.15
    rel = leader.relationships.get(c.ID)
    if rel:
      if trait in ("cruel", "arrogant", "jealous", "calculating", "vengeful"):
        weight *= max(0.1, 1 + (rel.platonic_like + rel.admiration - rel.dislike * 2) / 100)
      elif trait in ("wise", "responsible", "righteous", "careful", "strict"):
        weight *= 1 + rel.trust / 100 + c.experience / 200
      else:
        weight *= 1 + rel.trust / 200
    weights.append(weight)
  chosen = random.choices(eligible, weights=weights, k=1)[0]
  chosen.status_change("deputy")
  game.clan.deputy = chosen
  game.cur_events_list.append(Single_Event(f"{leader.name} chooses {chosen.name} as deputy, guided by their own priorities.", "ceremony", [leader.ID, chosen.ID]))

type(events_class).check_and_promote_deputy = _survival_choose_deputy

def _survival_role_events():
  if not _feature_enabled("career events"):return
  living = [c for c in Cat.all_cats.values() if _survival_active(c) and c.ID in game.clan.clan_cats and c.moons > 0]
  random.shuffle(living)
  count = 0
  for a in living:
    if count >= 3:
      break
    trait = _survival_trait_label(a)
    if random.random() >= 0.22:
      continue
    b = None
    changes = {}
    story = ""
    if a.status in ("leader", "deputy"):
      candidates = [c for c in living if c.ID != a.ID]
      if candidates:
        b = random.choice(candidates)
        if trait in ("cruel", "bloodthirsty", "arrogant", "vengeful"):
          story = f"{b.name} feels belittled by {a.name}'s harsh orders."
          changes = {"trust": -4, "dislike": 3}
        elif trait in ("compassionate", "wise", "protective", "diplomatic", "sincere", "loyal"):
          story = f"{b.name} appreciates how {a.name} listens to the Clan's concerns."
          changes = {"trust": 3, "admiration": 2}
        else:
          b = None
    elif a.status in ("medicine cat", "mediator"):
      candidates = [c for c in living if c.ID != a.ID and (a.status == "mediator" or c.not_working())]
      if candidates and trait in ("patient", "gentle", "empathetic", "compassionate", "wise", "diplomatic", "calm", "thoughtful"):
        b = random.choice(candidates)
        story = f"{b.name} feels supported by {a.name}'s patient attention."
        changes = {"trust": 3, "comfortable": 3}
      elif candidates and trait in ("cruel", "cold", "grumpy", "strict"):
        b = random.choice(candidates)
        story = f"{b.name} finds {a.name}'s manner difficult to deal with."
        changes = {"comfortable": -3, "dislike": 2}
    elif a.status == "elder":
      candidates = [c for c in living if c.status in ("kitten", "apprentice")]
      if candidates and trait in ("wise", "patient", "thoughtful", "loving", "playful"):
        b = random.choice(candidates)
        story = f"{b.name} enjoys hearing {a.name}'s stories about the Clan."
        changes = {"admiration": 3, "comfortable": 2}
    else:
      children = [c for c in living if c.status == "kitten" and a.ID in c.get_parents()]
      if children and trait in ("protective", "loving", "gentle", "patient", "devoted", "compassionate", "strict", "cruel", "cold", "independent"):
        b = random.choice(children)
        if trait in ("strict", "cruel", "cold", "independent"):
          story = f"{b.name} struggles to feel understood by their parent {a.name}."
          changes = {"comfortable": -2, "trust": -2}
        else:
          story = f"{b.name} feels safe spending time with their parent {a.name}."
          changes = {"trust": 3, "comfortable": 3}
    if b and changes:
      _survival_role_event(b, a, story, changes)
      if changes.get('trust', 0) < 0 or changes.get('dislike', 0) > 0:
        _survival_rep_add(a, 'conflict')
        if a.status in ('leader', 'deputy'):
          _survival_rep_add(a, 'harsh')
      elif changes.get('trust', 0) > 0 or changes.get('comfortable', 0) > 0:
        _survival_rep_add(a, 'helpful')
      count += 1

# Personal goals and earned reputations persist in the simulator save.
_SURVIVAL_GOALS = ("become leader", "become deputy", "raise a large family",
  "master a skill", "train three apprentices", "find true love",
  "live peacefully", "become respected", "protect the Clan", "no particular ambition",
  "become a medicine cat", "become a mediator", "become a warrior",
  "become a master hunter", "become a master fighter", "become a skilled healer",
  "become a skilled herbalist", "become an exceptional mentor", "become a skilled mediator",
  "become a beloved Clanmate", "become dependable", "make three close friends",
  "see their kits grow up", "meet their grandkits", "live to retirement",
  "master three skills", "become a master tracker", "become an excellent parent")
def _survival_goal_record(cat):
  import hashlib
  records = clangensim_data.setdefault("survival_ambitions", {})
  if cat.ID in records:
    return records[cat.ID]
  if cat.moons < 6 or cat.dead:
    return {}
  trait = _survival_trait_label(cat)
  pool = list(_SURVIVAL_GOALS)
  if trait in ("ambitious", "confident", "proud", "calculating", "competitive"):
    pool += ["become leader", "become deputy", "become respected"] * 3
  if trait in ("loving", "devoted", "gentle", "faithful", "protective"):
    pool += ["raise a large family", "find true love"] * 3
  if trait in ("disciplined", "perfectionist", "resourceful", "determined"):
    pool += ["master a skill", "train three apprentices"] * 3
  if trait in ("calm", "lonesome", "reserved", "independent", "patient"):
    pool += ["live peacefully", "no particular ambition"] * 3
  if trait in ("loyal", "bold", "fierce", "protective", "righteous"):
    pool += ["protect the Clan"] * 4
  if cat.status in ("medicine cat", "medicine cat apprentice", "mediator", "mediator apprentice", "elder", "leader"):
    pool = [g for g in pool if g not in ("become deputy", "become leader") or (g == "become leader" and cat.status == "leader")]
  if cat.no_kits:
    pool = [g for g in pool if g != "raise a large family"]
  if cat.no_mates:
    pool = [g for g in pool if g != "find true love"]
  # Only assign career goals compatible with the current career path.
  allowed_roles={
    "become a medicine cat":("medicine cat apprentice","medicine cat"),
    "become a mediator":("mediator apprentice","mediator"),
    "become a warrior":("apprentice","warrior","deputy","leader"),
    "become a master hunter":("apprentice","warrior","deputy","leader"),
    "become a master fighter":("apprentice","warrior","deputy","leader"),
    "become a master tracker":("apprentice","warrior","deputy","leader","medicine cat","medicine cat apprentice"),
    "become a skilled healer":("medicine cat apprentice","medicine cat"),
    "become a skilled herbalist":("medicine cat apprentice","medicine cat"),
    "become a skilled mediator":("mediator apprentice","mediator"),
    "become an exceptional mentor":("apprentice","warrior","deputy","leader","medicine cat","medicine cat apprentice","mediator","mediator apprentice")
  }
  pool=[g for g in pool if g not in allowed_roles or cat.status in allowed_roles[g]]
  if cat.no_kits and not cat.get_children():
    pool=[g for g in pool if g not in ("see their kits grow up","meet their grandkits","become an excellent parent")]
  if trait in ("loving","gentle","compassionate","devoted","protective"):
    pool += [g for g in pool if g in ("become a beloved Clanmate","see their kits grow up","meet their grandkits","become an excellent parent")]*2
  if trait in ("disciplined","perfectionist","resourceful","determined","ambitious"):
    pool += [g for g in pool if g in ("master three skills","become a master hunter","become a master fighter","become a skilled healer","become a skilled herbalist","become an exceptional mentor","become a skilled mediator","become a master tracker")]*2
  if trait in ("calm","patient","compassionate","loyal","faithful"):
    pool += [g for g in pool if g in ("become dependable","make three close friends","live to retirement","become a mediator")]*2
  key = game.clan.name + ":" + str(cat.ID) + ":ambition-v1"
  i = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % len(pool)
  record = {"goal": pool[i], "assigned": game.clan.age, "achieved": False}
  records[cat.ID] = record
  return record

def _survival_goal(cat):
  return _survival_goal_record(cat).get("goal", "")

def _survival_rep_record(cat):
  return clangensim_data.setdefault("survival_reputations", {}).setdefault(cat.ID, {})

def _survival_rep_add(cat, key, amount=1):
  record = _survival_rep_record(cat)
  record[key] = min(100, record.get(key, 0) + amount)

def _survival_peer_stats(cat):
  peers = [c for c in Cat.all_cats.values() if c.ID != cat.ID and _survival_active(c)
           and c.ID in game.clan.clan_cats and c.moons >= 6]
  rels = [c.relationships[cat.ID] for c in peers if cat.ID in c.relationships]
  if not rels:
    return 0, 0, 0, 0, 0
  n = len(rels)
  return n, sum(r.admiration for r in rels)/n, sum(r.trust for r in rels)/n, sum(r.platonic_like for r in rels)/n, sum(r.dislike for r in rels)/n

def _survival_reputation_labels(cat):
  record = clangensim_data.get("survival_reputations", {}).get(cat.ID, {})
  labels = []
  for key, label, threshold in (
      ("helpful", "dependable", 5), ("protective", "protector", 5),
      ("conflict", "troublemaker", 5), ("harsh", "tyrant", 5),
      ("teaching", "exceptional mentor", 8),("codebreaker","codebreaker",1),("codebreaker","repeat offender",3),("known_murderer","known murderer",1),("bully","bully",2),("traitor","traitor",1),("corrupt","corrupt leader",2),("fair_judgment","fair judge",4),("reformed","reformed",1),("defender","defender of the Code",1),("rebel","rebel",1)):
    if record.get(key, 0) >= threshold:
      labels.append(label)
  n, admiration, trust, like, dislike = _survival_peer_stats(cat)
  if n >= 2:
    if admiration >= 65: labels.append("respected")
    if like >= 65 and trust >= 55: labels.append("beloved")
    if trust <= 25 and dislike >= 45: labels.append("untrustworthy")
    if dislike >= 65: labels.append("feared")
  if len(cat.former_apprentices) >= 3:
    labels.append("experienced mentor")
  if cat.moons>=48 and n>=2 and admiration>=55 and trust>=55:
    labels.append("wise")
  return labels or ["not yet established"]

# All added goals use existing game statistics, not invented accomplishments.
_EXTRA_GOAL_SKILLS={
  "become a master hunter":("hunting",85),
  "become a master fighter":("combat",85),
  "become a skilled healer":("healing",85),
  "become a skilled herbalist":("herbs",85),
  "become an exceptional mentor":("teaching",85),
  "become a skilled mediator":("diplomacy",85),
  "become a master tracker":("tracking",85),
  "become an excellent parent":("kit care",80)
}
_EXTRA_GOAL_RANKS={
  "become a medicine cat":("medicine cat",),
  "become a mediator":("mediator",),
  "become a warrior":("warrior","deputy","leader"),
  "live to retirement":("elder",)
}
def _extra_goal_progress(cat,goal):
  if goal in _EXTRA_GOAL_SKILLS:
    skill,target=_EXTRA_GOAL_SKILLS[goal]
    value=_special_skill_record(cat)["points"][skill]
    name="parenting" if skill=="kit care" else skill
    return value>=target,f"{value:.1f}/{target} {name}"
  if goal in _EXTRA_GOAL_RANKS:
    return cat.status in _EXTRA_GOAL_RANKS[goal],f"Current rank: {cat.status}"
  if goal=="master three skills":
    n=sum(v>=100 for v in _special_skill_record(cat)["points"].values())
    return n>=3,f"{min(n,3)}/3 mastered skills"
  if goal=="become dependable":
    n=_survival_rep_record(cat).get("helpful",0)
    return n>=5,f"{min(n,5)}/5 helpful acts"
  if goal=="become a beloved Clanmate":
    n,admiration,trust,like,dislike=_survival_peer_stats(cat)
    return n>=2 and like>=65 and trust>=55,f"{n} peers; average like {like:.1f}/65, trust {trust:.1f}/55"
  if goal=="make three close friends":
    n=0
    for tid,rel in cat.relationships.items():
      other=rel.cat_to
      if tid==cat.ID or not _survival_active(other) or tid not in game.clan.clan_cats:continue
      reverse=other.relationships.get(cat.ID)
      if reverse and min(rel.platonic_like,reverse.platonic_like)>=65 and max(rel.dislike,reverse.dislike)<40:
        n+=1
    return n>=3,f"{min(n,3)}/3 mutual close friendships"
  if goal in ("see their kits grow up","meet their grandkits"):
    children=[Cat.all_cats.get(cid) for cid in cat.get_children()]
    if goal=="see their kits grow up":
      n=sum(_survival_active(c) and c.moons>=12 for c in children)
      return n>=1,f"{n} living grown kits (target 1)"
    ids={gid for child in children if child is not None for gid in child.get_children()}
    n=sum(_survival_active(Cat.all_cats.get(gid)) for gid in ids)
    return n>=1,f"{n} living grandkits (target 1)"
  return False,""

def _survival_goal_progress(cat):
  record = _survival_goal_record(cat)
  goal = record.get("goal", "")
  if not goal:
    return ""
  if record.get("achieved"):
    return "achieved"
  if goal == "become leader": return "deputy" if cat.status == "deputy" else "awaiting opportunity"
  if goal == "become deputy": return "eligible" if cat.status == "warrior" and (cat.apprentice or cat.former_apprentices) else "building experience"
  if goal == "raise a large family": return f"{min(5, len(cat.get_children()))}/5 kits"
  if goal == "train three apprentices": return f"{min(3, len(cat.former_apprentices))}/3 former apprentices"
  if goal == "master a skill":
    skill = getattr(cat.skills, "primary", None)
    best=max([skill.points if skill else 0]+list(_special_skill_record(cat)["points"].values()))
    return f"{best:.1f} skill points (target 100)"
  if goal == "find true love": return "has a mate" if cat.mate else "seeking a bond"
  if goal == "become respected": return "building admiration"
  if goal == "protect the Clan": return f"{min(5, _survival_rep_record(cat).get('protective', 0))}/5 protective acts"
  if goal == "live peacefully": return f"{min(12, record.get('peaceful', 0))}/12 peaceful moons"
  extra_done,extra_text=_extra_goal_progress(cat,goal)
  return extra_text or "no fixed goal"


# Context-sensitive native short events. Keep all native eligibility checks
# and consequences, then reweight eligible events using role-specific motives.
from scripts.events_module.generate_events import GenerateEvents as _BehaviorGenerate
from scripts.events_module.handle_short_events import HandleShortEvents as _BehaviorHandle

# Additional death narratives enter the existing event pool only after the
# engine rolls a death. No extra death checks or additional victims.
_original_death_event_dicts=_BehaviorGenerate.get_short_event_dicts
_DEATH_STORIES=(
  ("old_age","m_c passes away peacefully after settling down to rest following a long day.","m_c died peacefully of old age.",["senior"],["any"],["all_lives"]),
  ("old_age","As the camp wakes, the Clan discovers that m_c has slipped away during the night.","m_c died in their sleep from old age.",["senior"],["any"],["all_lives"]),
  ("old_age","m_c grows increasingly frail over several days before passing away in the comfort of the camp.","m_c succumbed to old age.",["senior"],["any"],["all_lives"]),
  ("old_age","m_c spends a final afternoon resting in the sunshine before quietly passing away.","m_c passed away from old age.",["senior"],["any"],["all_lives"]),
  ("old_age","The medicine cats remain beside m_c as their strength fades for the last time.","m_c died of old age.",["senior"],["any"],["all_lives"]),
  ("accident","m_c loses their footing on loose stones and dies after a terrible fall.","m_c died after falling on rocky ground.",["young adult","adult","senior adult"],["warrior","deputy","leader","medicine cat","mediator"],[]),
  ("accident","A heavy branch breaks overhead while m_c is passing beneath it. The Clan cannot save them.","m_c was killed by a falling branch.",["young adult","adult","senior adult"],["warrior","deputy","leader","medicine cat","mediator"],[]),
  ("accident","m_c is caught beneath a sudden collapse of earth while exploring a narrow bank.","m_c died in a bank collapse.",["young adult","adult","senior adult"],["warrior","deputy","leader","medicine cat","mediator"],[]),
  ("accident","m_c is badly injured trying to escape a startled wild animal and does not survive.","m_c died from injuries sustained while escaping a wild animal.",["young adult","adult","senior adult"],["warrior","deputy","leader","medicine cat"],[]),
  ("accident","m_c fails to return to camp after a short outing. A search reveals that they died in an accident on uneven ground.","m_c died in an accident outside camp.",["young adult","adult","senior adult"],["warrior","deputy","leader","medicine cat","mediator"],[])
)
def _death_story_dicts(file_path):
  base=_original_death_event_dicts(file_path)
  if not file_path.endswith("/death/general.json") or base is None:return base
  extra=[]
  for i,(kind,story,history,ages,ranks,tags) in enumerate(_DEATH_STORIES):
    extra.append({"event_id":f"survival_death_story_{i}","location":["any"],"season":["any"],
      "sub_type":["old_age"] if kind=="old_age" else [],"tags":tags,"weight":8,
      "event_text":story,"m_c":{"age":ages,"status":ranks,"dies":True},
      "history":[{"cats":["m_c"],"reg_death":history,"lead_death":"succumbed to old age" if kind=="old_age" else "died in an accident"}]})
  return list(base)+extra
_BehaviorGenerate.get_short_event_dicts=staticmethod(_death_story_dicts)
_original_behavior_filter=_BehaviorGenerate.filter_possible_short_events
_original_behavior_handle=_BehaviorHandle.handle_event
def _behavior_kind(event):
  text=(event.text or "").lower()
  if not event.r_c:return None
  if "r_c" in text and "encouraged" in text and ("fight" in text or "attack" in text):
    return ("reckless encouragement","r_c","m_c")
  # Explicit actor phrasing only; avoid attributing blame for accidents,
  # private murders, ambiguous prose, or events involving several actors.
  for kind,verbs in (
    ("hostile",("attacked","bullied","mocked","insulted","threatened","belittled")),
    ("supportive",("comforted","reassured","encouraged","helped","supported")),
    ("protective",("saved","rescued","protected","defended"))):
    for verb in verbs:
      if f"r_c {verb} m_c" in text or f"m_c was {verb} by r_c" in text:
        return kind,"r_c","m_c"
      if f"m_c {verb} r_c" in text or f"r_c was {verb} by m_c" in text:
        return kind,"m_c","r_c"
  return None
def _behavior_weight(kind,actor,target):
  trait=_survival_trait_label(actor)
  rel=actor.relationships.get(target.ID)
  dislike=rel.dislike if rel else 0
  trust=rel.trust if rel else 0
  like=rel.platonic_like if rel else 0
  jealousy=rel.jealousy if rel else 0
  if kind in ("hostile","reckless encouragement"):
    factor=_survival_trait_factor(actor,"conflict")
    if trait in ("cruel","bloodthirsty","vengeful","cold","bullying","reckless","fierce","arrogant"):factor*=2
    if trait in ("gentle","compassionate","empathetic","patient","calm","forgiving","loving","protective"):factor*=.15
    factor*=max(.12,1+dislike/45+jealousy/100-like/110-trust/160)
    if kind=="reckless encouragement" and trait in ("bold","daring","ambitious","strict","reckless"):factor*=1.5
  else:
    factor=_survival_trait_factor(actor,"warmth")
    if trait in ("gentle","compassionate","empathetic","protective","loyal","loving","patient"):factor*=1.6
    if trait in ("cruel","bloodthirsty","vengeful","cold"):factor*=.45
    factor*=max(.15,1+like/90+trust/110-dislike/85)
  return max(.05,min(5,factor))
def _behavior_filter(Cat_class,possible_events,cat,random_cat,other_clan,freshkill_active,freshkill_trigger_factor,sub_types=None):
  eligible=_original_behavior_filter(Cat_class,possible_events,cat,random_cat,other_clan,freshkill_active,freshkill_trigger_factor,sub_types)
  if not random_cat or not _survival_active(random_cat) or not _survival_active(cat):return eligible
  weighted=[]
  for event in eligible:
    spec=_behavior_kind(event)
    if not spec:
      weighted.append(event)
      continue
    kind,actor_code,_=spec
    actor,target=(random_cat,cat) if actor_code=="r_c" else (cat,random_cat)
    factor=_behavior_weight(kind,actor,target)
    whole=int(factor)
    weighted.extend([event]*whole)
    if random.random()<factor-whole:weighted.append(event)
  return weighted
_BehaviorGenerate.filter_possible_short_events=staticmethod(_behavior_filter)
def _behavior_handle(self,*args,**kwargs):
  # Snapshot only existing directed relationships of the two supplied cats.
  main=args[1] if len(args)>1 else kwargs.get("main_cat")
  other=args[2] if len(args)>2 else kwargs.get("random_cat")
  before=_event_rel_snapshot([main,other])
  old_events={id(e) for e in game.cur_events_list}
  result=_original_behavior_handle(self,*args,**kwargs)
  event=getattr(self,"chosen_event",None)
  if event is None or not main or not other:return result
  spec=_behavior_kind(event)
  if not spec:return result
  created=[e for e in game.cur_events_list if id(e) not in old_events and main.ID in (e.cats_involved or []) and other.ID in (e.cats_involved or [])]
  if not created:return result
  kind,actor_code,_=spec
  actor,target=(other,main) if actor_code=="r_c" else (main,other)
  if not _survival_active(actor) or actor.ID not in game.clan.clan_cats:return result
  event_out=created[-1]
  rep=_survival_rep_record(actor)
  old_rep=dict(rep)
  if kind in ("hostile","reckless encouragement"):
    _justice_incident(actor,target,kind)
    _survival_rep_add(actor,"conflict",2 if kind=="reckless encouragement" else 1)
    if actor.status in ("leader","deputy"):_survival_rep_add(actor,"harsh")
    if _survival_active(target):
      _dev_emotion(_development_record(target),stress=5,happiness=-4)
      # Native events often already change the injured cat's relationship.
      # Only supply missing effects; never double an existing native change.
      current=target.relationships.get(actor.ID)
      prior=before.get((target.ID,actor.ID))
      changes={}
      for stat,delta in (("dislike",5),("trust",-5),("comfortable",-3)):
        if prior is not None and current is not None and getattr(current,stat)==prior[_EVENT_STATS.index(stat)]:
          changes[stat]=delta
      if changes:_survival_change_relation(target,actor,changes)
      _dev_memory(target,f"{actor.name} encouraged a fight that left them injured." if kind=="reckless encouragement" else f"Had a serious conflict with {actor.name}.","negative")
      # Close friends and family of the injured cat may lose trust in the
      # instigator, but limit the ripple to two directly connected cats.
      if kind=="reckless encouragement":
        witnesses=[]
        for c in Cat.all_cats.values():
          if c.ID in (actor.ID,target.ID) or not _survival_active(c) or c.ID not in game.clan.clan_cats:continue
          rel=c.relationships.get(target.ID)
          if rel and rel.platonic_like>=70 and rel.trust>=50:witnesses.append(c)
        for c in sorted(witnesses,key=lambda c:c.relationships[target.ID].platonic_like,reverse=True)[:2]:
          changes=_survival_change_relation(c,actor,{"trust":-2,"dislike":2})
          if changes:game.cur_events_list.append(Single_Event(f"{c.name} is upset by {actor.name}'s role in {target.name}'s injury. ("+", ".join(changes)+")","relation",[c.ID,actor.ID,target.ID]))
  else:
    _survival_rep_add(actor,"protective" if kind=="protective" else "helpful")
    if _survival_active(target):
      _dev_emotion(_development_record(target),happiness=3,stress=-3)
      current=target.relationships.get(actor.ID)
      prior=before.get((target.ID,actor.ID))
      changes={}
      for stat,delta in (("trust",3),("comfortable",2)):
        if prior is not None and current is not None and getattr(current,stat)==prior[_EVENT_STATS.index(stat)]:changes[stat]=delta
      if changes:_survival_change_relation(target,actor,changes)
  after=_event_rel_snapshot([main,other])
  effects=[]
  for (aid,bid),values in after.items():
    if (aid,bid) not in before:continue
    diffs=[f"{new-old:+g} {_EVENT_LABELS.get(k,k)}" for k,old,new in zip(_EVENT_STATS,before[(aid,bid)],values) if new!=old]
    if diffs:effects.append(f"{Cat.all_cats[aid].name} → {Cat.all_cats[bid].name}: "+", ".join(diffs))
  rep_changes=[f"+{v-old_rep.get(k,0)} {k}" for k,v in rep.items() if v>old_rep.get(k,0)]
  if rep_changes:effects.append(f"{actor.name} reputation: "+", ".join(rep_changes))
  if effects:event_out.text=event_out.text.rstrip()+" ("+"; ".join(effects)+")"
  return result
_BehaviorHandle.handle_event=_behavior_handle


# Persistent justice records and political beliefs.
_JUSTICE_CODE={"disrespect":1,"neglect duties":1,"disobey orders":1,"waste prey":1,"bullying":2,"steal prey":2,"neglect kits":2,"abandon patrol":2,"trespass":2,"abuse authority":3,"deliberate injury":3,"neglect medical care":3,"reveal secrets":3,"betrayal":4,"attempted murder":4,"murder":4}
def _justice_state():
  return clangensim_data.setdefault("justice_v1",{"mode":"automatic","cases":[],"beliefs":{},"politics":{},"lastMoon":-1})
def _justice_adults():
  return [c for c in Cat.all_cats.values() if _training_member(c) and c.moons>=14]
def _justice_beliefs(c):
  import hashlib
  records=_justice_state()["beliefs"]
  if c.ID not in records:
    rng=random.Random(int(hashlib.sha256((game.clan.name+":"+c.ID+":beliefs").encode()).hexdigest()[:16],16))
    b={k:rng.randint(30,70) for k in ("justice","loyalty","mercy","tradition","ambition","courage")}
    mods={"wise":{"justice":25,"mercy":15},"compassionate":{"mercy":30,"justice":15},"strict":{"tradition":30,"justice":15,"mercy":-20},"righteous":{"justice":30,"tradition":20},"loyal":{"loyalty":30},"protective":{"loyalty":15,"justice":15,"courage":20},"cruel":{"mercy":-30,"justice":-15},"bloodthirsty":{"mercy":-35,"courage":25},"vengeful":{"mercy":-25,"justice":10},"cold":{"mercy":-20},"ambitious":{"ambition":35},"rebellious":{"tradition":-30,"courage":20},"nervous":{"courage":-30},"shy":{"courage":-20},"bold":{"courage":30},"forgiving":{"mercy":30}}
    for k,v in mods.get(_survival_trait_label(c),{}).items():b[k]=max(0,min(100,b[k]+v))
    records[c.ID]=b
  return records[c.ID]
def _justice_bond(a,b):
  rel=a.relationships.get(b.ID) if a and b else None
  return (rel.platonic_like+rel.trust+rel.admiration+rel.romantic_love-2*rel.dislike)/4 if rel else 0
def _justice_event(text,ids,major=False):
  game.cur_events_list.append(Single_Event(text,["clan","justice"]+(["major_consequence"] if major else []),[i for i in ids if i]))
def _justice_create(a,b,offense,origin,visibility="secret",witness=None,guilty=True):
  cases=_justice_state()["cases"]
  old=next((c for c in cases if c["id"]==origin),None)
  if old:return old
  beliefs=_justice_beliefs(a)
  score=.45*beliefs["mercy"]+.25*beliefs["justice"]+.3*max(-20,_justice_bond(a,b))
  c={"id":origin,"actor":a.ID,"actorName":str(a.name),"victim":b.ID if b else None,"victimName":str(b.name) if b else None,"offense":offense,"severity":_JUSTICE_CODE[offense],"moon":game.clan.age,"visibility":visibility,"witnesses":[witness.ID] if witness else [],"guilty":guilty,"remorse":("regrets it" if score>=57 else "conflicted" if score>=36 else "no remorse") if guilty else "not applicable","status":"unresolved","evidence":65 if guilty and witness else 25,"punishment":None,"until":None,"publicApplied":False,"reformed":False}
  c["rankAtOffense"]=a.status
  cases.append(c)
  return c
def _justice_public(c,native=False):
  c["visibility"]="public"
  if c["status"]=="unresolved":c["status"]="reported"
  if c["publicApplied"]:return
  c["publicApplied"]=True
  a=Cat.all_cats.get(c["actor"]);v=Cat.all_cats.get(c["victim"])
  if not a:return
  if c["guilty"]:
    _survival_rep_add(a,"codebreaker")
    if c["offense"]=="murder":_survival_rep_add(a,"known_murderer")
    if c["offense"]=="bullying":_survival_rep_add(a,"bully")
    if c["offense"]=="betrayal":_survival_rep_add(a,"traitor")
    if not native:
      for peer in _justice_adults():
        if peer.ID==a.ID:continue
        impact=max(1,round(c["severity"]*(.8+_justice_beliefs(peer)["justice"]/100)+max(0,_justice_bond(peer,v))/30-max(0,_justice_bond(peer,a))/40))
        _survival_change_relation(peer,a,{"trust":-impact,"dislike":impact,"admiration":-max(1,impact//2)})
    _justice_event(f"The Clan learns of {a.name}'s {c['offense']}.",[a.ID,c["victim"]],c["severity"]>=3)
  else:_justice_event(f"An accusation of {c['offense']} is made against {a.name}; guilt is not established.",[a.ID])
def _justice_sync():
  admitted=set(clangensim_data.get("recruitment_members",[]))
  for a in list(Cat.all_cats.values()):
    if a.ID not in admitted:continue
    for h in (History.get_murders(a) or {}).get("is_murderer",[]):
      v=Cat.all_cats.get(h.get("victim"))
      if not v:continue
      c=_justice_create(a,v,"murder",f"murder:{a.ID}:{v.ID}:{h.get('moon')}")
      c["moon"]=h.get("moon",c["moon"])
      if h.get("revealed"):
        if not h.get("revealed_by"):
          c["evidence"]=100;_justice_public(c,True)
        elif c["visibility"]=="secret":
          c["visibility"]="private";c["witnesses"]=[h["revealed_by"]];c["evidence"]=80
def _justice_incident(a,b,kind):
  if not _feature_enabled("justice system"):return
  if not _training_member(a) or not _training_member(b):return
  offense="abuse authority" if kind=="reckless encouragement" and a.status in ("leader","deputy") else "deliberate injury" if kind=="reckless encouragement" else "bullying"
  _justice_create(a,b,offense,f"incident:{game.clan.age}:{a.ID}:{b.ID}:{offense}","private",b)
def _justice_proven_murder(c):
  # Only publicly established murder is subject to the mandatory severe sentence.
  return c["offense"]=="murder" and c["visibility"]=="public" and c["evidence"]>=70 and c["guilty"]

# Sentences have a perceived severity; individual Clanmates may disagree.
_JUSTICE_WEIGHT={"dismiss":0,"warning":1,"reprimand":1,"mediation":1.5,"extra duties":2,"supervised patrols":2,"mentor restriction":2.5,"promotion delay":2.5,"camp restriction":3,"demotion":4,"remove leader":5,"exile":6}

def _justice_victim_ties(peer,v):
  if not v:return False,0
  rel=peer.relationships.get(v.ID)
  reverse=v.relationships.get(peer.ID)
  bond=max([0]+[max(r.platonic_like,r.romantic_love,r.trust) for r in (rel,reverse) if r])
  family=(v.ID in peer.mate or peer.ID in v.mate or v.ID in peer.previous_mates or
          v.ID in peer.get_parents() or v.ID in peer.get_children() or
          peer.is_sibling(v) or v.ID in peer.adoptive_parents or peer.ID in v.adoptive_parents)
  return family,bond

def _justice_murder_grudges():
  # Persistent individual grievances, including cases predating this patch.
  # Public established murders only: no secret player knowledge leaks.
  for case in list(_justice_state()["cases"]):
    if not _justice_proven_murder(case):continue
    a=Cat.all_cats.get(case["actor"]);v=Cat.all_cats.get(case["victim"])
    if not _training_member(a) or not v:continue
    records=case.setdefault("murderGrudges",{})
    weight=_JUSTICE_WEIGHT.get(case.get("punishment"),0)
    for peer in _justice_adults():
      if peer.ID==a.ID:continue
      b=_justice_beliefs(peer);family,bond=_justice_victim_ties(peer,v)
      closeness=max(70 if family else 0,bond)
      offender_bond=max(0,_justice_bond(peer,a))
      rec=records.get(peer.ID)
      if rec is None:
        if not family and bond<60 and b["justice"]<60:continue
        anger=18+closeness*.55+b["justice"]*.24-b["mercy"]*.20-offender_bond*.18
        anger+=max(0,4-weight)*5
        if case["remorse"]=="regrets it":anger-=8
        anger=round(max(0,min(100,anger)))
        rec={"anger":anger,"family":family,"bond":bond,"lastMoon":-1,"lastAction":game.clan.age-4}
        records[peer.ID]=rec
        impact=round(anger*.38)
        _survival_change_relation(peer,a,{"trust":-impact,"platonic_like":-impact//2,"dislike":impact,"admiration":-impact//2})
        _dev_memory(peer,f"Learned of {v.name}'s murder by {a.name}; struggles with the consequences.","negative")
        if family or bond>=70:
          _dev_emotion(_development_record(peer),grief=12,stress=8)
          _justice_event(f"{peer.name} cannot easily forgive {a.name} for taking {v.name}'s life.",[peer.ID,a.ID,v.ID],True)
      if rec["lastMoon"]==game.clan.age:continue
      rec["lastMoon"]=game.clan.age
      # Unresolved injustice sustains resentment; remorse and meaningful
      # accountability permit slow recovery, not instant forgiveness.
      gap=max(0,_justice_preference(peer,case)-weight)
      if gap>=2:
        floor=min(85,15+closeness*.45+b["justice"]*.25)
        rec["anger"]=round(min(100,max(floor,rec["anger"]+random.choice([-1,0,1,2]))))
      else:
        recovery=2 if case["remorse"]=="regrets it" else 1
        rec["anger"]=max(0,rec["anger"]-recovery)
      if rec["anger"]>=60 and gap>=2 and random.random()<.35:
        _survival_change_relation(peer,a,{"trust":-2,"dislike":2})
      if rec["anger"]<55 or game.clan.age-rec["lastAction"]<4:continue
      if random.random()>=min(.22,rec["anger"]/500):continue
      rec["lastAction"]=game.clan.age
      if b["courage"]>=55:
        _justice_event(f"{peer.name} demands accountability from {a.name} for {v.name}'s death.",[peer.ID,a.ID,v.ID],True)
      else:
        _justice_event(f"{peer.name} still quietly resents {a.name} over {v.name}'s death.",[peer.ID,a.ID,v.ID])
      # Rare independent retaliation; a new offense has its own consequences.
      if (family or bond>=70) and rec["anger"]>=80 and b["courage"]>=60 and b["mercy"]<=40 and random.random()<.12:
        if a.status=="leader":game.clan.leader_lives=max(0,game.clan.leader_lives-1)
        a.die()
        msg=f"{peer.name} takes revenge for {v.name}; {a.name} "+("dies." if a.dead else "loses a life.")
        History.add_death(a,death_text=msg)
        new=_justice_create(peer,a,"murder" if a.dead else "attempted murder",f"revenge:{game.clan.age}:{peer.ID}:{a.ID}","public")
        new["evidence"]=100;_justice_public(new)
        _justice_event(msg,[peer.ID,a.ID,v.ID],True)
        rec["anger"]=max(0,rec["anger"]-20)
        break

def _justice_preference(peer,c):
  a=Cat.all_cats.get(c["actor"]);v=Cat.all_cats.get(c["victim"])
  b=_justice_beliefs(peer)
  victim=max(0,_justice_bond(peer,v));accused=_justice_bond(peer,a)
  if c["offense"]=="murder":
    family,bond=_justice_victim_ties(peer,v)
    victim=max(victim,70 if family else 0,bond)
  severity=c["severity"]+(1.2 if c["offense"]=="murder" else 0)
  expected=severity+(b["justice"]-50)/35+(b["tradition"]-50)/90-(b["mercy"]-50)/40+victim/45-accused/48
  expected-=.7 if c["remorse"]=="regrets it" else 0
  if c["evidence"]<70:expected-=(70-c["evidence"])/16
  return max(0,min(6,expected))

def _justice_verdict_reactions(c,emit=False):
  if c["visibility"]!="public" or not c.get("punishment") or c["status"] not in ("completed","dismissed","sentenced"):return []
  a=Cat.all_cats.get(c["actor"]);weight=_JUSTICE_WEIGHT.get(c["punishment"],0)
  rows=[]
  for peer in _justice_adults():
    if peer.ID in (c["actor"],c.get("judgeID")):continue
    expected=_justice_preference(peer,c);gap=expected-weight
    b=_justice_beliefs(peer)
    stance="too lenient" if gap>=1.15 else "too harsh" if gap<=-1.5 else "accepts verdict"
    rows.append({"cat":_org_ref(peer),"stance":stance,"anger":round(max(0,min(100,abs(gap)*20))) if stance!="accepts verdict" else 0,"preferredSeverity":round(expected,1),"courage":b["courage"]})
  return rows

def _justice_apply_verdict_reactions():
  for c in _justice_state()["cases"]:
    if c.get("verdictReacted")==c.get("punishment") and c.get("verdictReacted") is not None:continue
    rows=_justice_verdict_reactions(c)
    if not rows:continue
    c["verdictReacted"]=c["punishment"]
    a=Cat.all_cats.get(c["actor"])
    judge=Cat.all_cats.get(c.get("judgeID"))
    leader=game.clan.leader
    angry=[r for r in rows if r["stance"]=="too lenient" and r["anger"]>=35]
    harsh=[r for r in rows if r["stance"]=="too harsh" and r["anger"]>=35]
    for r in angry:
      peer=Cat.all_cats[r["cat"]["id"]]
      if a and _training_member(a):
        impact=max(1,round(r["anger"]/12))
        _survival_change_relation(peer,a,{"trust":-impact,"dislike":impact,"admiration":-max(1,impact//2)})
      if judge and judge.ID!=peer.ID and judge.ID!=c["actor"] and _training_member(judge):
        _survival_change_relation(peer,judge,{"trust":-max(1,round(r["anger"]/20)),"dislike":2})
    for r in harsh:
      peer=Cat.all_cats[r["cat"]["id"]]
      if judge and judge.ID!=peer.ID and _training_member(judge):
        _survival_change_relation(peer,judge,{"trust":-max(1,round(r["anger"]/20)),"dislike":2})
    if angry:
      outspoken=[r for r in angry if r["courage"]>=55]
      names=", ".join(r["cat"]["name"] for r in (outspoken or angry)[:3])
      _justice_event(f"{names} "+("openly protest" if outspoken else "quietly resent")+f" the {c['punishment']} given to {c['actorName']} for {c['offense']}.",[c["actor"]]+[r["cat"]["id"] for r in angry[:3]],c["severity"]>=3)
    if harsh:
      names=", ".join(r["cat"]["name"] for r in harsh[:3])
      _justice_event(f"{names} believe the punishment of {c['actorName']} was too harsh.",[c["actor"]]+[r["cat"]["id"] for r in harsh[:3]],c["severity"]>=3)
    # No automatic retrial: the political system responds to sustained dissent.
    if leader and leader.ID==c["actor"] and angry:
      p=_justice_state()["politics"].setdefault(leader.ID,{"stage":0,"oppositionMoons":0,"cooldown":0})
      if len(angry)/max(1,len(rows))>=.30:p["oppositionMoons"]=max(1,p["oppositionMoons"])

def _justice_options(c):
  a=Cat.all_cats.get(c["actor"])
  if not a:return ["dismiss"]
  if c["severity"]<=2:return ["dismiss","warning","reprimand","extra duties","mediation"]
  options=["dismiss","reprimand","supervised patrols","mentor restriction","camp restriction","mediation"]
  if a.status in _SURVIVAL_APPRENTICES:options.append("promotion delay")
  if a.status in ("deputy","medicine cat","mediator"):options.append("demotion")
  if c["severity"]==4:options.append("exile")
  if a.status=="leader":options.append("remove leader")
  return options
def _justice_remove(a,exile=False):
  clan=game.clan;old=a.status
  if old=="leader":
    a.status_change("elder");clan.leader_lives=0
  elif old in ("deputy","medicine cat","mediator"):a.status_change("warrior")
  if exile:
    a.no_kits=True;a.no_mates=True;a.exile()
  if old=="leader" and _training_member(clan.deputy) and clan.deputy.status=="deputy":
    successor=clan.deputy;clan.deputy=None;clan.new_leader(successor)
    _justice_event(f"{successor.name} succeeds the former leader.",[successor.ID,a.ID],True)
def _justice_judge(c,decision=None):
  a=Cat.all_cats.get(c["actor"])
  if not _training_member(a):c["status"]="closed";return
  judge=game.clan.leader
  if not _training_member(judge) or judge.ID==a.ID:
    candidates=[p for p in _justice_adults() if p.ID!=a.ID]
    judge=max(candidates,key=lambda p:_justice_beliefs(p)["justice"],default=None)
  if not judge:return
  b=_justice_beliefs(judge);bond=_justice_bond(judge,a);options=_justice_options(c)
  if decision is None:
    harsh=c["severity"]+(b["tradition"]-b["mercy"])/40-bond/100-(.6 if c["remorse"]=="regrets it" else 0)
    if c["evidence"]<55 or (bond>55 and b["justice"]<55 and random.random()<.35):decision="dismiss"
    elif _justice_proven_murder(c):
      preferred=_justice_preference(judge,c)+random.uniform(-.85,.85)
      # Loyalty to a leader and fear of challenging them can bias the verdict.
      if a.status=="leader":
        preferred-=max(0,b["loyalty"]-50)/35+max(0,55-b["courage"])/30
      if preferred>=5.4:decision="exile"
      elif preferred>=4.1 and "remove leader" in options:decision="remove leader"
      elif preferred>=3.6 and "demotion" in options:decision="demotion"
      elif preferred>=2.9:decision="camp restriction"
      elif preferred>=1.9:decision="supervised patrols"
      else:decision="reprimand"
    elif c["severity"]==4 and harsh>=3.3:decision="remove leader" if a.status=="leader" and b["mercy"]>=55 else "exile"
    elif harsh>=3 and "demotion" in options:decision="demotion"
    elif harsh>=2.5:decision="supervised patrols" if "supervised patrols" in options else "mediation"
    elif harsh>=1.5:decision="extra duties" if "extra duties" in options else "reprimand"
    else:decision="warning" if "warning" in options else "reprimand"
  if decision not in options:raise ValueError("Invalid punishment")
  c["punishment"]=decision;c["status"]="dismissed" if decision=="dismiss" else "sentenced"
  c["judgeID"]=judge.ID
  c.pop("verdictReacted",None)
  durations={"extra duties":2,"mediation":2,"supervised patrols":2,"mentor restriction":4,"promotion delay":2,"camp restriction":2}
  c["until"]=game.clan.age+durations[decision] if decision in durations else None
  if decision in ("warning","reprimand"):c["status"]="completed"
  if decision in ("demotion","remove leader","exile"):
    _justice_remove(a,decision=="exile")
    c["status"]="completed"
  if (decision=="dismiss" and c["guilty"] and c["evidence"]>=70) or (decision!="dismiss" and not c["guilty"]):
    _survival_rep_add(judge,"corrupt")
    for p in _justice_adults():
      if p.ID!=judge.ID and _justice_beliefs(p)["justice"]>=55:_survival_change_relation(p,judge,{"trust":-5,"dislike":3})
  elif decision!="dismiss":_survival_rep_add(judge,"fair_judgment")
  if decision!="dismiss":
    _dev_memory(a,f"Received {decision} for {c['offense']}.","negative");_dev_emotion(_development_record(a),stress=5,happiness=-3)
  _justice_event(f"{judge.name} decides on {decision} for {c['actorName']}'s {c['offense']} case.",[judge.ID,a.ID],c["severity"]>=3)
def _justice_restrictions(a):
  if not _feature_enabled('justice system'):return []
  return [c["punishment"] for c in _justice_state()["cases"] if c["actor"]==a.ID and c["status"]=="sentenced" and c["until"] is not None and c["until"]>game.clan.age]
def _justice_duty_offenses(a):
  if a.status=="elder" or a.not_working() or _queen_duty(a):return []
  restrictions=_justice_restrictions(a)
  options=["neglect duties","disobey orders"]
  if a.status in ("leader","deputy","warrior","apprentice","medicine cat","medicine cat apprentice") and "camp restriction" not in restrictions:
    options.append("abandon patrol")
  return options

def _justice_review_legacy_duties():
  # Old generated cases did not record the rank at the time of the alleged
  # offense. Close unadjudicated elder duty cases as unsupported, not as guilt.
  for c in _justice_state()["cases"]:
    if not c["id"].startswith("generated:") or c["offense"] not in ("abandon patrol","neglect duties","disobey orders"):continue
    if c["status"] not in ("unresolved","reported","awaiting decision"):continue
    a=Cat.all_cats.get(c["actor"])
    if not a or c.get("rankAtOffense",a.status)!="elder":continue
    c["status"]="closed";c["punishment"]=None;c["until"]=None
    c["reviewNote"]="Duty allegation withdrawn: retired elders are exempt, and no eligible duty assignment was recorded."
    _justice_event(f"The Clan withdraws the unsupported {c['offense']} allegation against {c['actorName']}; elders are exempt from regular duties.",[a.ID],False)

def _justice_generate():
  if random.random()>=.03*_difficulty_factor():return
  adults=_justice_adults()
  if len(adults)<2:return
  a=random.choices(adults,weights=[max(.1,(110-_justice_beliefs(c)["justice"])*_survival_trait_factor(c,"conflict")) for c in adults])[0]
  others=[c for c in adults if c.ID!=a.ID]
  v=random.choices(others,weights=[max(.1,1-_justice_bond(a,c)/60) for c in others])[0]
  b=_justice_beliefs(a)
  options=["disrespect","waste prey","steal prey","trespass"]+_justice_duty_offenses(a)
  if a.status in ("leader","deputy"):options+=["abuse authority"]
  if a.status=="medicine cat" and not a.not_working() and v.not_working():options+=["neglect medical care"]
  kits=[Cat.all_cats.get(cid) for cid in a.get_children()];kits=[k for k in kits if _training_member(k) and k.moons<6]
  if kits:options+=["neglect kits"]
  if b["loyalty"]<40:options+=["reveal secrets","betrayal"]
  if _survival_trait_label(a) in ("cruel","cold","bullying","vengeful"):options+=["bullying"]
  offense=random.choice(options)
  if offense=="neglect kits":v=random.choice(kits)
  false=_survival_trait_label(a) in ("jealous","cunning","vengeful") and random.random()<.08
  if false and (v.moons<14 or (offense in ("abandon patrol","neglect duties","disobey orders") and offense not in _justice_duty_offenses(v))):false=False
  if false:a,v=v,a
  c=_justice_create(a,v,offense,f"generated:{game.clan.age}:{a.ID}","private",v,guilty=not false)
  if not false:_survival_change_relation(v,a,{"trust":-3,"dislike":3})
def _justice_process():
  s=_justice_state();moon=game.clan.age
  for c in s["cases"]:
    a=Cat.all_cats.get(c["actor"]);v=Cat.all_cats.get(c["victim"])
    if c["status"]=="sentenced" and c["until"] is not None and moon>=c["until"]:
      c["status"]="completed"
      if _training_member(a) and c["remorse"]=="regrets it":
        c["reformed"]=True;_survival_rep_add(a,"reformed")
        if _training_member(v):_survival_change_relation(v,a,{"trust":3,"dislike":-3})
        _justice_event(f"{a.name} completes their punishment and tries to rebuild trust.",[a.ID])
      continue
    if c["status"] in ("dismissed","closed","completed","sentenced"):continue
    if not _training_member(a):c["status"]="closed";continue
    if c["status"]=="awaiting decision" and s["mode"]=="automatic":c["status"]="reported"
    if c["status"]=="awaiting decision" and s["mode"]=="hybrid" and c["severity"]<3:c["status"]="reported"
    if c["visibility"]=="secret":continue
    if c["visibility"]=="private":
      witnesses=[Cat.all_cats.get(cid) for cid in c["witnesses"]]
      confession=c["remorse"]=="regrets it" and random.random()<.08
      report=any(random.random()<max(.02,min(.65,(_justice_beliefs(w)["justice"]+_justice_beliefs(w)["courage"]-max(0,_justice_bond(w,a)))/250)) for w in witnesses if _training_member(w))
      if confession or report:
        c["evidence"]=max(c["evidence"],90 if confession else 70 if c["guilty"] else 35);_justice_public(c)
      continue
    if c["status"]=="reported":
      if s["mode"]=="manual" or (s["mode"]=="hybrid" and c["severity"]>=3):c["status"]="awaiting decision"
      else:_justice_judge(c)
def _justice_politics(advance=False):
  if not _feature_enabled('clan politics') or not _feature_enabled('justice system'):return {'leader':None,'approval':None,'stage':0,'members':[],'oppositionMoons':0}
  s=_justice_state();leader=game.clan.leader
  if not _training_member(leader):return {"leader":None,"approval":None,"stage":0,"members":[],"oppositionMoons":0}
  p=s["politics"].setdefault(leader.ID,{"stage":0,"oppositionMoons":0,"cooldown":0})
  public=[c for c in s["cases"] if c["actor"]==leader.ID and c["visibility"]=="public" and c["guilty"]]
  severity=sum(c["severity"]*(.35 if c["reformed"] else 1) for c in public)
  rep=_survival_rep_record(leader);members=[]
  for c in _justice_adults():
    if c.ID==leader.ID:continue
    b=_justice_beliefs(c);rel=c.relationships.get(leader.ID)
    loss=sum(max(0,_justice_bond(c,Cat.all_cats.get(x["victim"])))/12 for x in public)
    score=55+_justice_bond(c,leader)*.55+(b["loyalty"]-50)*.25-severity*(1+b["justice"]/50)-loss-rep.get("corrupt",0)*3-(rel.dislike*.25 if rel else 0)
    # Per-cat anger at inadequate punishment, not a universal murder penalty.
    for case in public:
      if case.get("punishment") and case["status"] in ("completed","dismissed","sentenced"):
        gap=_justice_preference(c,case)-_JUSTICE_WEIGHT.get(case["punishment"],0)
        score-=max(0,gap)*5*(.65+b["justice"]/100)
    if game.clan.freshkill_pile and not game.clan.freshkill_pile.clan_has_enough_food():score-=4
    score=round(max(0,min(100,score)))
    grievance=max((x.get("murderGrudges",{}).get(c.ID,{}).get("anger",0) for x in public),default=0)
    score=max(0,score-round(grievance*.42))
    members.append({"grievance":grievance,"cat":_org_ref(c),"approval":score,"stance":"supporter" if score>=65 else "opposition" if score<=35 else "neutral","influence":2 if c.status in ("deputy","medicine cat","elder") else 1})
  total=sum(x["influence"] for x in members);opp=sum(x["influence"] for x in members if x["stance"]=="opposition");ratio=opp/max(1,total)
  approval=round(sum(x["approval"] for x in members)/len(members)) if members else 50
  if advance:
    entrenched=any(m.get("grievance",0)>=65 and m["stance"]=="opposition" for m in members)
    threshold=.20 if entrenched else .30
    p["oppositionMoons"]=p["oppositionMoons"]+1 if ratio>=threshold else max(0,p["oppositionMoons"]-(1 if not entrenched or game.clan.age%3==0 else 0))
    desired=min(6,p["oppositionMoons"]) if ratio>=threshold else min(p["stage"],2) if entrenched else min(6,p["oppositionMoons"])
    if desired>p["stage"]:
      p["stage"]+=1
      phrase=["","Private complaints spread","Clanmates openly question leadership","Opposition and loyalists organize","Cats challenge orders","Opposition demands leadership change","The Clan faces a leadership crisis"][p["stage"]]
      _justice_event(f"{phrase} under {leader.name}.",[leader.ID],p["stage"]>=4)
    elif desired<p["stage"]:p["stage"]-=1
    if p["stage"]>=5 and ratio>=(.35 if entrenched else .50) and game.clan.age>=p["cooldown"] and s["mode"]=="automatic" and random.random()<.25:
      rebels=[Cat.all_cats[x["cat"]["id"]] for x in members if x["stance"]=="opposition"]
      if rebels:
        rebel=max(rebels,key=lambda c:sum(_justice_beliefs(c)[k] for k in ("courage","justice","ambition")))
        b=_justice_beliefs(rebel);p["cooldown"]=game.clan.age+6
        if p["stage"]==6 and b["mercy"]<40 and b["courage"]>=65 and _justice_bond(rebel,leader)<-15 and random.random()<.035:
          game.clan.leader_lives=max(0,game.clan.leader_lives-1);leader.die()
          History.add_death(leader,death_text=f"Lost a life in a leadership conflict involving {rebel.name}.")
          case=_justice_create(rebel,leader,"murder" if leader.dead else "attempted murder",f"rebellion:{game.clan.age}:{rebel.ID}","public")
          case["evidence"]=100;_justice_public(case)
          _justice_event(f"A violent leadership conflict costs {leader.name} {'their last life' if leader.dead else 'one life'}.",[rebel.ID,leader.ID],True)
        elif ratio>=.60 or _justice_beliefs(leader)["mercy"]>=65:
          old=str(leader.name);_justice_remove(leader);_survival_rep_add(rebel,"defender")
          _justice_event(f"{old} steps down after sustained opposition.",[leader.ID,rebel.ID],True)
        elif random.random()<.5:
          _survival_rep_add(rebel,"rebel");_justice_event(f"The challenge to {leader.name}'s leadership fails.",[leader.ID,rebel.ID],True)
        else:
          for c in rebels:_survival_change_relation(c,leader,{"trust":3,"dislike":-2})
          p["stage"]=3;p["oppositionMoons"]=3
          _justice_event(f"{leader.name} agrees to reforms after negotiations.",[leader.ID,rebel.ID],True)
  return {"leader":_org_ref(leader),"approval":approval,"stage":p["stage"],"members":members,"oppositionMoons":p["oppositionMoons"]}
def _justice_tick():
  s=_justice_state()
  if s["lastMoon"]==game.clan.age:return
  s["lastMoon"]=game.clan.age
  _secret_parenthood_tick()
  _forbidden_relationship_tick()
  if not _feature_enabled('justice system'):return
  _justice_sync();_justice_review_legacy_duties();_justice_process();_justice_apply_verdict_reactions();_justice_murder_grudges();_justice_generate();_justice_politics(True)
def _justice_cat_display(c):
  return {"beliefs":_justice_beliefs(c),"cases":[x for x in _justice_state()["cases"] if x["actor"]==c.ID]}
def get_justice():
  s=_justice_state()
  return to_js({"mode":s["mode"],"cases":[dict(c,options=_justice_options(c),reactions=_justice_verdict_reactions(c)) for c in s["cases"]],"politics":_justice_politics(),"code":[{"offense":k,"severity":v} for k,v in _JUSTICE_CODE.items()]},dict_converter=js.Object.fromEntries)
def set_justice_mode(mode):
  if mode not in ("automatic","hybrid","manual"):raise ValueError("Invalid justice mode")
  _justice_state()["mode"]=mode
def decide_justice(cid,decision):
  if not _feature_enabled("justice system"):raise ValueError("Justice is disabled")
  c=next((x for x in _justice_state()["cases"] if x["id"]==cid),None)
  if not c or c["status"]!="awaiting decision":raise ValueError("Case not awaiting decision")
  _justice_judge(c,decision)
  _justice_apply_verdict_reactions()

def _survival_ambition_events():
  if not _feature_enabled("career events"):return
  living = [c for c in Cat.all_cats.values() if _survival_active(c) and c.ID in game.clan.clan_cats and c.moons >= 6]
  random.shuffle(living)
  count = 0
  for cat in living:
    record = _survival_goal_record(cat)
    goal = record.get("goal")
    if not goal or record.get("achieved"):
      continue
    rep = _survival_rep_record(cat)
    # Peaceful moons depend on the cat's own current conflicts.
    if goal == "live peacefully":
      if not any(r.dislike >= 50 and _survival_active(r.cat_to) for r in cat.relationships.values()):
        record["peaceful"] = record.get("peaceful", 0) + 1
      else:
        record["peaceful"] = 0
    skill = getattr(cat.skills, "primary", None)
    done = (
      (goal == "become leader" and cat.status == "leader") or
      (goal == "become deputy" and cat.status in ("deputy", "leader")) or
      (goal == "raise a large family" and len(cat.get_children()) >= 5) or
      (goal == "train three apprentices" and len(cat.former_apprentices) >= 3) or
      (goal == "master a skill" and ((skill and skill.points >= 100) or max(_special_skill_record(cat)["points"].values())>=100)) or
      (goal == "find true love" and any("soulmate" in _survival_relationship_types(cat, cat.relationships[tid]) for tid in cat.mate if tid in cat.relationships and _survival_active(cat.relationships[tid].cat_to))) or
      (goal == "become respected" and "respected" in _survival_reputation_labels(cat)) or
      (goal == "protect the Clan" and rep.get("protective", 0) >= 5) or
      (goal == "live peacefully" and record.get("peaceful", 0) >= 12) or
      _extra_goal_progress(cat,goal)[0])
    if done:
      record["achieved"] = True
      record["achieved_moon"] = game.clan.age
      game.cur_events_list.append(Single_Event(f"{cat.name} has fulfilled their ambition to {goal}.", "misc", [cat.ID]))
      _dev_memory(cat,f"Fulfilled their life ambition to {goal}.","positive")
      continue
    if count >= 3 or cat.not_working() or random.random() >= 0.20:
      continue
    if goal in _EXTRA_GOAL_SKILLS and _EXTRA_GOAL_SKILLS[goal][0] in _SKILL_ROLE.get(cat.status,()):
      specialty,target=_EXTRA_GOAL_SKILLS[goal]
      gain=_special_skill_gain(cat,specialty,1.5)
      if gain:
        label="parenting" if specialty=="kit care" else specialty
        game.cur_events_list.append(Single_Event(f"{cat.name} works toward their ambition. (+{gain:g} {label})","misc",[cat.ID]))
        count+=1
    elif goal in ("master a skill", "become leader", "become deputy") and skill and not _recovery_blocks_learning(cat) and cat.status in ("warrior", "apprentice", "deputy", "leader", "medicine cat", "medicine cat apprentice", "mediator", "mediator apprentice"):
      before = skill.points
      skill.points += 2
      if skill.points > before:
        game.cur_events_list.append(Single_Event(f"{cat.name} practices with their future ambition in mind. (+{skill.points-before} skill points)", "misc", [cat.ID]))
        count += 1
    elif goal in ("protect the Clan", "become respected", "train three apprentices", "become dependable", "become a beloved Clanmate", "make three close friends"):
      peers = [c for c in living if c.ID != cat.ID and (goal != "train three apprentices" or c.ID in cat.apprentice)]
      if peers:
        b = random.choice(peers)
        if goal == "protect the Clan":
          _survival_rep_add(cat, "protective")
          story = f"{cat.name} helps {b.name} check the camp for hazards."
        elif goal == "train three apprentices":
          _survival_rep_add(cat, "teaching")
          story = f"{cat.name} spends extra time encouraging their apprentice {b.name}."
          if not _recovery_blocks_learning(b):
            b.experience += 1
        else:
          _survival_rep_add(cat, "helpful")
          story = f"{cat.name} volunteers to help {b.name} with their duties."
        _survival_role_event(b, cat, story, {"trust": 2, "admiration": 3, **({"platonic_like": 3} if goal in ("become a beloved Clanmate","make three close friends") else {})})
        count += 1

# Captives are generated from the existing abstract enemy Clan, not from a
# simulated rival roster. Their identity and capture date persist in the save.
# Independent lightweight rival Clan simulation. Roster entries are deliberately
# not registered as local engine cats until captured, preventing local patrol,
# breeding, food and ceremony code from treating rivals as our own members.
_RIVAL_PREFIXES = tuple(_CANON_PREFIXES)
_RIVAL_SUFFIXES = tuple(_CANON_SUFFIXES)
def _rival_name(c):
  return c["prefix"] + {"kitten":"kit", "apprentice":"paw", "leader":"star"}.get(c["rank"], c["suffix"])

def _rival_new(state, rank, moons, parents=None):
  ident = str(state["nextId"])
  state["nextId"] += 1
  used = {c["prefix"] for c in state["cats"] if c["state"] == "living"}
  prefix = random.choice([p for p in _RIVAL_PREFIXES if p not in used] or _RIVAL_PREFIXES)
  # Only valid engine adult traits are used for a capture's original identity.
  from scripts.cat.personality import Personality
  group = "kit_traits" if moons < 6 else "normal_traits"
  c = {"id":ident, "prefix":prefix, "suffix":_natural_suffix(prefix,random.choice(_RIVAL_SUFFIXES)),
       "rank":rank, "moons":moons, "sex":random.choice(("female","male")),
       "trait":random.choice(list(Personality.trait_ranges[group])),
       "state":"living", "parents":parents or [], "mate":None, "cooldown":0}
  state["cats"].append(c)
  return c

def _rival_log(state, message):
  state["events"].append({"moon":game.clan.age, "text":message})
  state["events"] = state["events"][-80:]

def _rival_states():
  states = clangensim_data.setdefault("rival_clans_v1", {})
  for other in game.clan.all_clans:
    if other.name in states:
      continue
    state = {"cats":[], "events":[], "nextId":1, "history":[], "lastMoon":game.clan.age}
    states[other.name] = state
    for rank, number, low, high in (("leader",1,30,85),("deputy",1,25,80),("medicine cat",1,20,85),("warrior",random.randint(4,8),12,95),("apprentice",random.randint(1,3),6,11),("kitten",random.randint(1,4),0,5),("elder",random.randint(0,2),120,145)):
      for _ in range(number):
        _rival_new(state,rank,random.randint(low,high))
    state["history"].append({"moon":game.clan.age,"population":len(state["cats"])})
    _rival_log(state, f"{other.name}Clan's population record begins.")
  return states


# Living neighbors: lightweight persistent agents, distinct from native Cat objects.
def _rival_develop(state,c):
  import hashlib
  if "development" in c:
    d=c["development"]
    for k in _NEW_SKILLS:
      d["skills"].setdefault(k,0)
      d["aptitudes"].setdefault(k,1)
    return d
  rng=random.Random(int(hashlib.sha256((str(state.get("identity",""))+":"+c["id"]+":"+c["prefix"]).encode()).hexdigest()[:16],16))
  trait=c["trait"]
  skills={k:round(min(85,max(0,c["moons"]-6)*rng.uniform(.2,.8)),1) for k in _SKILL_NAMES}
  aptitude={k:rng.choice((.55,.8,1,1,1,1.4,1.8)) for k in _SKILL_NAMES}
  beliefs={k:rng.randint(30,70) for k in ("justice","loyalty","mercy","tradition","ambition","courage")}
  for k,v in {"loyal":{"loyalty":25},"ambitious":{"ambition":30},"bloodthirsty":{"mercy":-25,"courage":20},"cold":{"mercy":-20},"wise":{"justice":25},"compassionate":{"mercy":25},"strict":{"tradition":25},"vengeful":{"mercy":-25}}.get(trait,{}).items():beliefs[k]=max(0,min(100,beliefs[k]+v))
  c["development"]={"skills":skills,"aptitudes":aptitude,"beliefs":beliefs,"emotions":{"happiness":60,"stress":20,"grief":0,"confidence":50},"fertility":rng.choices([0,.25,.6,1,1.3,1.75],[1,4,20,50,20,5])[0],"ambition":rng.choice(("raise a family","become leader","master a skill","be respected","protect the Clan","live peacefully")),"memories":[],"conditions":{},"reputation":{},"relations":{},"conduct":[]}
  return c["development"]
def _rival_memory(state,c,text):
  d=_rival_develop(state,c);d["memories"].append({"moon":game.clan.age,"text":text});d["memories"]=d["memories"][-30:]
def _rival_generation(state,c,seen=None):
  seen=set() if seen is None else seen
  if c["id"] in seen:return 1
  seen=seen|{c["id"]}
  parents=[p for p in state["cats"] if p["id"] in c["parents"]]
  return max([_rival_generation(state,p,seen)+1 for p in parents] or [c.get("generation",1)])
def _rival_bond(state,a,b):
  d=_rival_develop(state,a)
  if b["id"] not in d["relations"]:
    family=b["id"] in a["parents"] or a["id"] in b["parents"] or bool(set(a["parents"])&set(b["parents"]))
    mate=a["mate"]==b["id"]
    base=55 if family or mate else 20
    d["relations"][b["id"]]={"like":base,"trust":base,"dislike":0,"romance":65 if mate else 0}
  return d["relations"][b["id"]]
def _rival_change(state,a,b,**changes):
  rel=_rival_bond(state,a,b)
  for k,v in changes.items():rel[k]=max(0,min(100,rel.get(k,0)+v))
def _rival_news(state,text,category="everyday",cats=()):
  _rival_log(state,text)
  state["events"][-1].update({"category":category,"cats":[c["id"] for c in cats]})
# Leadership preferences are tendencies, not deterministic personality scripts.
_RIVAL_LEADER_TRAITS={
 "bloodthirsty":{"militarism":35,"mercy":-30,"diplomacy":-25,"discipline":15},
 "cruel":{"mercy":-35,"welfare":-30,"discipline":20,"favoritism":30},
 "ambitious":{"militarism":20,"ambition":25,"discipline":10},
 "compassionate":{"mercy":30,"welfare":30,"diplomacy":20},
 "strict":{"discipline":30,"tradition":25,"mercy":-15},
 "wise":{"diplomacy":25,"welfare":20,"favoritism":-20},
 "reckless":{"militarism":25,"diplomacy":-20,"welfare":-15},
 "nervous":{"militarism":-25,"diplomacy":20,"discipline":-10},
 "vengeful":{"militarism":20,"mercy":-25,"diplomacy":-20},
 "cunning":{"favoritism":25,"diplomacy":15,"ambition":15},
 "loyal":{"tradition":20,"loyalty":25,"favoritism":15},
 "responsible":{"welfare":30,"discipline":15,"favoritism":-15},
 "bold":{"militarism":20,"discipline":10},
 "cold":{"welfare":-25,"mercy":-20},
 "forgiving":{"mercy":30,"diplomacy":20,"discipline":-15},
 "playful":{"discipline":-25,"welfare":15,"militarism":-10},
 "righteous":{"discipline":25,"favoritism":-25,"tradition":15},
 "protective":{"welfare":25,"militarism":10,"loyalty":15}
}
def _rival_leader(state):
  return next((c for c in state["cats"] if c["state"]=="living" and c["rank"]=="leader"),None)
def _rival_leader_targets(state,leader):
  b=_rival_develop(state,leader)["beliefs"]
  targets={k:b[k] for k in ("tradition","mercy","loyalty","ambition")}
  targets.update({"militarism":(b["ambition"]+b["courage"]+100-b["mercy"])/3,"discipline":(b["tradition"]+b["justice"])/2,"diplomacy":(b["mercy"]+100-b["ambition"])/2,"welfare":(b["mercy"]+b["justice"])/2,"favoritism":(b["loyalty"]+100-b["justice"])/2})
  for k,v in _RIVAL_LEADER_TRAITS.get(leader["trait"],{}).items():targets[k]+=v
  return {k:round(max(0,min(100,v))) for k,v in targets.items()}
def _rival_policy_tick(state,living):
  leader=_rival_leader(state)
  if not leader:return
  targets=_rival_leader_targets(state,leader)
  record=state["leadership"]
  if record.get("leader")!=leader["id"]:
    record["leader"]=leader["id"]
    record["legacy"].append({"moon":game.clan.age,"leader":_rival_name(leader),"trait":leader["trait"],"inherited":dict(state["culture"])})
    record["legacy"]=record["legacy"][-30:]
    _rival_news(state,f"{_rival_name(leader)} begins a new era of leadership.","leadership",(leader,))
  for k,target in targets.items():
    cur=state["culture"].get(k,50)
    state["culture"][k]=cur+max(-2,min(2,target-cur))
  old=record["policies"]
  # Policies reflect both the leader's preferences and inherited culture.
  v={k:(targets[k]+state["culture"][k])/2 for k in targets}
  new={"outsiders":"welcoming" if v["welfare"]>=60 else "closed" if v["tradition"]>=65 or v["welfare"]<38 else "cautious",
       "apprenticeAge":5 if v["discipline"]>=68 and v["welfare"]<48 else 6,
       "graduationAge":13 if v["discipline"]>=70 else 11 if v["militarism"]>=70 and v["welfare"]<45 else 12,
       "crossClanMates":"forbidden" if v["tradition"]>=65 else "tolerated",
       "punishment":"harsh" if v["mercy"]<38 else "lenient" if v["mercy"]>=65 else "balanced",
       "priority":"combat" if v["militarism"]>=65 else "medicine" if v["welfare"]>=65 else "food",
       "diplomacy":"aggressive" if v["militarism"]>=65 and v["diplomacy"]<48 else "peaceful" if v["diplomacy"]>=60 else "pragmatic"}
  for k,value in new.items():
    if k in old and old[k]!=value:_rival_news(state,f"{_rival_name(leader)} changes {k} policy to {value}.","leadership",(leader,))
  record["policies"]=new
  deputy=next((c for c in living if c["rank"]=="deputy"),None)
  if deputy:
    db=_rival_develop(state,deputy)["beliefs"];lb=leader["development"]["beliefs"]
    agreement=round(max(0,min(100,75-sum(abs(db[k]-lb[k]) for k in ("mercy","tradition","justice","ambition"))/4+(_rival_bond(state,deputy,leader)["trust"]-50)/3)))
    record["deputyAgreement"]=agreement
    if agreement<45 and random.random()<.16:
      _rival_change(state,deputy,leader,trust=-4,dislike=3)
      _rival_news(state,f"{_rival_name(deputy)} challenges {_rival_name(leader)} over Clan policy.","politics",(deputy,leader))
    elif agreement>=65 and random.random()<.12:
      _rival_change(state,deputy,leader,trust=3,like=2)
      _rival_news(state,f"{_rival_name(deputy)} publicly supports {_rival_name(leader)}.","politics",(deputy,leader))
  else:record["deputyAgreement"]=None

def _rival_deputy_score(state,leader,c):
  d=_rival_develop(state,c)
  if not leader:return sum(d["skills"].get(k,0) for k in ("combat","hunting","teaching"))/3
  target=_rival_leader_targets(state,leader);rel=_rival_bond(state,leader,c)
  competence=sum(d["skills"].get(k,0) for k in ("combat","hunting","teaching","diplomacy"))/4
  friendship=(rel["like"]+rel["trust"]-rel["dislike"])/2
  return competence*(1-target["favoritism"]/130)+friendship*(target["favoritism"]/75)+d["beliefs"]["loyalty"]/8+random.uniform(0,8)

def _rival_refugee_tick(state,name,living):
  leader=_rival_leader(state)
  if not leader or len(living)<5:return
  if sum(bool(r.get("refugee")) for r in clangensim_data.get("pending_recruits",{}).values())>=4:return
  p=state["politics"]
  options=[c for c in living if c["rank"]=="warrior" and c["mate"] is None and not any(c["id"] in k["parents"] and k["moons"]<6 for k in living) and next((m["stance"] for m in p["members"] if m["id"]==c["id"]),None)=="opposition"]
  if not options:return
  pressure=max(0,(55-state["culture"]["welfare"])/100)+p["stage"]*.025
  if random.random()>=min(.22,pressure):return
  rival=random.choice(options)
  cat=Cat(prefix=rival["prefix"],suffix=rival["suffix"],gender=rival["sex"],status="warrior",moons=rival["moons"],backstory="clanborn")
  from scripts.cat.personality import Personality
  cat.personality=Personality(trait=rival["trait"])
  game.clan.add_cat(cat);cat.create_inheritance_new_cat()
  cat.outside=True;game.clan.add_to_outside(cat)
  _initialize_closed_clan()
  clangensim_data["pending_recruits"][cat.ID]={"moon":game.clan.age,"rank":"warrior","clan":name,"rivalId":rival["id"],"refugee":True}
  rival["state"]="pending"
  _rival_news(state,f"{_rival_name(rival)} flees {_rival_name(leader)}'s rule and seeks sanctuary in {game.clan.name}Clan.","politics",(rival,leader))
  game.cur_events_list.append(Single_Event(f"{cat.name} of {name}Clan seeks sanctuary from their leader. Decide under Pending recruits.","other_clans",[cat.ID]))
  Cat.sort_cats()

def _rival_extended_state(state,name):
  state.setdefault("identity",name)
  culture=state.setdefault("culture",{"tradition":50,"mercy":50,"loyalty":50,"ambition":50})
  for k in ("militarism","discipline","diplomacy","welfare","favoritism"):culture.setdefault(k,50)
  state.setdefault("leadership",{"leader":None,"policies":{},"legacy":[],"deputyAgreement":None})
  state.setdefault("politics",{"stage":0,"oppositionMoons":0,"leader":None,"approval":None,"members":[]})
  state.setdefault("cases",[])
  state.setdefault("territory",10)
  state.setdefault("food",0)
  state.setdefault("herbs",5)
  state.setdefault("status","active")
  for c in state["cats"]:
    if c["state"]=="living":_rival_develop(state,c)
    if "generation" not in c:c["generation"]=_rival_generation(state,c)
def _rival_social_tick(state,living):
  adults=[c for c in living if c["moons"]>=14]
  if len(adults)<2:return
  for _ in range(min(3,len(adults)//2)):
    a,b=random.sample(adults,2);d=_rival_develop(state,a)
    rel=_rival_bond(state,a,b);hostile=random.random()<max(.05,min(.45,(rel["dislike"]+100-d["beliefs"]["mercy"])/300))
    if hostile:
      _rival_change(state,a,b,dislike=4,trust=-2);_rival_change(state,b,a,dislike=3)
      if random.random()<.3:_rival_news(state,f"{_rival_name(a)} and {_rival_name(b)} argue over Clan duties.","relationships",(a,b))
    else:
      _rival_change(state,a,b,like=4,trust=3);_rival_change(state,b,a,like=3,trust=2)
      if a["mate"]==b["id"]:_rival_change(state,a,b,romance=3)
      if random.random()<.25:_rival_news(state,f"{_rival_name(a)} and {_rival_name(b)} grow closer while sharing duties.","relationships",(a,b))
def _rival_health_tick(state,living):
  workers=[c for c in living if c["rank"] in ("warrior","leader","deputy","apprentice")]
  policies=state["leadership"]["policies"]
  yield_per=2.3 if policies.get("priority")=="food" else 1.8 if policies.get("priority")=="combat" else 2
  state["food"]=max(0,min(len(living)*3,round(state["food"]+sum(yield_per if not any(v>0 for v in c["development"]["conditions"].values()) else 0 for c in workers)-len(living))))
  med=any(c["rank"]=="medicine cat" for c in living)
  state["herbs"]=max(0,min(30,state["herbs"]+((4 if policies.get("priority")=="medicine" else 2) if med else 0)))
  for c in living:
    d=c["development"];e=d["emotions"]
    for k,base in (("happiness",60),("stress",20),("grief",0),("confidence",50)):
      e[k]+=max(-2,min(2,base-e[k]))
    for condition,duration in list(d["conditions"].items()):
      if duration<0:continue
      duration-=1
      if duration<=0:
        del d["conditions"][condition];_rival_news(state,f"{_rival_name(c)} recovers from {condition}.","health",(c,))
      else:d["conditions"][condition]=duration
    if d["conditions"]:e["stress"]=min(100,e["stress"]+2)
    if c["moons"]>=6:
      role=("herbs","healing") if c["rank"]=="medicine cat" else ("hunting","combat","tracking","endurance")
      if c["rank"]!="elder":
        k="combat" if c["rank"] in ("warrior","apprentice","leader","deputy") and policies.get("priority")=="combat" and random.random()<.5 else random.choice(role);d["skills"][k]=round(min(100,d["skills"][k]+d["aptitudes"][k]*(.5 if d["conditions"] else 1)),1)
    goal=d["ambition"]
    if "achieved" not in d:
      if (goal=="become leader" and c["rank"]=="leader") or (goal=="raise a family" and sum(c["id"] in k["parents"] for k in state["cats"])>=3) or (goal=="master a skill" and max(d["skills"].values())>=100) or (goal=="be respected" and d["reputation"].get("helpful",0)>=5):
        d["achieved"]=True;_rival_memory(state,c,"Fulfilled their ambition: "+goal);_rival_news(state,f"{_rival_name(c)} fulfils their ambition to {goal}.","life",(c,))
  if living and random.random()<.18:
    c=random.choice(living);d=c["development"]
    choices=[("whitecough",3),("torn claw",2),("muscle strain",2)]
    if c["moons"]>=65:choices +=[("arthritis",-1),("chronic back pain",-1)]
    condition,duration=random.choice(choices)
    if condition not in d["conditions"]:
      d["conditions"][condition]=duration
      if med and state["herbs"] and duration>0:state["herbs"]-=1
      _rival_news(state,f"{_rival_name(c)} develops {condition}.","health",(c,));_rival_memory(state,c,"Developed "+condition)
def _rival_justice_tick(state,living):
  adults=[c for c in living if c["moons"]>=14];leader=next((c for c in adults if c["rank"]=="leader"),None)
  if len(adults)<2:return
  if random.random()<.10:
    a=random.choices(adults,weights=[max(1,100-c["development"]["beliefs"]["justice"]) for c in adults])[0]
    v=random.choice([c for c in adults if c!=a]);d=a["development"]
    offense=random.choice((["neglect duties"] if a["rank"]!="elder" and not d.get("conditions") else [])+["steal prey","bullying"]+(["abuse authority"] if a["rank"] in ("leader","deputy") else []))
    severity=3 if offense=="abuse authority" else 2
    remorse="regrets it" if d["beliefs"]["mercy"]+_rival_bond(state,a,v)["like"]>=105 else "no remorse" if d["beliefs"]["mercy"]<35 else "conflicted"
    case={"actor":a["id"],"victim":v["id"],"offense":offense,"severity":severity,"moon":game.clan.age,"remorse":remorse,"status":"private","punishment":None}
    state["cases"].append(case);_rival_change(state,v,a,dislike=5,trust=-5)
    _rival_memory(state,a,"Committed "+offense+"; "+remorse)
  byid={c["id"]:c for c in living}
  for case in state["cases"]:
    if case["status"]!="private":continue
    a=byid.get(case["actor"]);v=byid.get(case["victim"])
    if not a:case["status"]="closed";continue
    if not v:continue
    b=v["development"]["beliefs"];rel=_rival_bond(state,v,a)
    if random.random()<max(.03,(b["justice"]+b["courage"]-rel["like"])/350):
      case["status"]="public";a["development"]["reputation"]["codebreaker"]=a["development"]["reputation"].get("codebreaker",0)+1
      judge=leader if leader and leader!=a else next((c for c in adults if c["rank"]=="deputy" and c!=a),None)
      if judge:
        jb=judge["development"]["beliefs"];bias=_rival_bond(state,judge,a)["like"]
        case["punishment"]="dismissed" if bias>65 and jb["justice"]<50 else "reprimand" if jb["mercy"]>55 else "camp restriction" if state["leadership"]["policies"].get("punishment")=="harsh" else "supervised duties"
      else:case["punishment"]="unresolved"
      for c in adults:
        if c!=a:_rival_change(state,c,a,trust=-case["severity"]*2,dislike=case["severity"]*2)
      _rival_news(state,f"{_rival_name(a)} is exposed for {case['offense']}; judgment: {case['punishment']}.","justice",(a,v))
  if not leader:return
  p=state["politics"]
  if p["leader"]!=leader["id"]:p.update({"leader":leader["id"],"stage":0,"oppositionMoons":0})
  public=sum(c["severity"] for c in state["cases"] if c["actor"]==leader["id"] and c["status"]=="public")
  members=[]
  for c in adults:
    if c==leader:continue
    b=c["development"]["beliefs"];r=_rival_bond(state,c,leader)
    score=round(max(0,min(100,50+(r["like"]+r["trust"])/5-r["dislike"]*.6+(b["loyalty"]-50)/4-public*(1+b["justice"]/70))))
    mismatch=sum(abs(b[k]-state["culture"][k]) for k in ("mercy","tradition","ambition"))/3
    score=round(max(0,min(100,score-max(0,mismatch-15)*.7-max(0,50-state["culture"]["welfare"])*.35)))
    faction="loyalist" if score>=65 else "rebel" if score<=35 and b["courage"]>=55 else "reformer" if score<=45 or b["justice"]>=65 else "traditionalist" if b["tradition"]>=60 else "unaffiliated"
    members.append({"id":c["id"],"approval":score,"stance":"supporter" if score>=65 else "opposition" if score<=35 else "neutral","faction":faction})
  ratio=sum(m["stance"]=="opposition" for m in members)/max(1,len(members))
  p["approval"]=round(sum(m["approval"] for m in members)/max(1,len(members)));p["members"]=members
  p["oppositionMoons"]=p["oppositionMoons"]+1 if ratio>=.3 else max(0,p["oppositionMoons"]-1)
  stage=min(6,p["oppositionMoons"])
  if stage>p["stage"]:_rival_news(state,f"Opposition to {_rival_name(leader)} reaches political stage {stage}.","politics",(leader,))
  p["stage"]=stage
  if stage>=5 and ratio>=.5 and random.random()<.15:
    old=_rival_name(leader);deputy=next((c for c in adults if c["rank"]=="deputy"),None)
    if deputy and ratio>=.6:
      leader["rank"]="elder";deputy["rank"]="leader";_rival_news(state,f"{old} steps down under pressure; {_rival_name(deputy)} takes leadership.","politics",(leader,deputy));p.update({"stage":0,"oppositionMoons":0})
    else:
      _rival_news(state,f"{old} promises reforms after a bitter dispute.","politics",(leader,));p["oppositionMoons"]=2
  # Culture is updated once per moon by the leadership policy tick.
def _rival_extended_tick(state,name):
  _rival_extended_state(state,name)
  living=[c for c in state["cats"] if c["state"]=="living"]
  if not living:
    if state["status"]!="extinct":state["status"]="extinct";_rival_news(state,f"{name}Clan has lost its last living member.","politics")
    return
  state["status"]="active"
  _rival_social_tick(state,living);_rival_health_tick(state,living)
  if _feature_enabled("justice system"):_rival_justice_tick(state,living)
  _rival_refugee_tick(state,name,living)
def _rival_diplomacy_tick(states):
  world=clangensim_data.setdefault("rival_world_v1",{"relations":{},"connections":[],"gatherings":[]})
  names=[n for n,s in states.items() if s.get("status")!="extinct" and any(c["state"]=="living" for c in s["cats"])]
  for i,a in enumerate(names):
    for b in names[i+1:]:
      key="|".join(sorted((a,b)));rel=world["relations"].setdefault(key,{"clans":sorted((a,b)),"score":15,"war":False,"alliance":False,"lastChange":game.clan.age})
      la,lb=_rival_leader(states[a]),_rival_leader(states[b])
      affinity=0
      if la and lb:
        key2=a+":"+la["id"]+"|"+b+":"+lb["id"]
        personal=world.setdefault("leaderRelations",{}).setdefault(key2,{"clans":[a,b],"leaders":[_rival_name(la),_rival_name(lb)],"affinity":50})
        tendency=(states[a]["culture"]["diplomacy"]+states[b]["culture"]["diplomacy"]-states[a]["culture"]["militarism"]-states[b]["culture"]["militarism"])/2
        personal["affinity"]=max(0,min(100,personal["affinity"]+round(random.uniform(-4,4)+tendency/12)))
        affinity=(personal["affinity"]-50)/20+tendency/25
      if random.random()<.18:
        delta=round(random.choice([-3,-2,1,2,3])+affinity);rel["score"]=max(0,min(30,rel["score"]+delta))
        message=None
        if rel["score"]<=5 and not rel["war"]:rel["war"]=True;rel["alliance"]=False;message=f"{a}Clan and {b}Clan enter a border war."
        elif rel["war"] and rel["score"]>=12:rel["war"]=False;message=f"{a}Clan and {b}Clan agree to peace."
        elif rel["score"]>=23 and not rel["alliance"]:rel["alliance"]=True;message=f"{a}Clan and {b}Clan form an alliance."
        elif rel["alliance"] and rel["score"]<16:rel["alliance"]=False;message=f"The alliance between {a}Clan and {b}Clan dissolves."
        if message:
          rel["lastChange"]=game.clan.age
          for n in (a,b):_rival_news(states[n],message,"diplomacy")
          game.cur_events_list.append(Single_Event(message,"other_clans"))
      if rel["war"] and random.random()<.10:
        strengths=[sum(c["development"]["skills"].get("combat",0)+10 for c in states[n]["cats"] if c["state"]=="living" and c["rank"] in ("warrior","deputy","leader")) for n in (a,b)]
        winner=random.choices((a,b),weights=[max(1,x) for x in strengths])[0];loser=b if winner==a else a
        if states[loser]["territory"]>1:
          states[loser]["territory"]-=1;states[winner]["territory"]+=1
          msg=f"{winner}Clan gains disputed territory from {loser}Clan."
          for n in (a,b):_rival_news(states[n],msg,"diplomacy")
  news=[]
  for n in names:
    state=states[n]
    for e in state["events"]:
      if e["moon"]==game.clan.age and e.get("category","") in ("justice","politics","diplomacy","births","deaths","leadership"):news.append({"clan":n,"text":e["text"]})
  if len(names)>=2:
    a,b=random.sample(names,2)
    aa=[c for c in states[a]["cats"] if c["state"]=="living" and c["moons"]>=14]
    bb=[c for c in states[b]["cats"] if c["state"]=="living" and c["moons"]>=14]
    if aa and bb:
      x,y=random.choice(aa),random.choice(bb)
      ids=sorted((a+":"+x["id"],b+":"+y["id"]))
      connection=next((c for c in world["connections"] if c["ids"]==ids),None)
      if not connection:
        connection={"ids":ids,"aClan":a,"bClan":b,"a":x["id"],"b":y["id"],"like":15,"trust":10,"romance":0,"rivalry":0};world["connections"].append(connection)
      hostile=world["relations"]["|".join(sorted((a,b)))]["war"]
      if hostile:connection["rivalry"]=min(100,connection["rivalry"]+8)
      else:
        connection["like"]=min(100,connection["like"]+8);connection["trust"]=min(100,connection["trust"]+5)
        if x["mate"] is None and y["mate"] is None and connection["like"]>=45 and random.random()<(.06 if any(states[n]["leadership"]["policies"].get("crossClanMates")=="forbidden" for n in (a,b)) else .2):connection["romance"]=min(100,connection["romance"]+10)
      msg=f"{_rival_name(x)} of {a}Clan and {_rival_name(y)} of {b}Clan {'exchange tense words' if hostile else 'talk at the Gathering'}."
      news.append({"clan":a,"text":msg})
      world["connections"]=world["connections"][-150:]
  if names:
    own=[c for c in Cat.all_cats.values() if _training_member(c) and c.moons>=14]
    n=random.choice(names);visitors=[c for c in states[n]["cats"] if c["state"]=="living" and c["moons"]>=14]
    if own and visitors:
      a=random.choice(own);b=random.choice(visitors)
      key=[str(a.ID),n,b["id"]]
      links=world.setdefault("playerConnections",[])
      link=next((x for x in links if x["key"]==key),None)
      if link is None:
        link={"key":key,"cat":str(a.ID),"catName":str(a.name),"clan":n,"rival":b["id"],"rivalName":_rival_name(b),"like":10,"trust":10};links.append(link)
      link["like"]=min(100,link["like"]+5);link["trust"]=min(100,link["trust"]+3)
      world["playerConnections"]=links[-100:]
      news.append({"clan":n,"text":f"{a.name} of {game.clan.name}Clan talks with {_rival_name(b)} of {n}Clan at the Gathering."})
  world["gatherings"].append({"moon":game.clan.age,"news":news[:20]});world["gatherings"]=world["gatherings"][-60:]
def _rival_world_display(name):
  world=clangensim_data.get("rival_world_v1",{})
  return {"leaderRelations":[r for r in world.get("leaderRelations",{}).values() if name in r["clans"]],"diplomacy":[r for r in world.get("relations",{}).values() if name in r["clans"]],"connections":[c for c in world.get("connections",[]) if name in (c["aClan"],c["bClan"])],"gatherings":world.get("gatherings",[])[-12:],"playerConnections":[x for x in world.get("playerConnections",[]) if x["clan"]==name]}

def _rival_tick():
  if not _feature_enabled("rival simulation"):return
  from scripts.cat.personality import Personality
  states = _rival_states()
  for other in game.clan.all_clans:
    state = states[other.name]
    if state["lastMoon"] >= game.clan.age:
      continue
    state["lastMoon"] = game.clan.age
    _rival_extended_state(state,other.name)
    living = [c for c in state["cats"] if c["state"] == "living"]
    if _feature_enabled("clan politics"):_rival_policy_tick(state,living)
    policies=state["leadership"]["policies"]
    war = game.clan.war.get("at_war") and game.clan.war.get("enemy") == other.name
    for c in living:
      c["moons"] += 1
      c["cooldown"] = max(0,c.get("cooldown",0)-1)
      age, rank = c["moons"], c["rank"]
      risk = 0.003 + max(0,age-115)*0.002
      if war and rank in ("warrior","deputy","leader"):
        risk += 0.012
      if rank in ("warrior","deputy","leader","apprentice") and state["culture"]["militarism"]>=70:risk+=.003
      if rank=="leader" and c["trait"] in ("bold","reckless") and war:risk+=.008
      if random.random() < min(0.30,risk):
        c["state"] = "dead"
        _rival_news(state, f"{_rival_name(c)} joins StarClan." ,"deaths",(c,))
        for peer in living:
          if peer["id"]!=c["id"] and (peer["mate"]==c["id"] or c["id"] in peer["parents"] or peer["id"] in c["parents"]):
            _rival_memory(state,peer,"Lost "+_rival_name(c));peer["development"]["emotions"]["grief"]=min(100,peer["development"]["emotions"]["grief"]+25)
        continue
      if rank == "kitten" and age >= policies.get("apprenticeAge",6):
        old = _rival_name(c)
        c["rank"] = "apprentice"
        c["trait"] = random.choice(list(Personality.trait_ranges["normal_traits"]))
        _rival_log(state, f"{old} becomes {_rival_name(c)}, an apprentice.")
      elif rank == "apprentice" and age >= policies.get("graduationAge",12):
        old = _rival_name(c)
        c["rank"] = "warrior"
        _rival_log(state, f"{old} earns the warrior name {_rival_name(c)}.")
      elif rank == "warrior" and age >= 120:
        c["rank"] = "elder"
        _rival_log(state, f"{_rival_name(c)} retires to the elders' den.")
    living = [c for c in state["cats"] if c["state"] == "living"]
    for c in living:
      if c["mate"] and not any(b["id"] == c["mate"] for b in living):
        c["mate"] = None
    for rank, choices in (("leader",("deputy","warrior")),("deputy",("warrior",)),("medicine cat",("warrior",))):
      if not any(c["rank"] == rank for c in living):
        candidates = [c for c in living if c["rank"] in choices]
        if candidates:
          candidates.sort(key=lambda c: (choices.index(c["rank"]), -c["moons"]))
          chosen = max(candidates,key=lambda c:_rival_deputy_score(state,_rival_leader(state),c)) if rank=="deputy" else candidates[0]
          chosen["rank"] = rank
          _rival_news(state,f"{_rival_name(chosen)} becomes {rank}.","leadership",(chosen,))
    adults = [c for c in living if c["rank"] in ("warrior","leader","deputy","medicine cat") and 14 <= c["moons"] < 120]
    random.shuffle(adults)
    def ancestors(c, seen=None):
      seen = set() if seen is None else seen
      for pid in c["parents"]:
        if pid in seen: continue
        seen.add(pid)
        parent = next((p for p in state["cats"] if p["id"] == pid),None)
        if parent: ancestors(parent,seen)
      return seen
    for a in adults:
      if a["mate"] or random.random() >= 0.10:
        continue
      aa = ancestors(a)
      options = [b for b in adults if b["id"] != a["id"] and not b["mate"] and b["sex"] != a["sex"] and b["id"] not in aa and a["id"] not in ancestors(b) and not aa.intersection(ancestors(b))]
      if options:
        b = random.choices(options,weights=[max(1,_rival_bond(state,a,b)["like"]+_rival_bond(state,b,a)["trust"]-2*_rival_bond(state,a,b)["dislike"]) for b in options])[0]
        a["mate"], b["mate"] = b["id"], a["id"]
        _rival_news(state,f"{_rival_name(a)} and {_rival_name(b)} become mates.","relationships",(a,b))
        for x,y in ((a,b),(b,a)):_rival_memory(state,x,"Became mates with "+_rival_name(y));_rival_change(state,x,y,like=15,trust=15,romance=30)
    # Birth probability slows at larger populations, without a hard population reset.
    if len(living) < 45:
      for a in adults:
        if a["sex"] != "female" or a["cooldown"] or not a["mate"]: continue
        b = next((c for c in adults if c["id"] == a["mate"] and c["sex"] == "male"),None)
        if not b or b["cooldown"]: continue
        chance = 0.12 if len(living)<15 else 0.06 if len(living)<30 else 0.025
        factor=(a["development"]["fertility"]*b["development"]["fertility"])**.5
        if random.random() < chance*factor:
          amount = min(45-len(living),random.choices([1,2,3,4,5],[9,13,15,8,2])[0])
          for _ in range(amount):
            living.append(_rival_new(state,"kitten",0,[a["id"],b["id"]]))
          a["cooldown"] = b["cooldown"] = 6
          _rival_news(state,f"{_rival_name(a)} and {_rival_name(b)} welcome {amount} kits.","births",(a,b))
          for x in (a,b):_rival_memory(state,x,f"Welcomed {amount} kits.")
    state["history"].append({"moon":game.clan.age,"population":len(living)})
    state["history"] = state["history"][-240:]
    _rival_extended_tick(state,other.name)
  if _feature_enabled("clan politics"):_rival_diplomacy_tick(states)

def _rival_record(record):
  return clangensim_data.get("rival_clans_v1",{}).get(record.get("clan"),{})

def _rival_return(record, cat, status):
  state = _rival_record(record)
  for c in state.get("cats",[]):
    if c["id"] == record.get("rivalId"):
      c["state"] = status
      if cat is not None:
        c["moons"] = cat.moons
      if state.get("history") and state["history"][-1]["moon"] == game.clan.age:
        state["history"][-1]["population"] = sum(x["state"] == "living" for x in state["cats"])
      _rival_log(state, f"{_rival_name(c)} " + {"living":"returns home.", "dead":"dies in captivity.", "departed":"leaves the Clan permanently.", "pending":"considers joining another Clan."}.get(status,"changes status."))
      break

def _war_capture_event():
  if not _feature_enabled("war captures"):return
  _initialize_closed_clan()
  prisoners = clangensim_data["war_prisoners"]
  for cid in list(prisoners):
    cat = Cat.all_cats.get(cid)
    if cat is None or cat.dead or cat.exiled:
      _rival_return(prisoners[cid], cat, "dead" if cat is None or cat.dead else "departed")
      prisoners.pop(cid, None)
  war = game.clan.war
  enemy = next((c for c in game.clan.all_clans if c.name == war.get("enemy")), None)
  if not war.get("at_war") or enemy is None or len(prisoners) >= 5:
    return
  warriors = [c for c in Cat.all_cats.values() if _survival_active(c) and c.status in ("warrior", "deputy", "leader") and not c.not_working()]
  if not warriors or random.random() >= 0.15:
    return
  state = _rival_states()[enemy.name]
  candidates = [c for c in state["cats"] if c["state"] == "living" and c["rank"] == "warrior"]
  if not candidates:
    return
  rival = random.choice(candidates)
  cat = Cat(prefix=rival["prefix"], suffix=rival["suffix"], gender=rival["sex"], status="warrior", moons=rival["moons"], backstory="clanborn")
  from scripts.cat.personality import Personality
  cat.personality = Personality(trait=rival["trait"])
  rival["state"] = "captured"
  if state.get("history") and state["history"][-1]["moon"] == game.clan.age:
    state["history"][-1]["population"] = sum(x["state"] == "living" for x in state["cats"])
  _rival_log(state, f"{_rival_name(rival)} is captured by {game.clan.name}Clan.")
  game.clan.add_cat(cat)
  cat.create_inheritance_new_cat()
  cat.outside = True
  game.clan.add_to_outside(cat)
  prisoners[cat.ID] = {"clan": enemy.name, "moon": game.clan.age, "no_kits": cat.no_kits, "no_mates": cat.no_mates, "rivalId": rival["id"]}
  cat.no_kits = True
  cat.no_mates = True
  actor = random.choice(warriors)
  game.cur_events_list.append(Single_Event(f"{actor.name} returns from a conflict with {enemy.name}Clan with a captured warrior, {cat.name}. Visit Other Clans to decide their release.", "other_clans", [actor.ID, cat.ID]))
  Cat.sort_cats()

def get_war_prisoners():
  result = []
  for cid, record in clangensim_data.get("war_prisoners", {}).items():
    cat = Cat.all_cats.get(cid)
    if cat and not cat.dead and not cat.exiled:
      result.append({"cat": cat_to_dict(cat), "clan": record["clan"], "capturedMoon": record["moon"]})
  return to_js(result, dict_converter=js.Object.fromEntries)

def decide_prisoner(cid, action):
  prisoners = clangensim_data.get("war_prisoners", {})
  cat = Cat.all_cats.get(cid)
  if cid not in prisoners or not cat or cat.dead or cat.exiled:
    raise ValueError("This prisoner is no longer available.")
  if action not in ("release", "negotiate", "offer"):
    raise ValueError("Invalid prisoner decision.")
  record = prisoners[cid]
  enemy = next((c for c in game.clan.all_clans if c.name == record["clan"]), None)
  if action == "offer":
    if record.get("lastOfferMoon") == game.clan.age:
      raise ValueError("Membership has already been offered this moon.")
    record["lastOfferMoon"] = game.clan.age
    # The offer is voluntary: a captive must agree before becoming a recruit.
    if random.random() >= 0.35:
      game.cur_events_list.append(Single_Event(f"{cat.name} declines the offer of membership and remains a prisoner.", "other_clans", [cid]))
      return
    clangensim_data["pending_recruits"][cid] = {"moon": game.clan.age, "rank": "warrior", "clan": record["clan"], "rivalId": record.get("rivalId")}
    _rival_return(record, cat, "pending")
    message = f"{cat.name} agrees to consider joining the Clan. Review their application under Pending recruits."
  else:
    released = set(clangensim_data["released_prisoners"])
    released.add(cid)
    clangensim_data["released_prisoners"] = sorted(released)
    if enemy:
      enemy.relations = min(30, enemy.relations + (3 if action == "negotiate" else 1))
    _rival_return(record, cat, "living")
    cat.driven_out = True
    message = f"{cat.name} is released to {record['clan']}Clan."
  if action == "offer":
    clangensim_data["pending_recruits"][cid]["originalToggles"] = [record.get("no_kits",False),record.get("no_mates",False)]
  else:
    cat.no_kits = True
    cat.no_mates = True
  prisoners.pop(cid)
  game.cur_events_list.append(Single_Event(message, "other_clans", [cid]))


# One regional disaster per century moon. Only the scheduled event adds
# casualties; ordinary mortality is untouched. Keep a viable core in small Clans.
_CENTURY_DISASTERS=(
 ("Great flood","Floodwaters sweep through the territory, forcing cats to flee their dens.","was swept away during the great flood","flooding"),
 ("Twoleg encroachment","Twolegs move into the territory, destroying familiar shelter and disrupting the Clan's home.","died during the Twoleg encroachment","Twolegs"),
 ("Wildfire","A wildfire spreads through the territory, cutting off familiar paths to safety.","perished during the wildfire","fire"),
 ("Devastating storm","A violent storm brings down trees and damages the camp.","died during the devastating storm","storms"),
 ("Earth collapse","A sudden collapse of unstable ground destroys shelter and traps cats.","died during the earth collapse","unstable ground"),
 ("Severe epidemic","A devastating outbreak spreads through the Clans despite the medicine cats' efforts.","succumbed to the epidemic","illness")
)
def _century_loss_count(n):
  if n<=5:return 0
  if n<=10:return min(n-5,random.randint(0,2))
  if n<=20:return min(n-6,max(1,round(n*random.uniform(.10,.20))))
  if n<=40:return min(n-8,round(n*random.uniform(.15,.25)))
  return min(n-10,round(n*random.uniform(.22,.35)))
def _century_disaster():
  if clangensim_data.get("generations"):return
  moon=game.clan.age
  if moon<=0:return
  if clangensim_data.get("last_disaster_roll")==moon:return
  clangensim_data["last_disaster_roll"]=moon
  if random.random()>=.001:return
  records=clangensim_data.setdefault("century_disasters_v1",{})
  if str(moon) in records:return
  title,story,cause,fear=random.choice(_CENTURY_DISASTERS)
  record={"moon":moon,"name":title,"clans":{}}
  records[str(moon)]=record
  cats=[c for c in Cat.all_cats.values() if _training_member(c)]
  n=len(cats);losses=_century_loss_count(n)
  # When possible preserve one working healer and one other adult.
  healers=[c for c in cats if c.status=="medicine cat"]
  adults=[c for c in cats if c.status in ("warrior","deputy","leader")]
  protected=set()
  if healers:protected.add(random.choice(healers).ID)
  if adults:protected.add(random.choice(adults).ID)
  candidates=[c for c in cats if c.ID not in protected]
  dead=[];lost_lives=[]
  for _ in range(min(losses,len(candidates))):
    weights=[1.3 if c.moons<6 or c.moons>=120 or c.not_working() else 1 for c in candidates]
    victim=random.choices(candidates,weights=weights)[0];candidates.remove(victim)
    name=str(victim.name)
    if victim.status=="leader":game.clan.leader_lives=max(0,game.clan.leader_lives-1)
    victim.die(body=True)
    History.add_death(victim,cause if victim.dead else "lost a life during the "+title.lower())
    if victim.dead:
      dead.append(victim)
      game.clan.pregnancy_data.pop(victim.ID,None)
    else:lost_lives.append(victim)
  survivors=[c for c in cats if _training_member(c)]
  for c in survivors:
    rec=_development_record(c)
    _dev_emotion(rec,stress=12,happiness=-8)
    _dev_memory(c,f"Survived the {title.lower()} of Moon {moon}.","negative")
    if random.random()<.20:_dev_fear(c,fear,20)
  injured=[]
  if game.clan.game_mode!="classic" and title!="Severe epidemic":
    eligible=[c for c in survivors if c.moons>=6 and not c.not_working()]
    for c in random.sample(eligible,min(len(eligible),max(0,n//12))):
      if _medical_add(c,random.choice(("muscle tear","torn claw")),f"is injured while escaping the {title.lower()}"):injured.append(c)
  # This runs after the native moon's grief processing, so flush the new
  # grief messages explicitly rather than carrying them to another moon.
  for cid,entries in list(Cat.grief_strings.items()):
    c=Cat.all_cats.get(cid)
    if not _training_member(c):continue
    for text,ids,kind in entries:
      if kind!="minor":game.cur_events_list.append(Single_Event(text,["birth_death","relation"],list(ids)))
  Cat.grief_strings.clear()
  Cat.dead_cats.clear()
  if dead:
    events_class.check_and_promote_leader()
    events_class.check_and_promote_deputy()
  summary=f"Major disaster — {title} (Moon {moon}). {story} {len(dead)} cats died, {len(lost_lives)} leaders lost a life, and {len(injured)} survivors were injured. {len(survivors)} Clan members survived."
  if dead:summary+=" Lost: "+", ".join(str(c.name) for c in dead)+"."
  game.cur_events_list.insert(0,Single_Event(summary,["century_disaster","birth_death"],[c.ID for c in dead+lost_lives+injured]))
  record["clans"][game.clan.name]={"before":n,"deaths":[str(c.name) for c in dead],"survivors":len(survivors),"lostLives":len(lost_lives),"injured":len(injured)}
  # Regional event uses the same hazard, but local casualties are independent.
  for other in game.clan.all_clans:
    state=_rival_states()[other.name]
    _rival_extended_state(state,other.name)
    living=[c for c in state["cats"] if c["state"]=="living"]
    count=_century_loss_count(len(living))
    healers=[c for c in living if c["rank"]=="medicine cat"]
    adults=[c for c in living if c["rank"] in ("warrior","deputy","leader")]
    spared={x["id"] for x in ([random.choice(healers)] if healers else [])+([random.choice(adults)] if adults else [])}
    victims=random.sample([c for c in living if c["id"] not in spared],min(count,len([c for c in living if c["id"] not in spared])))
    for c in victims:
      c["state"]="dead";_rival_memory(state,c,"Died during the "+title.lower())
    ids={c["id"] for c in victims}
    survivors=[c for c in living if c["id"] not in ids]
    for c in survivors:
      d=_rival_develop(state,c)
      d["emotions"]["stress"]=min(100,d["emotions"]["stress"]+12)
      if c["mate"] in ids or ids.intersection(c["parents"]) or any(c["id"] in v["parents"] for v in victims):
        d["emotions"]["grief"]=min(100,d["emotions"]["grief"]+25)
      if c["mate"] in ids:c["mate"]=None
      _rival_memory(state,c,"Survived the "+title.lower())
    for rank,choices in (("leader",("deputy","warrior")),("deputy",("warrior",)),("medicine cat",("warrior",))):
      if not any(c["rank"]==rank for c in survivors):
        pool=[c for c in survivors if c["rank"] in choices]
        if pool:
          chosen=min(pool,key=lambda c:(choices.index(c["rank"]),-c["moons"]))
          chosen["rank"]=rank;_rival_news(state,f"{_rival_name(chosen)} becomes {rank} after the disaster.","leadership",(chosen,))
    if state["history"] and state["history"][-1]["moon"]==moon:state["history"][-1]["population"]=len(survivors)
    state["food"]=max(0,state["food"]//2);state["herbs"]=max(0,state["herbs"]//2)
    _rival_news(state,f"Century disaster: {title}. {len(victims)} cats died; {len(survivors)} survived."+(" Lost: "+", ".join(_rival_name(c) for c in victims)+"." if victims else ""),"deaths",victims)
    record["clans"][other.name]={"before":len(living),"deaths":[_rival_name(c) for c in victims],"survivors":len(survivors)}
  game.cur_events_list.insert(1,Single_Event("Regional disaster report: "+"; ".join(f"{name}Clan: {len(data['deaths'])} dead, {data['survivors']} survivors" for name,data in record["clans"].items())+".",["century_disaster","other_clans"]))

def _dawn_action_scale():
  return .15 if "dawn" in clangensim_data else 1

def _dawn_daily_events():
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  if not living:return
  for cat in random.sample(living,min(len(living),max(1,len(living)//8))):
    if random.random()>.38:continue
    others=[c for c in living if c.ID!=cat.ID]
    if others and random.random()<.55:
      other=random.choice(others)
      rel=cat.relationships.get(other.ID)
      positive=not rel or random.random()<max(.15,min(.85,.6+(rel.trust-rel.dislike)/200))
      if rel:
        stat="platonic_like" if positive else "dislike"
        setattr(rel,stat,min(100,getattr(rel,stat)+1))
      line=random.choice(["shares a quiet moment with","exchanges stories with","enjoys spending time with"] if positive else ["disagrees with","has a tense conversation with","feels irritated by"])
      game.cur_events_list.append(Single_Event(f"{cat.name} {line} {other.name}.",["interaction"],[cat.ID,other.ID]))
    else:
      lines=["watches the clouds drift over camp.","takes a moment to rest in a sheltered spot.","listens to the sounds of the territory.","reflects on the day ahead."]
      if cat.moons>=6 and not cat.not_working():lines+=["practices moving quietly through the undergrowth.","checks familiar paths for signs of prey."]
      game.cur_events_list.append(Single_Event(f"{cat.name} {random.choice(lines)}",["misc"],[cat.ID]))

# Dawn recovery uses days, while native monthly condition processing remains
# responsible for serious complications and long-term conditions.
_DAWN_RECOVERY_DAYS={
 "claw-wound":(4,8),"torn claw":(7,14),"small cut":(3,6),"scrapes":(3,7),
 "torn pelt":(7,14),"cat bite":(10,21),"bite-wound":(10,21),
 "sore":(2,5),"bruises":(4,8),"sprain":(10,21),"muscle tear":(21,42),
 "concussion":(14,28),"broken bone":(35,60),"broken ribs":(30,50),
 "broken pelvis":(60,100),"running nose":(4,9),"whitecough":(7,15),
 "greencough":(15,30),"redcough":(30,60),"stomachache":(2,5),
 "diarrhea":(3,8),"an infected wound":(10,24),"a festering wound":(20,40),
 "difficult birth":(21,42),"miscarriage":(10,21),"shock":(2,5),
 "lingering shock":(7,14),"headache":(1,3),"joint pain":(3,8)}
def _dawn_recovery_tick(advance=False):
  state=clangensim_data["dawn"]
  records=state.setdefault("recoveryDays",{})
  active=set()
  for c in Cat.all_cats.values():
    if not _training_member(c):continue
    for kind,conditions in (("injury",c.injuries),("illness",c.illnesses)):
      for name,d in list(conditions.items()):
        if name not in _DAWN_RECOVERY_DAYS:continue
        key=f"{c.ID}:{kind}:{name}";active.add(key)
        low,high=_DAWN_RECOVERY_DAYS[name]
        rec=records.setdefault(key,{"remaining":random.randint(low,high),"lastDay":state["day"],"startedDay":state["day"]})
        if not advance or rec["lastDay"]>=state["day"]:continue
        rec["lastDay"]=state["day"]
        rec["remaining"]-=1
        if rec["remaining"]<=0:
          conditions.pop(name,None);records.pop(key,None)
          game.cur_events_list.append(Single_Event(f"{c.name} has recovered from {name}.",["health"],[c.ID]))
        else:
          # Prevent the monthly timer from prematurely clearing a longer injury.
          d["duration"]=max(2,int((rec["remaining"]+29)//30)+1)
  for key in list(records):
    if key not in active:records.pop(key,None)

def dawn_skip(days):
  state=clangensim_data.get("dawn")
  if state is None or days not in (1,7,30): raise ValueError("Invalid Dawn time skip")
  _repair_admitted_members()
  _story_archive()
  batch=[]
  _dawn_recovery_tick()
  for _ in range(days):
    game.cur_events_list.clear()
    quota=state.get("patrolQuota",{})
    eligible=sum(_training_member(c) and c.status in ("warrior","leader","deputy","apprentice") and not _warrior_disqualified(c) and not _queen_duty(c) and not _recovery_blocks_learning(c) for c in Cat.all_cats.values())
    hunting=min(2,(eligible+1)//2);border=min(2,eligible//2)
    missing_h=max(0,hunting-(quota.get("hunting",0) if quota.get("day")==state["day"] else 0))
    missing_b=max(0,border-(quota.get("border",0) if quota.get("day")==state["day"] else 0))
    state["day"]+=1
    current_patrols.clear()
    game.patrolled.clear()
    game.mediated.clear()
    _dawn_food_day(state["day"])
    _dawn_recovery_tick(advance=True)
    _dawn_recover_energy()
    if state["day"]%30==0:
      _food_log=list(game.freshkill_event_list)
      _native_moonskip()
      game.freshkill_event_list[:0]=_food_log
      _dawn_recovery_tick()
    if missing_h or missing_b:
      game.cur_events_list.append(Single_Event(f"Daily patrol duties incomplete: {missing_h} hunting and {missing_b} border patrols missed.",["misc"],[]))
    if len(set(game.clan.starclan_cats))>=9:state["nineLivesEstablished"]=True
    _dawn_daily_events()
    if state['day']%7==0 and state['day']%30!=0:_autonomy_tick()
    if state["day"]%30!=0 and random.random()<.35:_extra_everyday_events()
    _story_archive()
    batch.extend(game.cur_events_list)
  game.cur_events_list[:]=batch

def moonskip():
  if "dawn" in clangensim_data: return dawn_skip(30)
  return _native_moonskip()

# Shared persistent event journal and follow-up arcs.
def _story_journal():
  return clangensim_data.setdefault("story_journal_v1",{"events":[],"arcs":[],"cooldowns":{}})
def _story_archive():
  journal=_story_journal()
  moon=game.clan.age
  day=clangensim_data.get("dawn",{}).get("day")
  seen={(e["moon"],e.get("day"),e["text"],tuple(e["cats_involved"])) for e in journal["events"] if e["moon"]==moon}
  for event in game.cur_events_list:
    if not _clan_event_visible(event):continue
    ids=list(event.cats_involved or [])
    key=(moon,day,event.text,tuple(ids))
    if key in seen:continue
    seen.add(key)
    journal["events"].append({"moon":moon,"day":day,"text":event.text,"types":list(event.types),"cats_involved":ids})

def _legacy_snapshot():
  state=clangensim_data.setdefault("clan_legacy_v1",{"started":game.clan.age,"achievements":{},"records":{}})
  members={c.ID:c for c in _org_members()}
  living=[c for c in members.values() if _training_member(c)]
  # Compute longest documented biological ancestry, excluding adoption and outside-only ancestors.
  # Iterative traversal avoids recursion limits in long campaigns; cycles remain uncounted.
  depths={}
  remaining=set(members)
  while remaining:
    progressed=False
    for cid in list(remaining):
      c=members[cid]
      parents=[p for p in (c.parent1,c.parent2) if p in members]
      if any(p not in depths for p in parents):continue
      depths[cid]=1+max((depths[p] for p in parents),default=0)
      remaining.remove(cid)
      progressed=True
    if not progressed:break
  born=sum(bool(c.parent1 or c.parent2) for c in members.values())
  generation=max(depths.values(),default=0)
  def unlock(key,title,description):
    state["achievements"].setdefault(key,{"title":title,"description":description,"moon":game.clan.age})
  for threshold in (12,50,100,250,500,1000):
    if game.clan.age>=threshold:unlock("moon"+str(threshold),f"{threshold} Moons","Reach this Clan age.")
  for threshold in (3,5,10,20,50):
    if generation>=threshold:unlock("gen"+str(threshold),f"Generation {threshold}","Reach this documented biological lineage depth.")
  for threshold in (10,25,50,100):
    if len(living)>=threshold:unlock("pop"+str(threshold),f"Clan of {threshold}","Reach this living population.")
  def record(key,title,value,cat=None):
    old=state["records"].get(key)
    if old is None or value>old["value"]:
      state["records"][key]={"title":title,"value":value,"moon":game.clan.age,"cat":cat.ID if cat else None,"name":str(cat.name) if cat else None}
  record("population","Largest living population",len(living))
  record("lineage","Deepest documented lineage",generation)
  record("members","Total recorded Clan members",len(members))
  if members:
    oldest=max(members.values(),key=lambda c:c.moons)
    record("age","Longest recorded lifespan",oldest.moons,oldest)
    counts={cid:0 for cid in members}
    for c in members.values():
      for pid in set((c.parent1,c.parent2)):
        if pid in counts:counts[pid]+=1
    parent=max(members.values(),key=lambda c:counts[c.ID])
    record("children","Most biological children",counts[parent.ID],parent)
  return state

def get_story_journal():
  _story_archive()
  return to_js(dict(_story_journal(),legacy=_legacy_snapshot()),dict_converter=js.Object.fromEntries)

_STORY_TEMPLATES={
 "friendship":("A fractured friendship","An old disagreement still weighs on {a} and {b}.","{a} and {b} finally talk through their differences.","{a} struggles to forgive {b}, and their resentment deepens."),
 "grief":("Learning to live with loss","{a} finds themself thinking about {b} again.","{a} finds comfort in remembering the good times with {b}.","{a} finds the absence of {b} especially painful this moon."),
 "recovery":("The road to recovery","{a} worries about returning to ordinary life after being unwell.","{a} feels more confident about returning to their duties.","{a} is frustrated by how difficult recovery has been."),
 "mentor":("Growing into a new role","{a} reflects on their training and the expectations placed on them.","{a} begins to feel proud of their progress.","{a} worries that they have not lived up to expectations."),
 "family":("A changing family","{a} reflects on the changes in their family.","{a} finds joy in their growing family.","{a} feels overwhelmed by the changes in their family."),
 "romance":("Building a life together","{a} and {b} consider what their future together might look like.","{a} and {b} grow more comfortable relying on one another.","{a} and {b} struggle to agree on their hopes for the future."),
 "belonging":("Finding belonging","{a} wonders what it means to belong here.","{a} begins to feel at home among their Clanmates.","{a} still feels like an outsider."),
 "ambition":("A personal ambition","{a} wonders what they want to achieve in their lifetime.","{a} feels encouraged to pursue their goals.","{a} doubts whether their goals are within reach.")
}
_STORY_TEMPLATES.update({"gifted":["The gifted apprentice","{a} begins to attract attention for their unusual aptitude.","{a} learns to take pride in their progress without comparing themself to others.","{a} feels burdened by everyone's expectations."],"elder_legacy":["The elder's legacy","{a} begins reflecting on the knowledge they could pass on.","{a} finds renewed purpose in sharing their experience.","{a} worries their experience will be forgotten."],"leadership_burden":["The burden of leadership","{a} finds the responsibilities of leadership weighing heavily on them.","{a} finds a better balance between duty and rest.","{a} struggles to find time for themself."],"specialist":["An unexpected talent","{a} begins to recognize a particular strength in their work.","{a} feels encouraged to develop their talent further.","{a} worries they are not using their abilities well."],"healer":["The healer's burden","{a} reflects on the responsibility of caring for sick Clanmates.","{a} accepts that even skilled healers cannot control every outcome.","{a} continues to worry about their patients."],"parent":["The protective parent","{a} finds it difficult to watch their kits grow more independent.","{a} learns to trust their kits to make their own choices.","{a} still worries about their kits facing danger."],"elite":["The reluctant Elite","{a} begins questioning the demands of Elite service.","{a} feels more confident about their place on the team.","{a} remains uncertain about accepting dangerous duties."],"overlooked":["The overlooked warrior","{a} wonders whether their efforts are noticed by the Clan.","{a} finds satisfaction in their contributions.","{a} feels increasingly discouraged."]})
def _accessible_role(cat):
  rec=_development_record(cat)
  points=_special_skill_record(cat)["points"]
  choices=[]
  for target in ("medicine cat apprentice","mediator apprentice"):
    mentors=_career_mentors(cat,target)
    if mentors:
      skills=_DEV_ASSESSMENTS[target]
      score=sum(points[k] for k in skills)/len(skills)+(30 if rec["enjoys"] in skills else 0)
      choices.append((score,target,mentors))
  if cat.moons>=15 and any(c.moons<6 and _training_member(c) for c in Cat.all_cats.values()):
    choices.append((points["kit care"]+(30 if rec["enjoys"]=="kit care" else 0),"nursery",[]))
  return max(choices,key=lambda x:x[0],default=None)

def _disability_role_tick():
  for c in list(Cat.all_cats.values()):
    if not _training_member(c):continue
    mandatory=_warrior_disqualified(c)
    if not mandatory and not any(isinstance(record,dict) and record.get("severity")=="severe" for record in c.permanent_condition.values()):continue
    if not mandatory:
      if c.status not in ("apprentice","warrior") or _queen_duty(c):continue
      leader=game.clan.leader
      trait=_survival_trait_label(leader) if leader else ""
      biased=_feature_enabled("clan politics") and trait in ("cruel","bloodthirsty","cold","strict")
      record=_development_record(c)
      if record.get("disabilityRoleReviewed"):continue
      record["disabilityRoleReviewed"]=True
      if not biased and random.random()<.15:continue
      if biased:
        game.cur_events_list.append(Single_Event(f"{leader.name} refuses to give {c.name} a fair chance at warrior duties because of their disability.",["misc"],[leader.ID,c.ID]))
    if c.status not in ("apprentice","warrior","deputy","leader") and not (c.status=="elder" and _development_record(c).get("accessiblePending") and _accessible_role(c)):continue
    if c.status=="warrior" and _parenthood_record(c)["career"] in ("training","permanent queen","nursery caretaker"):continue
    old=c.status
    choice=_accessible_role(c)
    if old=="leader":
      game.clan.leader=None
      game.clan.leader_lives=0
      game.clan.leader_predecessors+=1
    elif old=="deputy":
      game.clan.deputy=None
      game.clan.deputy_predecessors+=1
    rec=_development_record(c)
    if choice:
      rec.pop("accessiblePending",None)
      _,target,mentors=choice
      if target=="nursery":
        c.status_change("warrior",resort=True)
        parent=_parenthood_record(c)
        parent["career"]="training";parent["training"]=0
        label="nursery caretaker"
      else:
        rec["retraining"]={"started":game.clan.age,"healthyMoons":0,"suffix":c.name.suffix,"oldRole":old}
        rec["career"]=None;rec["careerAchieved"]=False;rec["assessment"]=None
        c.status_change(target,resort=True)
        c.update_mentor()
        label=_TRAINING_PROMOTION[target]
      game.cur_events_list.append(Single_Event(f"{c.name} leaves field duties because of a limiting disability and begins training as a {label}.",["health","misc"],[c.ID]))
    else:
      c.status_change("elder",resort=True)
      rec["accessiblePending"]=True
      game.cur_events_list.append(Single_Event(f"{c.name} rests in camp until a suitable accessible role becomes available.",["health","misc"],[c.ID]))

def _kit_disability_notices():
  # Persist per-cat diagnoses; do not repeat announcements after reload.
  records=clangensim_data.setdefault("kit_disability_notices_v1",{})
  for c in Cat.all_cats.values():
    if not _training_member(c) or c.moons>=6:continue
    known=records.setdefault(c.ID,[])
    for name,condition in c.permanent_condition.items():
      if name in known:continue
      if (condition.get("moons_until") or 0)>0:continue
      known.append(name)
      game.cur_events_list.append(Single_Event(f"The medicine cats discover that {c.name} has a permanent condition: {name}. The nursery will help them adapt.",["health","misc"],[c.ID]))

_STORY_FOLLOWUPS={
 "friendship":("{a} gives {b} some space, hoping their next conversation will go better.","{a} and {b} attempt to rebuild trust through small acts of kindness."),
 "grief":("{a} shares a favorite memory of {b} with a Clanmate.","{a} finds that familiar routines still remind them of {b}."),
 "family":("{a} asks the nursery staff for advice about their changing responsibilities.","{a} considers how to balance family life with their other duties."),
 "romance":("{a} and {b} discuss what they each need from their relationship.","{a} makes time for {b} despite their other responsibilities."),
 "mentor":("{a} asks for feedback on a difficult task.","{a} tries a different approach to a familiar challenge."),
 "recovery":("{a} adjusts their routine to avoid overexertion.","{a} asks a Clanmate for help with a difficult task.")
}
def _story_tick():
  if not _feature_enabled("story arcs"):return
  j=_story_journal();moon=game.clan.age
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  active=[x for x in j["arcs"] if x["status"]=="active"]
  touched=set()
  def emit(arc,text):
    a=Cat.all_cats.get(arc["cats"][0]);b=Cat.all_cats.get(arc["cats"][-1])
    line=text.format(a=str(a.name) if a else "A Clanmate",b=str(b.name) if b else "a lost Clanmate")
    arc["chapters"].append({"moon":moon,"text":line})
    game.cur_events_list.append(Single_Event(line,["storyline",arc["kind"]],arc["cats"]))
  for arc in active:
    if moon<arc["next"]:continue
    if touched.intersection(arc["cats"]):continue
    if arc["kind"] not in _STORY_TEMPLATES:arc["status"]="interrupted";continue
    a=Cat.all_cats.get(arc["cats"][0]);b=Cat.all_cats.get(arc["cats"][-1])
    if not a or not _training_member(a) or (arc["kind"] in ("friendship","romance") and (not b or not _training_member(b))):
      arc["status"]="interrupted";continue
    if arc["kind"]=="romance" and b.ID not in a.mate:arc["status"]="interrupted";continue
    if arc["kind"]=="gifted" and a.status not in ("apprentice","medicine cat apprentice","mediator apprentice"):arc["status"]="resolved";continue
    if arc["kind"]=="parent" and not _queen_duty(a):arc["status"]="resolved";continue
    touched.update(arc["cats"])
    rec=_development_record(a);rel=a.relationships.get(b.ID) if b and b!=a else None
    chance=.55+(rec["emotions"].get("confidence",50)-50)/200
    if rel and arc["kind"] in ("friendship","romance"):chance+=(rel.trust-rel.dislike)/250
    positive=random.random()<max(.15,min(.85,chance))
    template=_STORY_TEMPLATES[arc["kind"]][2 if positive else 3]
    if not positive and len(arc["chapters"])>1:
      options=_STORY_FOLLOWUPS.get(arc["kind"],("{a} tries a new approach and asks a trusted Clanmate for advice.","{a} takes time to reconsider what matters most to them."))
      template=options[min(len(arc["chapters"])-2,1)] if len(arc["chapters"])<4 else "{a} decides to put the matter aside for now, even though it remains unresolved."
    emit(arc,template)
    if game.clan.game_mode!="classic":
      _dev_emotion(rec,stress=-5 if positive else 5,confidence=4 if positive else -3)
      _dev_memory(a,arc["chapters"][-1]["text"],"positive" if positive else "negative")
      if rel and arc["kind"] in ("friendship","romance"):
        rel.trust=max(0,min(100,rel.trust+(4 if positive else -4)))
    arc["status"]="resolved" if positive else "interrupted" if len(arc["chapters"])>=5 else "active"
    if arc["status"]!="active":j["cooldowns"][arc["kind"]+":"+":".join(sorted(arc["cats"]))]=moon
    arc["next"]=moon+random.randint(2,5)
  if len(active)>=max(2,min(12,len(living)//3+1)):return
  candidates=[]
  for event in list(game.cur_events_list):
    if "storyline" in event.types:continue
    ids=[cid for cid in (event.cats_involved or []) if cid in Cat.all_cats]
    live=[cid for cid in ids if _training_member(Cat.all_cats[cid])]
    dead=[cid for cid in ids if Cat.all_cats[cid].dead]
    t=event.text.lower();kind=None;pair=live[:1]
    if dead and live:kind="grief";pair=[live[0],dead[0]]
    elif len(live)>=2 and ("new_mates" in event.types or "became mates" in t):kind="romance";pair=live[:2]
    elif len(live)>=2 and any(w in t for w in ("argue","argument","disagreement","quarrel")):kind="friendship";pair=live[:2]
    elif "health" in event.types and any(w in t for w in ("recover","healed")):kind="recovery"
    elif any(w in t for w in ("gave birth","expecting kits","pregnant")):kind="family"
    elif "ceremony" in event.types or "ceremonies" in event.types:kind="mentor"
    elif "recruitment" in t or "accepted as" in t:kind="belonging"
    if kind and pair:candidates.append((kind,pair))
  if living and random.random()<.12:candidates.append(("ambition",[random.choice(living).ID]))
  for c in living:
    if random.random()>.09:continue
    kinds=[]
    if c.status in ("apprentice","medicine cat apprentice","mediator apprentice") and max(_special_skill_record(c)["aptitude"].values())>=3:kinds.append("gifted")
    if c.status=="elder":kinds.append("elder_legacy")
    if c.status in ("leader","deputy"):kinds.append("leadership_burden")
    if c.status=="medicine cat":kinds.append("healer")
    if c.status=="warrior":kinds.append("overlooked")
    if max(_special_skill_record(c)["points"].values())>=80:kinds.append("specialist")
    if _queen_duty(c):kinds.append("parent")
    if c.ID in clangensim_data.get("elites_v1",{}).get("members",{}):kinds.append("elite")
    if kinds:candidates.append((random.choice(kinds),[c.ID]))
  random.shuffle(candidates)
  for kind,ids in candidates:
    key=kind+":"+":".join(sorted(ids))
    if touched.intersection(ids):continue
    if moon-j["cooldowns"].get(key,-100)<36 or random.random()>.45:continue
    if any(x["status"]=="active" and set(x["cats"]).intersection(ids) for x in j["arcs"]):continue
    if any(x["status"]=="active" and set(x["cats"])==set(ids) and x["kind"]==kind for x in j["arcs"]):continue
    arc={"id":str(uuid.uuid4()),"kind":kind,"title":_STORY_TEMPLATES[kind][0],"cats":ids,"start":moon,"next":moon+random.randint(2,5),"status":"active","chapters":[]}
    j["arcs"].append(arc);j["cooldowns"][key]=moon
    emit(arc,_STORY_TEMPLATES[kind][1]);break

def _vacant_role_volunteers():
  # A vacancy can motivate an apprentice to study independently until a mentor exists.
  for role,probability in (("medicine cat",.65),("mediator",.40)):
    target=role+" apprentice"
    living=[c for c in Cat.all_cats.values() if _training_member(c)]
    if any(c.status in (role,target) for c in living):continue
    candidates=[c for c in living if c.status=="apprentice" and c.moons>=6 and not _recovery_blocks_learning(c)]
    if not candidates or random.random()>=probability:continue
    c=max(candidates,key=lambda a:sum(_special_skill_record(a)["points"][k] for k in _DEV_ASSESSMENTS[target])+random.random()*20)
    c.status_change(target,resort=True)
    c.update_mentor()
    game.cur_events_list.append(Single_Event(f"{c.name} volunteers to train as a {role} because the Clan has none.",["ceremony"],[c.ID]))

def _milestone_snapshot():
  living={c.ID:c for c in Cat.all_cats.values() if _training_member(c)}
  bonds={}
  for aid,a in living.items():
    for bid,r in a.relationships.items():
      if bid not in living or aid>=bid:continue
      reverse=living[bid].relationships.get(aid)
      if not reverse:continue
      labels=[]
      if all(x.platonic_like>=85 and x.trust>=75 and x.dislike<25 for x in (r,reverse)):labels.append("best friends")
      if all(x.dislike>=75 for x in (r,reverse)):labels.append("enemies")
      if all(x.dislike>=50 and x.jealousy>=40 for x in (r,reverse)):labels.append("bitter rivals")
      if labels:bonds[(aid,bid)]=set(labels)
  reps={cid:set(_survival_reputation_labels(c))-{"not yet established"} for cid,c in living.items()}
  return bonds,reps

def _announce_milestones(before):
  old_bonds,old_reps=before
  bonds,reps=_milestone_snapshot()
  for (aid,bid),labels in bonds.items():
    for label in sorted(labels-old_bonds.get((aid,bid),set())):
      a,b=Cat.all_cats[aid],Cat.all_cats[bid]
      game.cur_events_list.append(Single_Event(f"{a.name} and {b.name} became {label}!",["relationship_milestone"],[aid,bid]))
  for cid,labels in reps.items():
    for label in sorted(labels-old_reps.get(cid,set())):
      c=Cat.all_cats[cid]
      game.cur_events_list.append(Single_Event(f"{c.name} earned a new reputation: {label}.",["reputation_milestone"],[cid]))

def _afterlife_judgment():
  records=clangensim_data.setdefault("afterlife_judgments_v1",{})
  admitted=set(clangensim_data.get("recruitment_members",[]))
  for c in Cat.all_cats.values():
    if not c.dead or c.ID not in admitted or c.ID in records:continue
    cases=[x for x in _justice_state()["cases"] if x["actor"]==c.ID and x.get("guilty")]
    murders=(History.get_murders(c) or {}).get("is_murderer",[])
    murder_cases=[x for x in cases if x["offense"]=="murder"]
    cruelty=[x for x in cases if x["offense"] in ("abuse authority","deliberate injury","betrayal","bullying") and not x.get("reformed")]
    redeemed=bool(murder_cases) and all(x.get("reformed") and x.get("remorse")=="regrets it" for x in murder_cases) and len(murders)<=len(murder_cases)
    condemned=(bool(murders or murder_cases) and not redeemed) or len(cruelty)>=3
    records[c.ID]={"destination":"dark forest" if condemned or c.df else "unchanged","moon":game.clan.age}
    if not condemned or c.df:continue
    if c.ID in game.clan.starclan_cats:game.clan.starclan_cats.remove(c.ID)
    c.df=True
    c.outside=False
    game.clan.add_to_darkforest(c)
    game.cur_events_list.append(Single_Event(f"{c.name} is denied a place in StarClan and walks into the Dark Forest because of their actions in life.",["misc"],[c.ID]))

def _native_moonskip():
  _repair_missing_ranks()
  _repair_admitted_members()
  _story_archive()
  _initialize_closed_clan()
  _migrate_grief_severity()
  _org_snapshot()
  org_before={c.ID:c.dead for c in _org_members()}
  _rival_states()
  milestone_before=_milestone_snapshot()
  bond_before=_bond_snapshot()
  _development_before_moon()
  game.clan.clan_settings['12_moon_graduation'] = False
  game.config['graduation']['min_graduating_age']=6 if clangensim_data.get("generations") else 8
  before_mates = _survival_mate_pairs()
  _disability_role_tick()
  _chronic_prepare()
  cough_before=_cough_prepare()
  _learning_recovery_snapshot.clear()
  _learning_recovery_snapshot.update(c.ID for c in Cat.all_cats.values() if _survival_active(c) and _recovery_blocks_learning(c))
  # Temporarily reduce native random death and illness/injury incidence for this save only.
  adjusted=[]
  if clangensim_data.get("generations"):
    for section,keys,mult in (("death_related",("leader_death_chance","classic_death_chance","expanded_death_chance","cruel season_death_chance"),5),("condition_related",("expanded_illness_chance","expanded_injury_chance"),3)):
      config=game.config[section]
      for key in keys:
        if key in config:
          adjusted.append((config,key,config[key]));config[key]*=mult
  try:
    events_class.one_moon()
  except Exception:
    _learning_recovery_snapshot.clear()
    raise
  finally:
    for config,key,value in adjusted:config[key]=value
  _cough_tick(cough_before)
  _survival_record_native_mates(before_mates)
  _repair_outsider_afterlife()
  arrivals = _review_newcomers()
  for event in game.cur_events_list:_clean_clan_mourning(event)
  if arrivals:
    game.cur_events_list.append(Single_Event(
      "Recruitment: " + ", ".join(arrivals) + " await your decision in Cats > Pending recruits.",
      "misc"
    ))
  _survival_story_events()
  _survival_social_events()
  _survival_role_events()
  _vacant_role_volunteers()
  _survival_mate_formation()
  _generations_family_deadline()
  _medical_tick()
  _disability_role_tick()
  _chronic_tick()
  _special_skill_tick()
  _retraining_tick()
  _survival_ambition_events()
  _rival_tick()
  _century_disaster()
  _development_after_moon()
  _parenthood_tick()
  _career_specialty_tick()
  _nursery_tick()
  _autonomy_tick()
  _justice_tick()
  _war_capture_event()
  _afterlife_judgment()
  _bond_reconcile()
  _personal_story_moments()
  _bond_capture(bond_before)
  _therapy_tick()
  _family_tick()
  _mediator_autonomy()
  _org_after_moon(org_before)
  _kit_disability_notices()
  _story_tick()
  _extra_everyday_events()
  _unique_clan_names()
  _announce_milestones(milestone_before)
  _legacy_snapshot()
  _story_archive()
  _learning_recovery_snapshot.clear()
  current_patrols.clear()


# Capture actual bounded changes from native interaction handlers, not guessed
# amounts from the low/medium/high description. Store in event text so native
# event serialization preserves the information across reloads.
from scripts.cat_relations.relationship import Relationship as _EventRelationship
from scripts.events_module.relationship.romantic_events import Romantic_Events as _EventRomance
from scripts.events_module.relationship.group_events import GroupEvents as _EventGroup
import re as _event_re
_EVENT_STATS=("romantic_love","platonic_like","dislike","admiration","comfortable","jealousy","trust")
_EVENT_LABELS={"romantic_love":"romantic love","platonic_like":"platonic like","comfortable":"comfort"}
_EVENT_EFFECT_RE=_event_re.compile(r"\s*\((?:(?:low|medium|high) )?(?:positive|negative|neutral) effect\)\s*$",_event_re.I)
def _event_rel_snapshot(cats):
  ids={c.ID for c in cats if c is not None}
  return {(c.ID,tid):tuple(getattr(rel,k) for k in _EVENT_STATS)
    for c in cats if c is not None for tid,rel in c.relationships.items() if tid in ids and tid!=c.ID}
def _event_exact_effects(start,before,cats):
  after=_event_rel_snapshot(cats)
  for event in game.cur_events_list[start:]:
    if "relation" not in event.types or not _EVENT_EFFECT_RE.search(event.text):
      continue
    ids=set(event.cats_involved)
    parts=[]
    unknown=False
    for (aid,bid),values in sorted(after.items()):
      if aid not in ids or bid not in ids:continue
      if (aid,bid) not in before:
        unknown=True
        continue
      diffs=[f"{new-old:+g} {_EVENT_LABELS.get(k,k)}" for k,old,new in zip(_EVENT_STATS,before[(aid,bid)],values) if new!=old]
      if diffs:
        a,b=Cat.all_cats.get(aid),Cat.all_cats.get(bid)
        if a and b:parts.append((aid,bid,", ".join(diffs)))
    if len(parts)==1:
      labels=[parts[0][2]]
    else:
      labels=[f"{Cat.all_cats[aid].name} → {Cat.all_cats[bid].name}: {changes}" for aid,bid,changes in parts]
    if unknown: labels.append("new relationship: exact changes unavailable")
    suffix=" ("+"; ".join(labels)+")" if labels else " (no stat changes)"
    old_text=event.text
    event.text=_EVENT_EFFECT_RE.sub("",old_text)+suffix
    # Update the corresponding recent relationship log entries as well.
    for aid,bid in after:
      if aid not in ids or bid not in ids:continue
      cat=Cat.all_cats.get(aid)
      rel=cat.relationships.get(bid) if cat else None
      if rel:
        for i in range(max(0,len(rel.log)-3),len(rel.log)):
          if rel.log[i].startswith(old_text+" - "):
            rel.log[i]=event.text+rel.log[i][len(old_text):]
_original_event_interaction=_EventRelationship.start_interaction
def _exact_single_interaction(self):
  cats=[self.cat_from,self.cat_to]
  before=_event_rel_snapshot(cats)
  start=len(game.cur_events_list)
  result=_original_event_interaction(self)
  _event_exact_effects(start,before,cats)
  return result
_EventRelationship.start_interaction=_exact_single_interaction
_original_event_romance=_EventRomance.start_interaction
def _exact_romantic_interaction(cat_from,cat_to):
  cats=[cat_from,cat_to]
  before=_event_rel_snapshot(cats)
  start=len(game.cur_events_list)
  result=_original_event_romance(cat_from,cat_to)
  _event_exact_effects(start,before,cats)
  return result
_EventRomance.start_interaction=staticmethod(_exact_romantic_interaction)
_original_event_group=_EventGroup.start_interaction
def _exact_group_interaction(cat,interact_cats):
  cats=list({c.ID:c for c in [cat]+list(interact_cats) if c is not None}.values())
  before=_event_rel_snapshot(cats)
  start=len(game.cur_events_list)
  result=_original_event_group(cat,interact_cats)
  _event_exact_effects(start,before,cats)
  return result
_EventGroup.start_interaction=staticmethod(_exact_group_interaction)

def _clan_event_visible(event):
  ids=event.cats_involved or []
  if isinstance(ids,str):ids=[ids]
  if not ids:return True
  members=set(game.clan.clan_cats)
  admitted=set(clangensim_data.get("recruitment_members",[]))
  if "birth_death" in event.types or "death" in event.types or _event_re.search(r"\b(died|dead|death|killed|passed away)\b",event.text,_event_re.I):
    deceased=[cid for cid in ids if Cat.all_cats.get(cid) is not None and Cat.all_cats[cid].dead]
    if deceased:return any(cid in admitted for cid in deceased)
  return any(cid in admitted for cid in ids)

def _repair_outsider_afterlife():
  admitted=set(clangensim_data.get("recruitment_members",[]))
  rejected=set(clangensim_data.get("declined_recruits",[]))|set(clangensim_data.get("pending_recruits",{}))|set(clangensim_data.get("outside_parents_v1",{}))
  for c in Cat.all_cats.values():
    if not c.dead or c.ID in admitted or c.ID not in rejected:continue
    if c.ID in game.clan.starclan_cats:game.clan.starclan_cats.remove(c.ID)
    if not c.outside:
      c.outside=True
      c.df=False
      game.clan.add_to_unknown(c)

def _clean_clan_mourning(event):
  ids=event.cats_involved or []
  if isinstance(ids,str):ids=[ids]
  admitted=set(clangensim_data.get("recruitment_members",[]))
  outsiders=[cid for cid in ids if cid not in admitted and Cat.all_cats.get(cid) and Cat.all_cats[cid].dead]
  if not outsiders:return
  if not any(x in event.text.lower() for x in ("taken their place in starclan","final resting place","circle of mourners","mourns their loss")):return
  members=[cid for cid in ids if cid in admitted and Cat.all_cats.get(cid) and Cat.all_cats[cid].dead]
  if not members:return
  names=", ".join(str(Cat.all_cats[cid].name) for cid in members)
  event.text=f"The Clan mourns the loss of {names}. Clanmates gather to remember their lives."
  event.cats_involved=members

def _manual_mentor_event(event):
  _clean_clan_mourning(event)
  data=dict(vars(event))
  message=data.get("text","")
  if not any(phrase in message.lower() for phrase in ("someone to mentor","guidance of a mentor","without a mentor","wishes they had a mentor")):
    return data
  for cid in data.get("cats_involved",[]):
    cat=Cat.all_cats.get(cid)
    if cat and not cat.dead and cat.status in ("apprentice","medicine cat apprentice","mediator apprentice"):
      options=(f"{cat.name} is excited to find out who will be chosen as their mentor.",f"{cat.name} wonders who will guide their training.",f"{cat.name} feels a little nervous about meeting their future mentor.")
      data["text"]=options[sum(ord(ch) for ch in str(cid))%len(options)]
      break
  return data

def get_events():
  _repair_outsider_afterlife()
  return to_js([_manual_mentor_event(event) for event in game.cur_events_list if _clan_event_visible(event)], dict_converter=js.Object.fromEntries)

def start_patrol(patrol_members, patrol_type, destination=None):
  patrol_members = list(patrol_members)
  if not patrol_members or len(set(patrol_members)) != len(patrol_members) or len(patrol_members)>6:
    raise ValueError("Select between one and six distinct cats.")
  patrol_members_obj = list(map(lambda cat_id : Cat.all_cats[cat_id], patrol_members))
  for cat in patrol_members_obj:
    if not _is_patrollable(cat):
      raise ValueError(f"{cat.name} is unavailable for patrol this moon.")
    if cat.status == "medicine cat" or cat.status == "medicine cat apprentice":
      patrol_type = "med"

  if "dawn" in clangensim_data and any(not _dawn_patrol_available(c,patrol_type) for c in patrol_members_obj):raise ValueError("Not enough energy or daily patrol allowance.")
  for cat in patrol_members_obj:
    if any(x in _justice_restrictions(cat) for x in ("supervised patrols","camp restriction")) and not any(c.ID!=cat.ID and c.status in ("warrior","deputy","leader","medicine cat") and not _justice_restrictions(c) for c in patrol_members_obj):raise ValueError("Restricted cat requires an unrestricted adult on patrol.")
  # Use highest ranked selected eligible substitute, at most one apprentice
  # per substitute. Other ordinary patrol compositions remain available.
  temporary={}
  reserved=set()
  for cat in sorted(patrol_members_obj,key=lambda c:(-c.moons,c.ID)):
    if cat.status not in ("apprentice","medicine cat apprentice"):continue
    mentor=_training_mentor(cat)
    if mentor is not None and mentor.ID in patrol_members and _is_patrollable(mentor):
      continue
    if mentor is None or not _is_patrollable(mentor) or "mentor restriction" in _justice_restrictions(mentor):
      outside_selection={c.ID for c in Cat.all_cats.values() if c.ID not in patrol_members}
      substitute=_patrol_substitute(cat,outside_selection|reserved)
      if substitute:
        temporary[cat.ID]=substitute.ID
        reserved.add(substitute.ID)
  for c in patrol_members_obj:
    if _personality_refuses(c,patrol_type):raise ValueError(f"{c.name} refuses this patrol and needs rest.")
  id = str(uuid.uuid4())
  if "dawn" in clangensim_data and not game.clan.all_clans and patrol_type in ("hunting","border","training","med"):
    from types import SimpleNamespace
    encounter=_dawn_choose_encounter(patrol_type)
    current_patrols[id]=SimpleNamespace(patrol_cats=patrol_members_obj,dawn_solo=True,kind=patrol_type,encounter=encounter,survival_temporary_mentors=temporary)
    return to_js({"text":f"{patrol_members_obj[0].name}: "+encounter[0],"canAntagonize":False,"uuid":id,"patrolArt":""},dict_converter=js.Object.fromEntries)
  if destination and not any(x[0]==destination and x[2]==patrol_type for x in _TERRITORY_SITES):raise ValueError("Choose a location matching the patrol type.")
  patrol = Patrol()
  patrol.survival_destination = destination
  patrol.survival_skill_type = patrol_type
  patrol.survival_temporary_mentors=temporary
  # Native add_patrol_cats marks participants used during setup. Reserve
  # them via current_patrols instead, and only spend the turn on completion.
  previous_patrolled = list(game.patrolled)
  try:
    intro = patrol.setup_patrol(patrol_members_obj, patrol_type)
    if temporary:
      intro="; ".join(f"{Cat.all_cats[mid].name} is supervising {Cat.all_cats[aid].name} while their mentor recovers" for aid,mid in temporary.items())+".\n\n"+intro
    if destination: intro="Destination: "+next(x[1] for x in _TERRITORY_SITES if x[0]==destination)+".\n\n"+intro
    p = {
      "text": intro,
      "canAntagonize": len(patrol.patrol_event.antag_success_outcomes) > 0,
      "uuid": id,
      "patrolArt": patrol.patrol_event.patrol_art,
    }
  finally:
    game.patrolled[:] = previous_patrolled
  current_patrols[id] = patrol
  return to_js(p, dict_converter=js.Object.fromEntries)

_TERRITORY_SITES=(
 ("woodland","Woodland","hunting","hunting",2),
 ("riverbank","Riverbank","hunting","agility",2),
 ("meadow","Herb meadow","med","herbs",0),
 ("barn","Abandoned barn","border","tracking",0),
 ("cliffs","Rocky cliffs","border","agility",0),
 ("foxden","Fox den","border","combat",0),
 ("oak","Old oak","training","teaching",0),
 ("thicket","Bramble thicket","hunting","tracking",1),
 ("hollow","Sheltered hollow","border","tracking",0),
 ("spring","Hidden spring","med","tracking",0),
)

def _territory_patrol(patrol):
  if not getattr(patrol,"survival_skill_success",False):return ""
  cats=[c for c in patrol.patrol_cats if _survival_active(c)]
  if not cats:return ""
  kind=getattr(patrol,"survival_skill_type","")
  state=clangensim_data.setdefault("territory_v1",{})
  sites=[x for x in _TERRITORY_SITES if x[2]==kind]
  if not sites:return ""
  destination=getattr(patrol,"survival_destination",None)
  if destination:sites=[x for x in sites if x[0]==destination]
  unknown=[x for x in sites if x[0] not in state]
  tracking=max(_special_skill_record(c)["points"]["tracking"] for c in cats)
  if unknown and random.random()<.12+tracking/400:
    key,name,_,skill,bonus=random.choice(unknown)
    state[key]={"name":name,"discovered":game.clan.age,"discoverers":[c.ID for c in cats],"visits":1,"lastVisit":game.clan.age}
    line=f"The patrol discovers {name.lower()}! This location is now part of the Clan's known territory."
    for c in cats:_dev_memory(c,f"Helped discover {name.lower()}.","positive")
  else:
    known=[x for x in sites if x[0] in state]
    if not known or (not destination and random.random()>=.35):return ""
    key,name,_,skill,bonus=random.choice(known)
    state[key]["visits"]+=1
    state[key]["lastVisit"]=game.clan.age
    line=f"The patrol revisits {name.lower()}."
  if bonus and game.clan.freshkill_pile:
    game.clan.freshkill_pile.add_freshkill(bonus)
    line+=f" The familiar hunting ground provides {bonus} extra prey."
  for c in cats:_special_skill_gain(c,skill,.6)
  game.cur_events_list.append(Single_Event(line,["misc"],[c.ID for c in cats]))
  return line

def finish_patrol(id, action):
  _initialize_closed_clan()
  patrol = current_patrols.pop(id)
  if getattr(patrol,"dawn_solo",False):
    cats=patrol.patrol_cats
    if any(not _is_patrollable(c) for c in cats):raise CatCantWork
    _spend_patrol(patrol)
    if action=="decline":return to_js(["The patrol returns to camp.","No encounter resolved.",None])
    return _dawn_resolve_encounter(patrol)
  if action == "decline":
    # A refusal is a completed decision, not a new patrol or a reroll.
    # Do not invoke encounter outcomes, recruitment, or skill rewards.
    try:
      text, _, _ = patrol.proceed_patrol("decline")
      if not text or text.startswith("Error") or "report as a bug" in text:
        text = "The patrol decides not to get involved and returns to camp."
    except Exception as exc:
      print("Decline narrative fallback:", exc)
      text = "The patrol decides not to get involved and returns to camp."
    _spend_patrol(patrol)
    return to_js([str(text), "Patrol declined. The cats return to camp without resolving the encounter. Their patrol allowance is used for this turn.", None])
  if any(not _is_patrollable(c) for c in patrol.patrol_cats):
    raise CatCantWork
  _spend_patrol(patrol)
  before={c.ID:(c.dead,c.outside,set(c.injuries),set(c.illnesses)) for c in patrol.patrol_cats}
  outcome = list(patrol.proceed_patrol(action))
  details=[]
  kind=getattr(patrol,"survival_skill_type","")
  relevant=_SPECIAL_PATROL_SKILLS.get(kind,())
  for c in patrol.patrol_cats:
    dead,outside,injuries,illnesses=before[c.ID]
    skilltext=", ".join(f"{skill} {round(_special_skill_record(c)['points'][skill])}/100" for skill in relevant)
    if c.dead and not dead:
      cause=getattr(c,"died_by",None)
      cause_text="; ".join(str(x) for x in cause) if isinstance(cause,(list,tuple)) else str(cause or "")
      details.append(f"{c.name} died during this encounter."+ (f" Recorded cause: {cause_text}." if cause_text else " See the encounter narrative for circumstances.")+(f" Patrol skills: {skilltext}. Skills improve success odds but do not guarantee survival." if skilltext else ""))
    elif c.outside and not outside:details.append(f"{c.name} did not return with the patrol.")
    else:
      new=sorted((set(c.injuries)-injuries)|(set(c.illnesses)-illnesses))
      if new:details.append(f"{c.name} returned with: "+", ".join(new)+".")
  if details:
    outcome[1]=(outcome[1] or "")+"\nPatrol incident report:\n"+"\n".join(details)
  if action != "decline":
    skills = _SPECIAL_PATROL_SKILLS.get(getattr(patrol,"survival_skill_type",""),())
    for cat in patrol.patrol_cats:
      if not _survival_active(cat):continue
      temporary_id=getattr(patrol,"survival_temporary_mentors",{}).get(cat.ID)
      mentor=Cat.all_cats.get(temporary_id) if temporary_id else Cat.fetch_cat(cat.mentor) if cat.mentor else None
      if mentor and (mentor not in patrol.patrol_cats or not _mentor_allowed(mentor)):mentor=None
      for i,skill in enumerate(skills):
        _special_skill_gain(cat,skill,(2.4 if i==0 else 1.1)*(1 if getattr(patrol,"survival_skill_success",False) else .5)*_dawn_action_scale(),mentor)
      if temporary_id and _survival_active(cat) and _survival_active(mentor) and not mentor.not_working():
        _special_skill_gain(mentor,"teaching",1.0)
  territory_line=_territory_patrol(patrol)
  if territory_line:
    outcome=list(outcome)
    outcome[1]=(outcome[1] or "")+"\n"+territory_line
  arrivals = _review_newcomers()
  if arrivals:
    outcome = list(outcome)
    outcome[1] = (outcome[1] or "") + "\nRecruitment: " + ", ".join(arrivals) + " await your decision in Cats > Pending recruits."
  return to_js(list(outcome))

def mediate(mediator, mediated1, mediated2, sabotage, allow_romantic):
  if len({mediator, mediated1, mediated2}) != 3:
    raise ValueError("Choose three different cats.")
  if any(cid not in Cat.all_cats or not _survival_active(Cat.all_cats[cid]) or cid not in game.clan.clan_cats for cid in (mediator, mediated1, mediated2)):
    raise ValueError("Only living Clan members can participate.")
  if _mediated_together(mediated1, mediated2):
    raise PairAlreadyMediatedError
  if not _can_mediate(Cat.all_cats[mediator]):
    raise CatCantWork
  counselor,a,b=(Cat.all_cats[cid] for cid in (mediator,mediated1,mediated2))
  bond_before=_bond_snapshot()
  diplomacy=_special_skill_record(counselor)["points"]["diplomacy"]
  experience={"untrained":0,"trainee":1,"prepared":2,"proficient":3,"expert":4,"master":5}.get(counselor.experience_level,2)
  bonus=min(5,int(diplomacy/25)+experience//2)
  # Conflict resolution always addresses both negative stats if present.
  # Difficult sessions are weaker, never secretly reverse the requested action.
  difficult=random.random()<max(.04,.20-diplomacy/500-experience*.015)
  romantic=bool(allow_romantic and (b.ID in a.mate or a.is_potential_mate(b)))
  lines=[]
  for source,target in ((a,b),(b,a)):
    rel=source.create_one_relationship(target)
    if rel is None:raise ValueError("Relationship unavailable.")
    before={stat:getattr(rel,stat) for stat in _EVENT_STATS}
    factor=(.5 if difficult else 1)*_dawn_action_scale()*(1-_mediator_work(counselor)["burnout"]/200)
    direction=-1 if sabotage else 1
    changes={
      "dislike":-direction*max(1,round((random.randint(5,9)+bonus)*factor)),
      "jealousy":-direction*max(1,round((random.randint(4,7)+bonus)*factor)),
      "platonic_like":direction*max(1,round((random.randint(4,7)+bonus)*factor)),
      "trust":direction*max(1,round((random.randint(3,6)+bonus)*factor)),
      "comfortable":direction*max(1,round((random.randint(3,6)+bonus)*factor)),
      "admiration":direction*max(1,round((random.randint(1,3)+bonus//2)*factor))
    }
    if romantic:changes["romantic_love"]=direction*max(1,round((random.randint(2,5)+bonus)*factor))
    for stat,delta in changes.items():
      setattr(rel,stat,max(0,min(100,before[stat]+delta)))
    # Read back from the stored relationship, not from an assumed result.
    rel=source.relationships[target.ID]
    details=[]
    for stat in changes:
      new=getattr(rel,stat)
      old=before[stat]
      if new!=old:details.append(f"{_EVENT_LABELS.get(stat,stat)} {old:g} → {new:g} ({new-old:+g})")
    line=f"{source.name} → {target.name}: "+("; ".join(details) if details else "No change (stats already at their limits).")
    lines.append(line)
    rel.log.append(f"{counselor.name} {'sabotaged' if sabotage else 'mediated'} the relationship. "+line)
  pairs=_training_turn().setdefault("mediated",[])
  pairs.append([mediated1,mediated2])
  game.mediated.append([mediated1,mediated2])
  _mediator_spend(counselor,1,"Relationship mediation")
  counselor.experience+=round((2 if difficult else 4)*_dawn_action_scale())
  _special_skill_gain(counselor,"diplomacy",(1.5 if difficult else 2.5)*_dawn_action_scale())
  title=f"{counselor.name}: "+("Difficult session — smaller changes" if difficult else "Sabotage completed" if sabotage else "Mediation completed")
  message=title+"\n"+"\n".join(lines)
  game.cur_events_list.append(Single_Event(message,"relation",[mediated1,mediated2]))
  _bond_capture(bond_before)
  return message

def get_clan_age():
  return game.clan.age

def export_clan():
  game.save_cats()
  game.clan.save_clan()
  game.clan.save_pregnancy(game.clan)
  game.save_events()
  if clangensim_data:
    save_clangensim_data()

  import shutil
  shutil.make_archive("/exported", "zip", "saves")

  with open("/exported.zip", "rb") as f:
    binary = f.read()
  return to_js(binary)

def get_random_clan_name():
  return random.choice(names.names_dict["normal_prefixes"])

def get_clan_info():
  if not game.clan:
    return None
  _repair_missing_ranks()
  clan_info = {
    "name": game.clan.name + "Clan",
    "age": game.clan.age,
    "largestLitter": clangensim_data.get("largest_litter_v1"),
    "territorySites":[{"id":key,"name":name if key in clangensim_data.get("territory_v1",{}) else "Unexplored area","kind":kind,"known":key in clangensim_data.get("territory_v1",{}),**clangensim_data.get("territory_v1",{}).get(key,{})} for key,name,kind,skill,bonus in _TERRITORY_SITES],
    "gameMode": "generations" if clangensim_data.get("generations") else "dawn" if "dawn" in clangensim_data else game.clan.game_mode,
    "dawnDay": clangensim_data.get("dawn",{}).get("day",0),
    "season": game.clan.current_season,
    "campBg": game.clan.camp_bg,
    "biome": game.clan.biome,
    "symbol": game.clan.chosen_symbol,
    "temperament": game.clan.temperament,
    "reputation": game.clan.reputation,
  }
  if game.clan.game_mode != "classic":
    if "dawn" in clangensim_data:_dawn_sync_pile(game.clan.freshkill_pile,_dawn_batches(game.clan.freshkill_pile))
    clan_info["freshkill"] = round(game.clan.freshkill_pile.total_amount, 2)
    clan_info["requiredFreshkill"] = round(game.clan.freshkill_pile.amount_food_needed(), 2)
  return to_js(clan_info, dict_converter=js.Object.fromEntries)

def get_other_clans():
  states = _rival_states()
  other_clan_info = []
  for other_clan in game.clan.all_clans:
    state=states[other_clan.name]
    _rival_extended_state(state,other_clan.name)
    other_clan_info.append({
      "extended":{"leadership":state["leadership"],"culture":state["culture"],"politics":state["politics"],"cases":state["cases"],"territory":state["territory"],"food":state["food"],"herbs":state["herbs"],"status":state["status"],**_rival_world_display(other_clan.name)},
      "name": other_clan.name,
      "isEnemy": bool(game.clan.war.get("at_war")) and other_clan.name == game.clan.war.get("enemy"),
      "temperament": other_clan.temperament,
      "symbol": other_clan.chosen_symbol,
      "relations": other_clan.relations,
      "roster": [dict(c, name=_rival_name(c)) for c in states[other_clan.name]["cats"]],
      "history": states[other_clan.name]["history"],
      "recentEvents": states[other_clan.name]["events"]
    })
  return to_js(other_clan_info, dict_converter=js.Object.fromEntries)

def get_possible_focuses():
  MEDIATOR_FOCUSES = {"sabotage other clans", "aid other clans"}
  NOT_CLASSIC_FOCUSES = {"hunting", "herb gathering", "hoarding", "raid other clans"}

  is_classic = game.clan.game_mode == "classic"
  has_mediator = bool([
      i
      for i in Cat.all_cats.values()
      if not i.dead
      and not i.exiled
      and not i.outside
      and not i.not_working()
      and i.status in ["mediator", "mediator apprentice"]
  ])

  lst = []
  for code in settings_dict["clan_focus"].keys():
    if code in MEDIATOR_FOCUSES and not has_mediator:
      continue
    if code in NOT_CLASSIC_FOCUSES and is_classic:
      continue
    lst.append(code)
  return to_js(lst)

def set_focus(focus, other_clans=None):
  if next_focus_change() > 0:
    return

  if focus in ["sabotage other clans", "aid other clans", "raid other clans"]:
    if not other_clans:
      return
    game.clan.clans_in_focus = other_clans.to_py() # apparently it's a proxy...
  else:
    game.clan.clans_in_focus = []

  for code in settings_dict["clan_focus"].keys():
    if code == focus:
        game.clan.clan_settings[code] = True
    else:
        game.clan.clan_settings[code] = False

  game.clan.last_focus_change = game.clan.age

def get_targetted_clans():
  return to_js(game.clan.clans_in_focus)

def get_focus():
  for code in settings_dict["clan_focus"].keys():
    if game.clan.clan_settings[code]:
        return code
  return "business as usual"

def next_focus_change():
  if game.clan.last_focus_change is None:
    return 0
  next_possible_change = game.clan.last_focus_change + game.config["focus"]["duration"]
  return max(0, next_possible_change - game.clan.age)

def schedule_outsider_interaction(cat_id, interaction_type):
  if cat_id in clangensim_data.get("pending_recruits", {}) or cat_id in clangensim_data.get("war_prisoners", {}):
    raise ValueError("Use the recruitment or prisoner interface for this cat.")
  if "lead_den_interaction" not in game.clan.clan_settings:
      game.clan.clan_settings["lead_den_interaction"] = False
  if "lead_den_clan_event" not in game.clan.clan_settings:
      game.clan.clan_settings["lead_den_clan_event"] = {}
  if "lead_den_outsider_event" not in game.clan.clan_settings:
      game.clan.clan_settings["lead_den_outsider_event"] = {}

  game.clan.clan_settings["lead_den_interaction"] = True

  success_chance = (int(game.clan.reputation) / 100) / 1.5
  if game.clan.leader and game.clan.leader.not_working():
      success_chance = success_chance / 1.2
  # searching should be extra hard, after all those kitties are LOST
  if interaction_type == "search":
      if clangensim_data.get("generations"):
          success_chance = 0.80
      else:
          success_chance = success_chance / 2
  # if we got to zero somehow, reset to give a teeny little chance of success
  if success_chance <= 0:
      success_chance = 0.1

  if random.random() < success_chance:
      success = True
  else:
      success = False

  game.clan.clan_settings["lead_den_outsider_event"] = {
      "cat_ID": cat_id,
      "interaction_type": interaction_type,
      "success": success,
  }

def schedule_other_clan_interaction(other_clan_name, interaction_type):
  def _find_temper_int(temper: str) -> int:
    """
    returns int value (social rank + aggression rank) of given temperament
    """
    temper_dict = game.clan.temperament_dict
    temper_int = 0

    if temper in temper_dict["low_social"]:
      temper_int += 1
      social_list = temper_dict["low_social"]
    elif temper in temper_dict["mid_social"]:
      temper_int += 3
      social_list = temper_dict["mid_social"]
    else:
      temper_int += 5
      social_list = temper_dict["high_social"]

    temper_int += int(social_list.index(temper)) + 1

    return temper_int

  def _compare_temper(player_temper_int, other_temper_int, other_temper) -> float:
    """
    compares two temper ints and finds the chance of failure between them, adds additional modifiers for distance
    between two tempers on the temperament chart.  returns percent chance of failure
    """
    # base equation for fail chance (temper_int - temper_int) / 10
    fail_chance = (abs(int(player_temper_int - other_temper_int))) / 10

    temper_dict = game.clan.temperament_dict
    clan_index = 0
    clan_social = None
    other_index = 0
    other_social = None
    for row in temper_dict:
      if game.clan.temperament in temper_dict[row]:
        clan_index = temper_dict[row].index(game.clan.temperament)
        clan_social = row
      if other_temper in temper_dict[row]:
        other_index = temper_dict[row].index(other_temper)
        other_social = row

    # checks social distance between tempers and adds modifiers appropriately
    if clan_social != other_social:
      fail_chance += 0.05
      if clan_social == "low social" and other_social == "high_social":
        fail_chance += 0.1
      elif other_social == "low social" and clan_social == "high_social":
        fail_chance += 0.1

    # checks aggression distance between tempers and adds modifiers appropriately
    if clan_index != other_index:
      fail_chance += 0.05
      if clan_index == 0 and other_index == 2:
        fail_chance += 0.1
      elif other_index == 0 and clan_index == 2:
        fail_chance += 0.1

    if fail_chance > 0.5:
      fail_chance = 0.5

    return fail_chance

  if "lead_den_interaction" not in game.clan.clan_settings:
    game.clan.clan_settings["lead_den_interaction"] = False
  if "lead_den_clan_event" not in game.clan.clan_settings:
    game.clan.clan_settings["lead_den_clan_event"] = {}
  if "lead_den_outsider_event" not in game.clan.clan_settings:
    game.clan.clan_settings["lead_den_outsider_event"] = {}

  game.clan.clan_settings["lead_den_interaction"] = True

  gathering_cat = None
  if game.clan.leader and not game.clan.leader.dead and not game.clan.leader.not_working():
    gathering_cat = game.clan.leader 
  elif game.clan.deputy and not game.clan.deputy.dead and not game.clan.deputy.not_working():
    gathering_cat = game.clan.deputy
  if not gathering_cat:
    meds = get_alive_status_cats(
        Cat,
        get_status=["medicine cat", "medicine cat apprentice"],
        working=True,
        sort=True,
    )
    if meds:
      gathering_cat = meds[0]
  if not gathering_cat:
    mediators = [
        i
        for i in Cat.all_cats.values()
        if not i.dead
        and not i.exiled
        and not i.outside
        and not i.not_working()
        and i.status in ["mediator", "mediator apprentice"]
    ]
    if mediators:
      gathering_cat = mediators[0]
  if not gathering_cat:
    adults = [
      i
      for i in Cat.all_cats.values()
      if not i.dead
      and not i.exiled
      and not i.outside
      and i.status not in ["newborn", "kitten", "leader"]
    ]
    if adults:
        gathering_cat = random.choice(adults)

  if not gathering_cat:
    return

  success = False

  for oc in game.clan.all_clans:
    if oc.name == other_clan_name:
      other_clan = oc
  if not other_clan:
    return

  player_temper_int = _find_temper_int(game.clan.temperament)
  other_temper_int = _find_temper_int(other_clan.temperament)
  fail_chance = _compare_temper(player_temper_int, other_temper_int, other_clan.temperament)

  if gathering_cat != game.clan.leader:
    fail_chance = fail_chance * 1.4

  if random.random() >= fail_chance:
    success = True

  game.clan.clan_settings["lead_den_clan_event"] = {
      "cat_ID": gathering_cat.ID,
      "other_clan": other_clan_name,
      "player_clan_temper": game.clan.temperament,
      "interaction_type": interaction_type,
      "success": success,
  }

def refresh_cats():
  if game.clan is not None:
    _repair_admitted_members()
    for cid in clangensim_data.get("pending_recruits",{}):
      c=Cat.all_cats.get(cid)
      if c and not c.dead:game.clan.add_cat(c)
    key_copy = tuple(Cat.all_cats.keys())
    for x in key_copy:
      if x not in game.clan.clan_cats:
        game.clan.remove_cat(x)

def _difficulty_factor():
  settings=game.clan.clan_settings
  return 1.5 if settings.get("difficulty hard") else .5 if settings.get("difficulty easy") else 1.0

def _feature_enabled(key):
  return not game.clan or game.clan.clan_settings.get(key,True)

def get_settings():
  game.clan.clan_settings.setdefault("generations early apprenticeship",False)
  for age in ("two","three","five"):game.clan.clan_settings.setdefault("generations apprenticeship at "+age,False)
  game.clan.clan_settings.setdefault("justice system",True)
  game.clan.clan_settings.setdefault("clan politics",True)
  game.clan.clan_settings.setdefault("mate formation",True)
  game.clan.clan_settings.setdefault("story arcs",True)
  game.clan.clan_settings.setdefault("social drama",True)
  game.clan.clan_settings.setdefault("career events",True)
  game.clan.clan_settings.setdefault("medical expansion",True)
  game.clan.clan_settings.setdefault("rival simulation",True)
  game.clan.clan_settings.setdefault("war captures",True)
  game.clan.clan_settings.setdefault("cross clan relationships",True)
  game.clan.clan_settings.setdefault("medicine cat relationships",True)
  game.clan.clan_settings.setdefault("difficulty easy",False)
  game.clan.clan_settings.setdefault("difficulty hard",False)
  game.clan.clan_settings.setdefault('elite teams', True)
  game.clan.clan_settings.setdefault('cat autonomy', True)
  game.clan.clan_settings.setdefault('dawn prey spoilage', False)
  return to_js(game.clan.clan_settings, dict_converter=js.Object.fromEntries)

def set_settings(settingsObj):
  settings = settingsObj.to_py()
  for name, setting in settings.items():
    game.clan.clan_settings[name] = setting
  save_clangensim_data()

# Optional elite roster, persisted with the Clan.
_ELITE_MISSIONS={"tracks":("Investigate predator tracks",.12),"rescue":("Rescue a missing Clanmate",.28),"fox":("Drive away a fox",.45),"badger":("Drive away a badger",.55),"dog":("Drive away a dog",.65),"twolegs":("Rescue cats from Twolegs",.70)}
def _elite_state():
  return clangensim_data.setdefault("elites_v1",{"members":{},"assessments":{},"history":[],"lastMission":None})
def _elite_turn():
  return str(game.clan.age)+":"+str(clangensim_data.get("dawn",{}).get("day","moon"))
def _elite_enabled():
  return game.clan.clan_settings.get("elite teams",True)
def _elite_eligible(c):
  return c is not None and _survival_active(c) and c.ID in game.clan.clan_cats and c.moons>=12 and c.status in ("warrior","medicine cat","mediator")
def _elite_points(c):
  return _special_skill_record(c)["points"]
def _elite_officers():
  return [getattr(game.clan,k,None) for k in ("leader","deputy")]
def _elite_officers_ready():
  return all(c and _survival_active(c) and not c.not_working() for c in _elite_officers())
def get_elites():
  s=_elite_state()
  for cid in list(s["members"]):
    if not _elite_eligible(Cat.all_cats.get(cid)):del s["members"][cid]
  candidates=[]
  if _elite_enabled():
    for c in Cat.all_cats.values():
      if not _elite_eligible(c):continue
      points=_elite_points(c)
      best=max(points,key=points.get)
      if points[best]<80:continue
      candidates.append({"id":c.ID,"name":str(c.name),"skill":best,"level":points[best],"available":_is_patrollable(c),"assessment":s["assessments"].get(c.ID)})
  candidates.sort(key=lambda c:-c["level"])
  return to_js({"enabled":_elite_enabled(),"officersReady":_elite_officers_ready(),"members":s["members"],"candidates":candidates,"history":s["history"],"missionReady":s["lastMission"]!=_elite_turn(),"missions":[{"id":k,"name":v[0],"risk":v[1]} for k,v in _ELITE_MISSIONS.items()]},dict_converter=js.Object.fromEntries)
def elite_action(action,cid):
  if not _elite_enabled():raise ValueError("Elite teams are disabled")
  s=_elite_state()
  if action=="remove":
    s["members"].pop(cid,None)
    return
  if not _elite_officers_ready():raise ValueError("Both officers must be available")
  c=Cat.all_cats.get(cid)
  if not _elite_eligible(c) or not _is_patrollable(c):raise ValueError("Candidate is unavailable")
  points=_elite_points(c);skill=max(points,key=points.get)
  if points[skill]<80:raise ValueError("Specialization required")
  if action=="assess":
    old=s["assessments"].get(cid)
    if old and old["moon"]==game.clan.age:raise ValueError("Assessment already attempted this moon")
    passed=random.random()<min(.95,.65+(points[skill]-80)/100+min(.15,c.experience/1000))
    votes=[]
    for officer in _elite_officers():
      rel=officer.relationships.get(c.ID)
      bias=(rel.trust-rel.dislike)/300 if rel else 0
      trait=str(officer.personality.trait)
      votes.append(passed and random.random()<max(.25,min(.98,.82+bias+(.06 if trait in ("compassionate","wise") else -.08 if trait in ("strict","cold") else 0))))
    s["assessments"][cid]={"passed":passed,"leader":votes[0],"deputy":votes[1],"moon":game.clan.age,"officers":[o.ID for o in _elite_officers()]}
    game.cur_events_list.append(Single_Event(f"{c.name} completes an Elite assessment.",["misc"],[cid]))
  elif action=="appoint":
    a=s["assessments"].get(cid,{})
    if not all(a.get(k) for k in ("passed","leader","deputy")) or a.get("officers")!=[o.ID for o in _elite_officers()]:raise ValueError("Both current officers must approve")
    if len(s["members"])>=5:raise ValueError("All five positions are filled")
    s["members"][cid]=skill
    game.cur_events_list.append(Single_Event(f"{c.name} is appointed to the Elites by the leader.",["misc"],[cid]))
  else:raise ValueError("Unknown Elite action")
def elite_mission(kind,idsObj):
  if not _elite_enabled():raise ValueError("Elite teams are disabled")
  s=_elite_state();ids=list(idsObj.to_py())
  if kind not in _ELITE_MISSIONS or not ids or len(ids)!=len(set(ids)) or any(i not in s["members"] for i in ids):raise ValueError("Select qualified Elite members")
  cats=[Cat.all_cats.get(i) for i in ids]
  if any(not _elite_eligible(c) or c.not_working() or _queen_duty(c) or _training_busy(c) or ("dawn" in clangensim_data and _dawn_energy(c)["energy"]<20) for c in cats):raise ValueError("A member is unavailable")
  if s["lastMission"]==_elite_turn():raise ValueError("Mission already completed this turn")
  name,risk=_ELITE_MISSIONS[kind]
  strength=sum(max(_elite_points(c).get("combat",0),_elite_points(c).get("agility",0),_elite_points(c).get("tracking",0)) for c in cats)/len(cats)
  success=random.random()<max(.15,min(.95,.55+strength/200+len(cats)*.045-risk*.6*_difficulty_factor()))
  _training_spend(cats);s["lastMission"]=_elite_turn()
  lines=[name+": "+("successful" if success else "the team retreats")]
  for c in cats:
    skill=s["members"][c.ID]
    _special_skill_gain(c,skill,2*_dawn_action_scale())
    if random.random()<min(1,risk*(.12 if success else .35)*_difficulty_factor()):
      c.get_injured("claw-wound")
      lines.append(str(c.name)+" was injured.")
  line=" ".join(lines)
  s["history"].append({"moon":game.clan.age,"text":line})
  game.cur_events_list.append(Single_Event(line,["misc"],ids))


def _personal_story_moments():
  if not _feature_enabled("story arcs"):return
  moon=game.clan.age
  living={c.ID:c for c in Cat.all_cats.values() if _training_member(c) and c.moons>=2}
  records=clangensim_data.setdefault("personal_story_moments_v1",{})
  touched=set()
  candidates=list(living.values())
  random.shuffle(candidates)
  budget=min(4,max(1,len(candidates)//12+1))
  for a in candidates:
    if budget<=0:break
    if a.ID in touched or random.random()>.35:continue
    trait=_survival_trait_label(a)
    options=[]
    for bid,rel in a.relationships.items():
      b=living.get(bid)
      if not b or b.ID==a.ID or b.ID in touched:continue
      reverse=b.relationships.get(a.ID)
      if not reverse:continue
      key=":".join(sorted((a.ID,b.ID)))
      previous=records.get(key,{})
      if moon-previous.get("moon",-100)<5:continue
      kind=None
      if b.ID in a.mate and a.ID in b.mate and min(rel.trust,reverse.trust)>=35:kind="mates"
      elif (b.ID in a.get_parents() or b.ID in a.get_children() or a.is_sibling(b)) and min(rel.platonic_like,reverse.platonic_like)>=25:kind="family"
      elif a.mentor==b.ID and min(rel.dislike,reverse.dislike)<30:kind="mentor"
      elif min(rel.platonic_like,reverse.platonic_like)>=45 and max(rel.dislike,reverse.dislike)<25:kind="friends"
      elif min(rel.dislike,reverse.dislike)>=40:kind="rivals"
      if kind:options.append((b,rel,reverse,key,previous,kind))
    if not options:continue
    b,rel,reverse,key,previous,kind=random.choice(options)
    names=(str(a.name),str(b.name))
    quiet=trait in ("shy","reserved","quiet","nervous","anxious","insecure","timid")
    bold=trait in ("bold","ambitious","confident","adventurous","daring","competitive")
    if kind=="mates":
      lines=["{} and {} spend time talking about their hopes for the future.","{} and {} share a peaceful moment away from their duties.","{} and {} make time for each other despite a busy moon."]
    elif kind=="family":
      lines=["{} and {} share stories about their family.","{} and {} take comfort in spending time together.","{} and {} laugh over a familiar family memory."]
    elif kind=="mentor":
      lines=["{} asks {} for advice about a difficult part of training.","{} proudly tells {} about something they have learned.","{} and {} discuss what makes a good Clanmate."]
    elif kind=="friends":
      lines=["{} and {} invent a private joke.","{} and {} spend time sharing their worries.","{} and {} make a habit of catching up after their duties."]
      if quiet:lines.append("{} feels comfortable enough around {} to share a private worry.")
      if bold:lines.append("{} challenges {} to a friendly contest.")
    else:
      lines=["{} and {} disagree over who deserves more recognition.","{} and {} struggle to put their rivalry aside.","{} and {} exchange sharp words over a minor disagreement."]
    follow=previous.get("kind")==kind and moon-previous.get("moon",-100)<=12
    if follow and kind!="rivals":
      lines.append("{} and {} make time for each other again, remembering their earlier conversation.")
    available=[line for line in lines if line not in previous.get("recent",[])]
    template=random.choice(available or lines)
    line=template.format(*names)
    changes=[]
    stat="dislike" if kind=="rivals" else "trust"
    if game.clan.game_mode!="classic":
      for actor,target,bond in ((a,b,rel),(b,a,reverse)):
        old=getattr(bond,stat)
        setattr(bond,stat,min(100,old+random.randint(1,3)))
        delta=getattr(bond,stat)-old
        if delta:changes.append(f"{actor.name} → {target.name}: +{delta} {stat}")
        _dev_emotion(_development_record(actor),stress=2 if kind=="rivals" else -2)
        if follow or kind=="mentor":_dev_memory(actor,line,"negative" if kind=="rivals" else "positive")
    records[key]={"moon":moon,"kind":kind,"recent":(previous.get("recent",[])+[template])[-3:]}
    game.cur_events_list.append(Single_Event(line+(" ("+"; ".join(changes)+")" if changes else ""),["relation","personal_story"],[a.ID,b.ID]))
    touched.update((a.ID,b.ID))
    budget-=1
  # Keep the recurring-story cache bounded; archived events and memories remain.
  for key in list(records):
    if moon-records[key].get("moon",moon)>36:del records[key]


def _extra_everyday_events():
  living=[c for c in Cat.all_cats.values() if _training_member(c)]
  if not living:return
  for c in random.sample(living,min(len(living),max(1,min(5,len(living)//8+1)))):
    options=["finds a comfortable spot to watch the sky.","takes a quiet moment to enjoy the familiar sounds of camp.","notices a change in the weather."]
    if c.status in ("kitten","newborn"):options=["curls up for a nap.","watches the activity around the nursery."]
    elif c.status=="elder":options+=["reminisces about their younger days.","reflects on how the Clan has changed."]
    elif not c.not_working():
      options+=["practices a familiar technique.","takes pride in completing a small task."]
    recent=clangensim_data.setdefault("everyday_event_history_v1",{})
    history=recent.setdefault(c.ID,[])
    available=[line for line in options if line not in history[-5:]]
    if not available:continue
    line=random.choice(available)
    history.append(line)
    recent[c.ID]=history[-5:]
    game.cur_events_list.append(Single_Event(f"{c.name} {line}",["misc"],[c.ID]))


# Dawn whole-prey economy; native pile remains the saved inventory.
from scripts.clan_resources.freshkill import FreshkillPile as _DawnFreshkillPile
_dawn_original_food_skip=_DawnFreshkillPile.time_skip
_dawn_original_auto_hunt=type(events_class).get_moon_freshkill
_dawn_original_add=_DawnFreshkillPile.add_freshkill
_dawn_original_remove=_DawnFreshkillPile.remove_freshkill
_dawn_original_needed=_DawnFreshkillPile.amount_food_needed
def _dawn_food_skip(self,living_cats,event_list):
  if "dawn" not in clangensim_data:return _dawn_original_food_skip(self,living_cats,event_list)
def _dawn_auto_hunt(self):
  if "dawn" not in clangensim_data:return _dawn_original_auto_hunt(self)
def _dawn_food_members():
  return [c for c in Cat.all_cats.values() if _training_member(c)]
def _dawn_needed(self):
  if "dawn" not in clangensim_data:return _dawn_original_needed(self)
  return len(_dawn_food_members())
def _dawn_batches(pile):
  state=clangensim_data["dawn"]
  if "preyBatches" not in state:
    count=max(0,int(round(pile.total_amount)))
    state["preyBatches"]=[[state["day"]+_dawn_shelf_life(),count]] if count else []
  return state["preyBatches"]
def _dawn_shelf_life():
  return {"newleaf":5,"greenleaf":3,"leaf-fall":7,"leaf-bare":10}.get(str(game.clan.current_season).lower(),5)
def _dawn_sync_pile(pile,batches):
  for key in pile.pile:pile.pile[key]=0
  pile.pile["expires_in_4"]=sum(b[1] for b in batches)
  pile.update_total_amount()
def _dawn_add(self,amount):
  if "dawn" not in clangensim_data:return _dawn_original_add(self,amount)
  batches=_dawn_batches(self)
  amount=max(0,int(round(amount)))
  if amount:batches.append([clangensim_data["dawn"]["day"]+_dawn_shelf_life(),amount])
  _dawn_sync_pile(self,batches)
def _dawn_remove(self,amount,take_random=False):
  if "dawn" not in clangensim_data:return _dawn_original_remove(self,amount,take_random)
  batches=_dawn_batches(self)
  remaining=max(0,int(round(amount)))
  batches.sort(key=lambda b:b[0])
  for b in batches:
    used=min(remaining,b[1]);b[1]-=used;remaining-=used
  batches[:]=[b for b in batches if b[1]>0]
  _dawn_sync_pile(self,batches)
_DawnFreshkillPile.time_skip=_dawn_food_skip
_DawnFreshkillPile.amount_food_needed=_dawn_needed
_DawnFreshkillPile.add_freshkill=_dawn_add
_DawnFreshkillPile.remove_freshkill=_dawn_remove
type(events_class).get_moon_freshkill=_dawn_auto_hunt
def _dawn_food_day(day):
  pile=game.clan.freshkill_pile
  if pile is None:return
  living=_dawn_food_members()
  batches=_dawn_batches(pile)
  spoiled=0
  if game.clan.clan_settings.get("dawn prey spoilage",False):
    spoiled=sum(b[1] for b in batches if b[0]<=day)
    batches[:]=[b for b in batches if b[0]>day]
  _dawn_sync_pile(pile,batches)
  caught=0 # Dawn prey comes only from resolved hunting patrols.
  pile.add_freshkill(caught)
  pile.living_cats=living
  pile.update_nutrition(living)
  settings=game.clan.clan_settings
  if settings.get("younger first"):living.sort(key=lambda c:c.moons)
  elif settings.get("less nutrition first"):living.sort(key=lambda c:pile.nutrition_info[c.ID].percentage if c.ID in pile.nutrition_info else 100)
  elif settings.get("more experience first"):living.sort(key=lambda c:-c.experience)
  elif settings.get("hunter first"):living.sort(key=lambda c:-_special_skill_record(c)["points"].get("hunting",0))
  elif settings.get("sick/injured first"):living.sort(key=lambda c:not(c.is_ill() or c.is_injured()))
  else:living.sort(key=lambda c:(not(c.status in ("newborn","kitten") or _queen_duty(c)),c.moons))
  consumed=0
  clangensim_data["dawn"]["fedToday"]=[]
  for c in living:
    fed=pile.total_amount>=1
    if fed:
      pile.remove_freshkill(1);consumed+=1
      clangensim_data["dawn"]["fedToday"].append(c.ID)
    n=pile.nutrition_info.get(c.ID)
    if n:n.current_score=max(0,min(n.max_score,n.current_score+n.max_score*(.07 if fed else -.10)))
  pile.needed_prey=len(living)
  line=f"Day {day}: {caught} prey caught, {consumed} consumed, {spoiled} spoiled."
  game.freshkill_event_list.append(line)
  if spoiled or consumed<len(living) or pile.total_amount<len(living):
    suffix=" The fresh-kill pile is running low." if pile.total_amount<len(living) else ""
    game.cur_events_list.append(Single_Event(line+suffix,["misc"],[]))

# Individual behavior uses existing traits, beliefs, preferences and emotions.
_AUTONOMY_STYLES={
 "reckless":"bold","daring":"bold","bold":"bold","adventurous":"bold","restless":"bold","independent":"independent","rebellious":"independent","stubborn":"independent","lonesome":"quiet","reserved":"quiet","gloomy":"quiet","secretive":"quiet","sneaky":"quiet","careful":"quiet","observant":"quiet","thoughtful":"quiet","skeptical":"quiet",
 "loving":"caring","compassionate":"caring","gentle":"caring","empathetic":"caring","protective":"caring","loyal":"caring","faithful":"caring","devoted":"caring","forgiving":"caring","patient":"caring","wise":"caring","sincere":"caring","diplomatic":"caring",
 "ambitious":"driven","competitive":"driven","proud":"driven","arrogant":"driven","perfectionist":"driven","disciplined":"driven","responsible":"driven","strict":"driven","calculating":"driven","cunning":"driven","resourceful":"driven",
 "cruel":"abrasive","bloodthirsty":"abrasive","vengeful":"abrasive","jealous":"abrasive","cold":"abrasive","grumpy":"abrasive",
 "playful":"social","charismatic":"social","mischievous":"social","childish":"social","optimistic":"social","clingy":"social"}
def _autonomy_tick():
  if not _autonomy_enabled():return
  _autonomy_requests_tick()
  living=[c for c in Cat.all_cats.values() if _training_member(c) and c.moons>=6]
  if not living:return
  random.shuffle(living)
  living.sort(key=lambda c:_individuality(c).get("lastAction",-1))
  for c in living[:max(1,min(20,(len(living)+2)//3))]:
    rec=_development_record(c)
    em=rec["emotions"]
    beliefs=_justice_beliefs(c)
    style=_AUTONOMY_STYLES.get(_survival_trait_label(c),"balanced")
    if random.random()>.80:continue
    _individuality(c)["lastAction"]=game.clan.age
    peers=[x for x in living if x.ID!=c.ID and x.ID in c.relationships]
    friend=max(peers,key=lambda x:_justice_bond(c,x),default=None)
    skill=rec.get("career") if style=="driven" else rec.get("enjoys")
    text=None;ids=[c.ID]
    if not c.not_working() and em["stress"]<65:
      text,ids=_personality_event(c,rec,peers)
      if text:
        game.cur_events_list.append(Single_Event(text,["misc"],ids))
        continue
    if em["stress"]>=65 or c.not_working():
      _dev_emotion(rec,stress=-4)
      text=f"{c.name} chooses to spend their free time resting rather than taking on extra duties."
    elif style in ("caring","social") and friend and _justice_bond(c,friend)>0:
      rel=c.relationships[friend.ID]
      rel.platonic_like=min(100,rel.platonic_like+2)
      rel.trust=min(100,rel.trust+1)
      _dev_emotion(rec,loneliness=-4,happiness=2)
      text=f"{c.name} seeks out {friend.name} for companionship." if style=="social" else f"{c.name} makes time to check on {friend.name}."
      ids.append(friend.ID)
    elif style=="abrasive" and friend and beliefs["mercy"]<40 and random.random()<.5:
      rival=min(peers,key=lambda x:_justice_bond(c,x))
      rel=c.relationships[rival.ID]
      rel.dislike=min(100,rel.dislike+2)
      text=f"{c.name} chooses to voice their frustration with {rival.name}."
      ids.append(rival.ID)
    elif style=="independent" and beliefs["tradition"]<55 and game.clan.leader and game.clan.leader.ID!=c.ID:
      leader=game.clan.leader
      text=f"{c.name} openly questions whether the Clan's usual way of doing things is best."
      ids.append(leader.ID)
      _dev_emotion(rec,confidence=2)
    elif skill in _special_skill_record(c)["points"] and skill in _SKILL_ROLE.get(c.status,()) and not _queen_duty(c):
      gain=_special_skill_gain(c,skill,1.5 if style=="driven" else .8)
      if gain>0:
        text=f"{c.name} independently practices {skill}, gaining {gain:.2f} skill."
        _dev_emotion(rec,confidence=1,happiness=1)
    if text:
      game.cur_events_list.append(Single_Event(text,["misc"],ids))

# Persistent, player-resolved personal requests. No automatic rank changes.
def _autonomy_requests():
  return clangensim_data.setdefault("autonomy_requests_v1",{"items":[],"last":{}})
def _autonomy_clock():
  return clangensim_data.get("dawn",{}).get("day",game.clan.age*30)
def _autonomy_requests_tick():
  state=_autonomy_requests();now=_autonomy_clock()
  for item in state["items"]:
    c=Cat.all_cats.get(item["cat"])
    if item["status"]=="pending" and (not c or not _training_member(c) or now-item["created"]>=90):
      item["status"]="expired"
  living=[c for c in Cat.all_cats.values() if _training_member(c) and c.moons>=6]
  random.shuffle(living)
  for c in living:
    if any(x["status"]=="pending" and x["cat"]==c.ID for x in state["items"]):continue
    if now-state["last"].get(c.ID,-90)<30 or random.random()>.18:continue
    rec=_development_record(c);em=rec["emotions"];kind=None;reason=None
    if c.ID in _elite_state()["members"] and (em["stress"]>=55 or em["fear"]>=45):
      kind="elite resignation";reason="The demands of Elite service have become too much."
    elif em["stress"]>=50 and not c.not_working() and c.status not in ("elder","leader"):
      kind="rest";reason="They feel overwhelmed and want time away from patrols."
    elif c.status in _SKILL_ROLE and rec.get("enjoys") in _SKILL_ROLE[c.status] and rec.get("career")!=rec.get("enjoys"):
      kind="career focus";reason="They would rather specialize in "+rec["enjoys"]+"."
    target=None
    if not kind or kind=="career focus":
      personal=_personal_change_request(c,rec)
      if personal[0]:kind,reason,target=personal
    if not kind:continue
    state["items"].append({"id":str(uuid.uuid4()),"cat":c.ID,"name":str(c.name),"kind":kind,"reason":reason,"target":target,"created":now,"status":"pending"})
    state["last"][c.ID]=now
    game.cur_events_list.append(Single_Event(f"{c.name} makes a personal request ({kind}). {reason}",["misc"],[c.ID]))
    break
  pending=[x for x in state["items"] if x["status"]=="pending"]
  state["items"]=[x for x in state["items"] if x["status"]!="pending"][-100:]+pending
def get_autonomy_requests():
  return to_js(_autonomy_requests()["items"],dict_converter=js.Object.fromEntries)
def resolve_autonomy_request(rid,decision):
  item=next((x for x in _autonomy_requests()["items"] if x["id"]==rid and x["status"]=="pending"),None)
  if not item or decision not in ("approve","deny"):raise ValueError("Request is no longer pending")
  c=Cat.all_cats.get(item["cat"])
  if not c or not _training_member(c):raise ValueError("Cat is no longer available")
  rec=_development_record(c)
  if decision=="approve":
    if item["kind"]=="elite resignation":_elite_state()["members"].pop(c.ID,None)
    elif item["kind"]=="rest":
      rec["restUntil"]=_autonomy_clock()+(1 if "dawn" in clangensim_data else 30)
      _dev_emotion(rec,stress=-8)
    elif item["kind"]=="career focus":
      if rec["enjoys"] not in _SKILL_ROLE.get(c.status,()):raise ValueError("Career focus no longer fits this role")
      rec["career"]=rec["enjoys"];rec["careerAchieved"]=False
    elif item["kind"]=="role change":
      target=item.get("target")
      if c.status in _TRAINING_MENTORS and not rec.get("retraining"):
        if target==c.status or target not in _TRAINING_MENTORS or not _career_mentors(c,target) or _recovery_blocks_learning(c) or (target=="apprentice" and _warrior_disqualified(c)):raise ValueError("Requested apprenticeship is no longer available")
        c.status_change(target,resort=True)
        c.update_mentor()
        rec["lastRoleChange"]=game.clan.age
        rec["assessment"]=None
        rec["career"]=None
        rec["careerAchieved"]=False
        _dev_memory(c,f"Chose to train as a {_TRAINING_PROMOTION[target]}.","positive")
      else:_begin_role_retraining(c,target)
    elif item["kind"]=="mentor change":
      mentor=Cat.all_cats.get(item.get("target"))
      if not mentor or not _training_member(mentor) or not c.is_valid_mentor(mentor):raise ValueError("Requested mentor is no longer eligible")
      c.update_mentor(mentor.ID)
    elif item["kind"]=="retirement":
      if c.status not in ("warrior","mediator") or c.apprentice:raise ValueError("Retirement no longer eligible")
      c.status_change("elder",resort=True)
    _dev_emotion(rec,happiness=4,loyalty=3)
  else:
    _dev_emotion(rec,stress=4,loyalty=-3)
  item["status"]="approved" if decision=="approve" else "denied"
  game.cur_events_list.append(Single_Event(f"{c.name}'s request for {item['kind']} was {item['status']}.",["misc"],[c.ID]))

# Dawn patrol encounters: narrative, success, failure, prey range, risk.
_DAWN_PATROL_EVENTS={
"hunting":[
("A mouse rustles beneath dry leaves.","The patrol catches the mouse.","The mouse disappears into its burrow.",1,1,0),
("Rabbit tracks lead toward a patch of tall grass.","The patrol catches a rabbit.","The rabbit outruns the hunters.",2,4,.02),
("A flock of birds settles near the bushes.","The hunters catch a bird before the flock scatters.","The birds take flight too early.",1,2,0),
("A vole ventures out beside a fallen log.","The patrol catches the vole.","The vole slips beneath the log.",1,1,0),
("Several mice are feeding among scattered seeds.","The patrol brings home several mice.","The mice scatter into hiding.",2,4,0),
("A squirrel pauses on a low branch.","The patrol catches the squirrel.","The squirrel escapes up the tree.",1,2,.03),
("Fresh tracks cross a muddy clearing.","The patrol follows the tracks to a successful catch.","The tracks vanish in the mud.",1,3,0),
("A shrew moves through the undergrowth.","The patrol catches the shrew.","The shrew vanishes into thick cover.",1,1,0),
("A rat guards a sheltered feeding spot.","The patrol catches the rat.","The rat fights back and escapes.",2,3,.10),
("A thrush searches for worms in damp soil.","The patrol catches the thrush.","The thrush flies away.",1,2,0),
("A promising scent leads through thorny brambles.","The patrol emerges with prey.","The hunters lose the scent among the thorns.",1,3,.08),
("A sheltered hollow holds signs of abundant prey.","The patrol makes an unusually good catch.","The hollow is empty by the time they arrive.",3,5,0),
("A gust of wind masks the hunters' approach.","The patrol takes advantage of the wind and catches prey.","The changing wind alerts the prey.",1,3,0),
("A small bird struggles through dense grass.","The patrol makes a quick catch.","The bird escapes into the bushes.",1,1,0),
("A rabbit warren offers several possible hunting spots.","The patrol catches prey near the warren.","The rabbits retreat underground.",2,4,.02),
("An unfamiliar scent interrupts a hunt.","The patrol avoids the scent and catches prey elsewhere.","The patrol abandons the hunt for safety.",1,2,0)],
"border":[
("An unfamiliar scent crosses the territory.","The patrol identifies an old trail and renews the scent markers.","The trail is too faint to identify.",0,0,0),
("A fallen tree blocks a familiar route.","The patrol discovers a safe way around it.","The patrol turns back at the obstruction.",0,0,.03),
("A fox scent hangs near the bushes.","The patrol avoids the danger and marks a safer boundary.","The patrol retreats from the area.",0,0,.06),
("A narrow path winds between rocks.","The patrol finds a useful lookout.","Loose stones make the route unsafe.",0,0,.04),
("Rain has washed away old scent marks.","The patrol restores the boundary markers.","The rain washes away the new marks.",0,0,0),
("A distant dog barks beyond the territory.","The patrol finds a quiet route away from the noise.","The barking forces the patrol to retreat.",0,0,0)],
"training":[
("A fallen branch offers a chance to practice balance.","The patrol improves its balance.","The exercise proves difficult.",0,0,.02),
("A quiet clearing offers room for combat drills.","The patrol practices defensive movements.","The patrol struggles with the technique.",0,0,.02),
("A trail of old pawprints offers a tracking exercise.","The patrol follows the trail successfully.","The trail becomes confusing.",0,0,0),
("A steep bank offers a climbing challenge.","The patrol practices climbing safely.","The patrol decides the bank is too steep.",0,0,.03),
("A patch of tall grass offers a stalking exercise.","The patrol practices moving silently.","Dry grass gives away the patrol's movements.",0,0,0)],
"med":[
("A patch of moss grows beside a shaded log.","The patrol identifies a useful gathering spot.","The moss is too dry to be useful.",0,0,0),
("A familiar plant grows near a sheltered bank.","The patrol identifies the plant.","The plant is too damaged to identify.",0,0,0),
("Several unfamiliar leaves grow in a clearing.","The patrol studies the leaves carefully.","The patrol cannot identify the leaves safely.",0,0,0),
("A thorny path leads toward promising vegetation.","The patrol finds a promising herb location.","The thorns prevent further exploration.",0,0,.04)]}
_DAWN_RECRUIT_EVENTS=[
("A hungry loner watches from a distance.","The loner accepts an invitation to visit camp."),
("A wandering rogue asks whether the territory is occupied.","The rogue is interested in joining the new Clan."),
("A former kittypet approaches cautiously.","The kittypet asks for a chance to live in the wild."),
("A solitary traveler asks about the Clan.","The traveler agrees to meet the Clan's leader."),
("An exhausted stranger rests beneath a bush.","The stranger accepts the patrol's offer of shelter."),
("A curious young cat follows the patrol's scent.","The young cat asks to join the Clan.")]
def _dawn_choose_encounter(kind):
  n=len(_dawn_food_members())
  chance=.25 if n<=1 else .18 if n<=5 else .12 if n<=10 else .07 if n<=20 else .03
  if kind!="training" and random.random()<chance and len(clangensim_data.get("pending_recruits",{}))<max(3,n//2):
    intro,success=random.choice(_DAWN_RECRUIT_EVENTS)
    return (intro,success,"The stranger politely declines and continues on their way.",0,0,0,"recruit")
  return (*random.choice(_DAWN_PATROL_EVENTS[kind]),"ordinary")
def _dawn_resolve_encounter(patrol):
  cats=patrol.patrol_cats;kind=patrol.kind
  intro,good,bad,lo,hi,risk,category=patrol.encounter
  skill={"hunting":"hunting","border":"combat","training":"agility","med":"herbs"}[kind]
  points=sum(_special_skill_record(c)["points"].get(skill,0) for c in cats)/len(cats)
  chance=min(.95,.55+points/250)
  if category=="recruit":
    chance=min(.95,.80+_justice_beliefs(cats[0])["mercy"]/500)
  elif kind=="hunting" and str(game.clan.current_season).lower()=="leaf-bare":chance-=.12
  fatigue=sum(max(0,60-_dawn_energy(c)["energy"]) for c in cats)/len(cats)
  chance=max(.15,chance-fatigue/250)
  risk=min(.35,risk+fatigue/500)
  success=random.random()<chance
  result=good if success else bad
  details=[];ids=[c.ID for c in cats]
  if success and category=="recruit":
    age=random.randint(12,70) if random.random()<.85 else random.randint(6,11)
    guest=Cat(status="warrior" if age>=12 else "apprentice",moons=age,backstory="clanborn")
    guest.name.suffix=""
    guest.name.specsuffix_hidden=True
    _initialize_closed_clan()
    clangensim_data["pending_recruits"][guest.ID]={"moon":game.clan.age,"rank":_recruitment_rank(guest)}
    guest.outside=True
    game.clan.add_cat(guest)
    Cat.outside_cats[guest.ID]=guest
    clangensim_data["recruitment_members"]=[cid for cid in clangensim_data["recruitment_members"] if cid!=guest.ID]
    ids.append(guest.ID)
    details.append(f"{guest.name} is waiting in Cats > Pending recruits. Accept them to join the Clan.")
  elif success and kind=="hunting" and game.clan.freshkill_pile:
    caught=random.randint(lo,hi)+max(0,len(cats)-1)+int(points//50)
    game.clan.freshkill_pile.add_freshkill(caught)
    details.append(f"Fresh-kill added: {caught}.")
  if not success and risk and random.random()<risk:
    injured=random.choice(cats);injured.get_injured("claw-wound")
    details.append(f"{injured.name} suffers a claw-wound.")
  for c in cats:
    mid=getattr(patrol,"survival_temporary_mentors",{}).get(c.ID,c.mentor)
    mentor=Cat.all_cats.get(mid)
    if mentor not in cats or not _mentor_allowed(mentor):mentor=None
    _special_skill_gain(c,skill,(2.4 if success else 1.2)*_dawn_action_scale(),mentor)
    if mentor:_special_skill_gain(mentor,"teaching",.15)
  game.cur_events_list.append(Single_Event(result+" "+" ".join(details),["misc"],ids))
  return to_js([result," ".join(details),None])

_DAWN_COSTS={"hunting":25,"border":20,"training":30,"med":15}
_DAWN_LIMITS={"hunting":2,"border":2,"training":1,"med":2}
def _dawn_energy(c):
  state=clangensim_data["dawn"]
  rec=state.setdefault("energy",{}).setdefault(c.ID,{"energy":100,"used":{},"day":state["day"]})
  if rec["day"]!=state["day"]:
    rec["workedYesterday"]=bool(rec["used"])
    rec["used"]={};rec["day"]=state["day"]
  return rec
def _dawn_cost(c,kind):
  return max(10,_DAWN_COSTS[kind]-int(_special_skill_record(c)["points"].get("endurance",0)//20))
def _dawn_patrol_available(c,kind=None):
  if any(c.ID==x.ID for patrol in current_patrols.values() for x in patrol.patrol_cats):return False
  rec=_dawn_energy(c)
  if any(rec["used"].get(k,0) for k in _DAWN_LIMITS):return False
  kinds=[kind] if kind else (["med"] if c.status.startswith("medicine cat") else ["hunting","border","training"])
  return any(k in _DAWN_LIMITS and rec["used"].get(k,0)<_DAWN_LIMITS[k] and rec["energy"]>=_dawn_cost(c,k) for k in kinds)
def _spend_patrol(patrol):
  if "dawn" not in clangensim_data:return _training_spend(patrol.patrol_cats)
  kind=getattr(patrol,"kind",getattr(patrol,"survival_skill_type","hunting"))
  if any(not _dawn_patrol_available(c,kind) for c in patrol.patrol_cats):raise ValueError("Daily patrol limit or energy exhausted.")
  state=clangensim_data["dawn"]
  daily=state.setdefault("patrolQuota",{"day":state["day"],"hunting":0,"border":0})
  if daily["day"]!=state["day"]:
    daily={"day":state["day"],"hunting":0,"border":0};state["patrolQuota"]=daily
  if kind in ("hunting","border"):daily[kind]+=1
  for c in patrol.patrol_cats:
    rec=_dawn_energy(c);rec["energy"]-= _dawn_cost(c,kind);rec["used"][kind]=rec["used"].get(kind,0)+1
    if rec["energy"]<30:_dev_emotion(_development_record(c),stress=3)
def _dawn_recover_energy():
  pile=game.clan.freshkill_pile
  for c in _dawn_food_members():
    rec=_dawn_energy(c)
    n=pile.nutrition_info.get(c.ID) if pile else None
    pct=n.percentage if n else 100
    fed=c.ID in clangensim_data["dawn"].get("fedToday",[])
    recovery=15 if pct<25 else 40 if pct<75 or not fed else 80
    if fed and pct>=75 and not rec.get("workedYesterday",False):recovery=100
    if c.not_working():recovery=min(recovery,40)
    rec["energy"]=min(100,rec["energy"]+recovery)

def _kit_play_skill(cat,rec):
  if cat.moons<1 or cat.moons>=6 or _recovery_blocks_learning(cat):return
  if rec.get("lastKitPlay")==cat.moons:return
  rec["lastKitPlay"]=cat.moons
  if random.random()<.20:return
  options=[("agility","plays chase around the nursery"),("combat","play-wrestles with other kits"),("stealth","practices sneaking around camp"),("tracking","follows familiar scents around camp"),("patience","listens to an elder's stories"),("emotional support","comforts another kit"),("climbing","scrambles over a small log"),("hunting","pounces on a drifting leaf")]
  options=[(s,t) for s,t in options if s in rec["points"]]
  trait=_survival_trait_label(cat)
  favored={"curious":("tracking","climbing"),"inquisitive":("tracking","stealth"),"energetic":("agility","combat"),"gentle-hearted":("emotional support","patience"),"clingy":("emotional support",),"mischievous":("stealth","agility"),"determined":("hunting","combat")}.get(trait,())
  skill,activity=random.choices(options,weights=[3 if s in favored else 1 for s,t in options])[0]
  before=rec["points"][skill]
  rec["points"][skill]=round(min(8,before+random.uniform(.4,1.5)*_SKILL_APTITUDES[rec["aptitude"][skill]][1]),2)
  if rec["points"][skill]>before:
    game.cur_events_list.append(Single_Event(f"{cat.name} {activity}, developing early {skill} skills.",["misc"],[cat.ID]))

def _repair_admitted_members():
  _initialize_closed_clan()
  pending=clangensim_data["pending_recruits"]
  excluded=set(clangensim_data["declined_recruits"])|set(clangensim_data["war_prisoners"])|set(clangensim_data["released_prisoners"])
  for cid in clangensim_data["recruitment_members"]:
    c=Cat.all_cats.get(cid)
    if not c or c.dead or c.exiled or c.outside or cid in pending or cid in excluded:continue
    if cid not in game.clan.clan_cats:game.clan.add_cat(c)
    if not any(x.ID==cid for x in Cat.all_cats_list):Cat.all_cats_list.append(c)
    Cat.outside_cats.pop(cid,None)

def _autonomy_enabled():
  return game.clan.clan_settings.get("cat autonomy",True)
def _personality_refuses(c,kind):
  if not _autonomy_enabled() or "dawn" not in clangensim_data or c.status=="leader":return False
  rec=_development_record(c);em=rec["emotions"];energy=_dawn_energy(c)["energy"]
  trait=_survival_trait_label(c)
  threshold=15 if trait in ("reckless","devoted","ambitious") else 40 if trait in ("careful","cautious","reserved","independent") else 25
  axes=_individuality(c)["axes"]
  threshold=max(10,min(45,threshold+round((axes["patience"]-axes["courage"])/10)))
  if energy>=threshold or em["stress"]<45:return False
  # Stable decision for this day, so repeatedly clicking cannot reroll.
  import hashlib
  roll=int(hashlib.sha256(f"{c.ID}:{_autonomy_clock()}:{kind}".encode()).hexdigest()[:8],16)%100
  chance=min(75,max(0,threshold-energy+em["stress"]//3-_justice_beliefs(c)["loyalty"]//5))
  return roll<chance
def _personal_change_request(c,rec):
  axes=_individuality(c)["axes"]
  if c.status in _TRAINING_MENTORS and not rec.get("retraining") and not _recovery_blocks_learning(c) and game.clan.age-rec.get("lastRoleChange",-100)>=6:
    if c.status=="apprentice" and axes["confidence"]<40 and axes["empathy"]>=60 and _career_mentors(c,"medicine cat apprentice"):
      return "role change","They feel uncomfortable with confrontation and would rather learn to heal injured Clanmates.","medicine cat apprentice"
    if c.status=="apprentice" and axes["empathy"]>=70 and axes["patience"]>=65 and _career_mentors(c,"mediator apprentice"):
      return "role change","They find resolving disagreements more rewarding than combat training.","mediator apprentice"
    if c.status!="apprentice" and axes["courage"]>=70 and axes["ambition"]>=65 and not _warrior_disqualified(c) and _career_mentors(c,"apprentice"):
      return "role change","They have discovered a strong desire to defend the Clan as a warrior.","apprentice"
  change=_career_change_request(c,rec)
  if change:return change
  em=rec["emotions"]
  mentor=_training_mentor(c)
  if mentor and (_justice_bond(c,mentor)<0 or em["stress"]>=65 or (axes["sensitivity"]>=65 and _individuality(mentor)["axes"]["patience"]<35)):
    candidates=[x for x in Cat.all_cats.values() if x.ID!=mentor.ID and _mentor_allowed(x) and c.is_valid_mentor(x) and not x.not_working() and not _queen_duty(x)]
    best=max(candidates,key=lambda x:_justice_bond(c,x),default=None)
    if best and _justice_bond(c,best)>_justice_bond(c,mentor)+10:return "mentor change",f"They feel uncomfortable training with {mentor.name} and would prefer {best.name} as their mentor.",best.ID
  if c.status in ("warrior","mediator") and c.moons>=90 and not c.apprentice and (em["stress"]>=55 or c.moons>=120):
    return "retirement","They feel ready to retire from active duties.",None
  return None,None,None
# Personality-conditioned everyday events: 30 behavior families, five narratives each.
_PERSONALITY_STORIES=[["empathy","patience","peer","stress",-3,"trust",2,["notices {b} struggling and listens without judgment","offers {b} reassurance after a difficult day","sits quietly with {b} until they feel calmer","helps {b} talk through their worries","checks on {b} after a stressful morning"]],["sociability","playfulness","peer","happiness",3,"platonic_like",2,["invites {b} to chase falling leaves","shares a silly story with {b}","challenges {b} to a playful race","makes {b} laugh with an exaggerated hunting tale","starts a friendly game with {b}"]],["aggression","-patience","rival","stress",3,"dislike",2,["snaps at {b} over a minor disagreement","loses patience with {b} during a conversation","criticizes {b} for a small mistake","argues with {b} over sharing a resting spot","takes offense at a remark from {b}"]],["forgiveness","empathy","rival","stress",-2,"dislike",-3,["decides to put an old disagreement with {b} aside","offers {b} a sincere apology","tries to understand why {b} upset them","makes a small gesture of peace toward {b}","agrees to give {b} another chance"]],["jealousy","ambition","peer","stress",2,"jealousy",3,["compares their achievements with {b}","envies the attention {b} receives","wonders why {b} seems more appreciated","feels competitive around {b}","quietly resents {b}'s reputation"]],["protectiveness","loyalty","peer","happiness",2,"trust",2,["promises to look out for {b}","checks that {b} has a comfortable nest","offers to keep {b} company","reassures {b} that they are not alone","makes sure {b} feels included"]],["-confidence","sensitivity","self","stress",2,"",0,["worries that they are disappointing the Clan","replays a small mistake in their mind","hesitates before sharing an opinion","wonders whether they are good enough","feels embarrassed about needing help"]],["confidence","courage","self","confidence",2,"",0,["reflects proudly on how far they have come","decides not to let a setback define them","feels ready to face a new challenge","recognizes their own strengths","resolves to speak up more often"]],["independence","-sociability","self","stress",-3,"",0,["enjoys a quiet moment away from the bustle of camp","chooses to spend the evening alone","finds peace watching the clouds","takes time to reflect in solitude","enjoys the silence before dawn"]],["discipline","ambition","skill","confidence",1,"",0,["sets aside time to refine their technique","works carefully on a weakness","sets a small personal training goal","repeats a difficult exercise until it feels natural","takes pride in steady improvement"]],["curiosity","adaptability","skill","happiness",2,"",0,["experiments with a different technique","tries a new approach to their duties","explores an unfamiliar way of practicing","reflects on a lesson from another Clanmate","discovers a useful variation on a familiar exercise"]],["honesty","courage","peer","confidence",1,"trust",2,["admits a mistake to {b}","shares an honest concern with {b}","keeps a promise made to {b}","speaks candidly with {b} about their worries","acknowledges that {b} was right"]],["-honesty","ambition","peer","stress",1,"trust",-2,["exaggerates an accomplishment while talking to {b}","tries to impress {b} with a questionable story","takes more credit than they deserve in front of {b}","avoids admitting a mistake to {b}","makes an excuse that leaves {b} doubtful"]],["traditionalism","loyalty","self","happiness",2,"",0,["reflects on the importance of Clan traditions","takes comfort in familiar Clan customs","thinks about the lessons of past generations","feels proud of their Clan's heritage","quietly remembers the warriors who came before them"]],["independence","-traditionalism","self","confidence",1,"",0,["questions whether old customs always make sense","imagines a different way to organize Clan life","reflects on a rule they disagree with","decides that tradition should not prevent improvement","considers how the Clan could change for the better"]],["empathy","protectiveness","kit","happiness",3,"trust",2,["tells {b} a comforting nursery story","helps {b} feel included in a game","reassures {b} after a frightening noise","listens patiently to {b}'s endless questions","spends time entertaining {b}"]],["patience","discipline","apprentice","confidence",2,"trust",2,["encourages {b} to learn at their own pace","reminds {b} that mistakes are part of learning","praises {b}'s persistence","helps {b} feel less discouraged about training","shares advice with {b} about overcoming setbacks"]],["sensitivity","-forgiveness","rival","stress",2,"dislike",1,["remembers an unkind remark from {b}","finds it difficult to forget a disagreement with {b}","feels hurt remembering how {b} treated them","avoids a conversation with {b} after an old quarrel","struggles to let go of resentment toward {b}"]],["-impulsiveness","patience","self","stress",-2,"",0,["takes time to consider a difficult decision","decides to think before speaking","reflects on the consequences of their choices","waits until they feel calm before acting","carefully considers what matters most"]],["impulsiveness","playfulness","self","happiness",2,"",0,["spontaneously races around camp","finds amusement in a sudden burst of energy","abandons a boring conversation to chase a leaf","gets distracted by a passing butterfly","decides to enjoy a moment of silliness"]],["-ambition","patience","self","happiness",2,"",0,["feels content with their place in the Clan","appreciates an ordinary peaceful day","decides that recognition is not everything","enjoys doing familiar duties without pressure","reflects that a quiet life suits them"]],["adaptability","confidence","self","stress",-2,"",0,["accepts that not everything goes according to plan","finds a new perspective on a recent frustration","decides to move on from a minor setback","adjusts their expectations for the day","feels comfortable trying a different routine"]],["sociability","empathy","peer","loneliness",-3,"platonic_like",2,["asks {b} to share a meal","seeks out {b} for a friendly chat","shares a fond memory with {b}","enjoys watching the sunset with {b}","invites {b} to sit nearby"]],["-independence","sensitivity","peer","loneliness",-3,"comfortable",2,["asks {b} for reassurance","seeks comfort beside {b}","confides a worry to {b}","feels safer spending time with {b}","asks {b} to stay a little longer"]],["curiosity","playfulness","self","happiness",2,"",0,["watches insects with fascination","investigates an interesting scent in camp","studies the shapes of passing clouds","collects an unusual leaf","finds a new favorite spot to watch birds"]],["-aggression","forgiveness","rival","stress",-2,"dislike",-2,["chooses not to escalate a disagreement with {b}","lets a minor insult from {b} pass","decides peace matters more than winning an argument with {b}","gives {b} some space after a disagreement","tries to start fresh with {b}"]],["ambition","confidence","self","confidence",2,"",0,["imagines achieving a greater responsibility someday","reflects on their personal ambitions","sets a new goal for their future","feels determined to make their Clan proud","considers what kind of legacy they want to leave"]],["protectiveness","-confidence","peer","stress",2,"comfortable",1,["worries unnecessarily about {b}'s wellbeing","checks on {b} more often than usual","asks {b} to be careful","finds it difficult to stop worrying about {b}","feels relieved after seeing {b} safe in camp"]],["discipline","sensitivity","skill","stress",1,"",0,["carefully repeats a technique they found frustrating","tries to correct a small flaw in their work","holds themselves to a demanding standard","spends time reviewing their mistakes","works to improve a detail others overlook"]],["loyalty","empathy","peer","happiness",2,"trust",2,["thanks {b} for being part of their life","offers {b} encouragement","expresses appreciation for {b}'s company","reminds {b} that their contributions matter","shares a moment of gratitude with {b}"]]]
def _personality_story(c,rec,peers):
  axes=_individuality(c)["axes"]
  state=_individuality(c)
  recent=state.setdefault("recentStories",[])
  options=[]
  def value(k):return 100-axes[k[1:]] if k.startswith("-") else axes[k]
  for i,(a,b,kind,emotion,delta,relation,change,lines) in enumerate(_PERSONALITY_STORIES):
    if min(value(a),value(b))<55 or i in recent:continue
    targets=[p for p in peers if _training_member(p)]
    if kind=="rival":targets=[p for p in targets if c.relationships[p.ID].dislike>=25]
    elif kind=="kit":
      if c.moons<12:continue
      targets=[p for p in Cat.all_cats.values() if _training_member(p) and 0<p.moons<6 and p.ID in c.relationships]
    elif kind=="apprentice":
      if c.moons<12:continue
      targets=[p for p in targets if p.status in _TRAINING_MENTORS]
    elif kind=="peer":targets=[p for p in targets if _justice_bond(c,p)>0 or relation in ("jealousy","trust") and change<0 or relation=="jealousy"]
    if kind not in ("self","skill") and not targets:continue
    skill=rec.get("enjoys")
    if kind=="skill" and (skill not in _SKILL_ROLE.get(c.status,()) or _queen_duty(c) or _recovery_blocks_learning(c)):continue
    options.append((i,targets,(value(a)+value(b))/2-50))
  if not options:return None,[c.ID]
  i,targets,_=random.choices(options,weights=[x[2] for x in options])[0]
  a,b,kind,emotion,delta,relation,change,lines=_PERSONALITY_STORIES[i]
  target=random.choice(targets) if kind not in ("self","skill") else None
  message=f"{c.name} "+random.choice(lines).format(b=str(target.name) if target else "")+"."
  _dev_emotion(rec,**{emotion:delta})
  if target and relation:
    _survival_change_relation(c if relation=="jealousy" else target,c if relation!="jealousy" else target,{relation:change})
  if kind=="skill":
    gain=_special_skill_gain(c,rec["enjoys"],.8)
    if gain:message+=f" (+{gain:g} skill)"
  state["recentStories"]=(recent+[i])[-4:]
  return message,[c.ID]+([target.ID] if target else [])

def _personality_event(c,rec,peers):
  if random.random()<.75:
    story=_personality_story(c,rec,peers)
    if story[0]:return story
  trait=_survival_trait_label(c);em=rec["emotions"]
  friend=max(peers,key=lambda x:_justice_bond(c,x),default=None)
  axes=_individuality(c)["axes"]
  choices=[]
  def offer(weight,kind,target=None):
    if weight>0:choices.append((weight,kind,target))
  if friend and _justice_bond(c,friend)>0:
    offer(max(0,(axes["sociability"]+100-axes["independence"])/2-55),"companionship",friend)
    offer(max(0,(axes["playfulness"]+axes["curiosity"])/2-55),"play",friend)
  if peers:
    target=max(peers,key=lambda x:_development_record(x)["emotions"]["stress"])
    if _development_record(target)["emotions"]["stress"]>=40:
      offer(max(0,(axes["empathy"]+axes["patience"])/2-50),"comfort",target)
    rival=max(peers,key=lambda x:c.relationships[x.ID].dislike)
    if c.relationships[rival.ID].dislike>=25:
      offer(max(0,axes["forgiveness"]-60),"reconcile",rival)
      offer(max(0,(axes["aggression"]+100-axes["patience"])/2-60),"argue",rival)
  skill=rec.get("enjoys")
  if skill in _SKILL_ROLE.get(c.status,()) and not _queen_duty(c) and not _recovery_blocks_learning(c):
    offer(max(0,(axes["ambition"]+axes["discipline"])/2-50),"practice")
  if choices and random.random()<.8:
    _,kind,target=random.choices(choices,weights=[x[0] for x in choices])[0]
    if kind=="practice":
      gain=_special_skill_gain(c,skill,1.5)
      if gain:return f"{c.name} chooses to practice {skill} in their free time. (+{gain:g} skill)",[c.ID]
    else:
      if kind=="comfort":
        _dev_emotion(_development_record(target),stress=-4,loneliness=-2)
        _survival_change_relation(target,c,{"trust":2})
        message=f"{c.name} notices {target.name} is stressed and offers comfort."
      elif kind=="reconcile":
        _survival_change_relation(c,target,{"dislike":-3,"trust":1})
        message=f"{c.name} decides to let go of some resentment toward {target.name}."
      elif kind=="argue":
        _survival_change_relation(target,c,{"dislike":2,"trust":-1})
        _dev_emotion(_development_record(target),stress=3)
        message=f"{c.name} loses patience with {target.name}, starting an argument."
      elif kind=="play":
        _dev_emotion(_development_record(target),happiness=3)
        _survival_change_relation(target,c,{"platonic_like":2})
        message=f"{c.name} invites {target.name} to play."
      else:
        _dev_emotion(rec,loneliness=-4)
        _survival_change_relation(c,target,{"platonic_like":2})
        message=f"{c.name} seeks out {target.name} for companionship."
      return message,[c.ID,target.ID]
  if (trait in ("protective","empathetic","gentle","devoted") or _individuality(c)["axes"]["empathy"]>=75) and peers:
    target=max(peers,key=lambda x:_development_record(x)["emotions"]["grief"])
    other=_development_record(target)
    if other["emotions"]["grief"]>=30:
      _dev_emotion(other,grief=-3,loneliness=-3)
      _survival_change_relation(target,c,{"trust":2,"comfortable":2})
      return f"{c.name} stays beside grieving {target.name}.",[c.ID,target.ID]
  if trait in ("jealous","proud") and peers:
    target=max(peers,key=lambda x:max(_special_skill_record(x)["points"].values()))
    if max(_special_skill_record(target)["points"].values())>max(_special_skill_record(c)["points"].values())+15:
      _survival_change_relation(c,target,{"jealousy":2})
      return f"{c.name} envies {target.name}'s accomplishments.",[c.ID,target.ID]
  if trait in ("mischievous","playful") and friend:
    _survival_change_relation(friend,c,{"platonic_like":1} if _justice_bond(friend,c)>0 else {"dislike":1})
    return f"{c.name} plays a harmless prank on {friend.name}.",[c.ID,friend.ID]
  if trait in ("clingy","devoted") and friend:
    _dev_emotion(rec,loneliness=-3)
    return f"{c.name} chooses to spend the evening beside {friend.name}.",[c.ID,friend.ID]
  return None,[c.ID]

# Curated natural compounds; preserve loaded and manually supplied names.
_NATURAL_SUFFIXES=tuple(_CANON_SUFFIXES)
_NATURAL_GROUPS={
 "bird":("flight","wing","feather","song","tail","claw","shade","heart","step","sky"),
 "plant":("leaf","shade","flower","bloom","petal","thorn","stem","root","breeze","fall","heart","fur"),
 "water":("ripple","splash","mist","pool","stream","brook","shine","step","heart","tail"),
 "color":("fur","pelt","stripe","spot","patch","whisker","mist","shade","light","shine","heart","tail"),
 "swift":("step","leap","flight","strike","claw","foot","wind","heart"),
}
def _natural_suffix(prefix,preferred=None,used=()):
  a=str(prefix or "").lower()
  def valid(s):
    b=s.lower()
    return bool(a and b and a not in b and b not in a and not (a[-2:]==b[0]*2 or b[:2]==a[-1]*2) and (a+b) not in Name.names_dict.get("inappropriate_names",[]) and not (prefix in Name.names_dict.get("animal_prefixes",[]) and s in Name.names_dict.get("animal_suffixes",[])) and (a+b) not in used)
  group="bird" if a in ("finch","raven","crow","sparrow","lark","hawk","owl","eagle","robin","wren","thrush","dove","jay","swallow","falcon") else "plant" if a in ("willow","fern","bracken","oak","pine","birch","maple","holly","ivy","clover","rose","briar","thistle","heather","reed","laurel","ash","cedar") else "water" if a in ("rain","river","lake","brook","stream","pond","mist","dew","wave") else "color" if a in ("amber","gold","silver","black","white","gray","grey","cream","ginger","russet","snow","frost","smoke","coal") else "swift" if a in ("swift","quick","fleet","running","lightning") else None
  allowed=[s for s in _NATURAL_SUFFIXES if valid(s)]
  if not allowed:return preferred or "fur"
  if preferred in allowed and random.random()<.35:return preferred
  favored=_NATURAL_GROUPS.get(group,())
  return random.choices(allowed,weights=[4 if s in favored else 1 for s in allowed])[0]

def _unique_clan_names(candidates=None):
  if candidates is None:
    admitted=set(clangensim_data.get("recruitment_members",[]))
    candidates=[c for c in Cat.all_cats.values() if not c.dead and (c.ID in admitted or _training_member(c))]
  candidates=sorted(candidates,key=lambda c:(-c.moons,str(c.ID)))
  reserved={str(c.name.prefix).casefold() for c in candidates}
  available=[p for p in dict.fromkeys(Name.names_dict.get("normal_prefixes",[])) if p.casefold() not in reserved]
  random.shuffle(available)
  seen=set()
  for c in candidates:
    key=str(c.name.prefix).casefold()
    if key not in seen:
      seen.add(key)
      continue
    if not available:continue
    prefix=available.pop()
    c.name.prefix=prefix
    if c.name.suffix and "dawn" not in clangensim_data:
      c.name.suffix=_natural_suffix(prefix,c.name.suffix)
    seen.add(prefix.casefold())
    origin=clangensim_data.get("name_origins_v1",{}).get(c.ID)
    if origin and origin.get("prefix")!=prefix:
      clangensim_data["name_origins_v1"].pop(c.ID,None)

# Fictional gameplay distribution; preserve established relationships.
def _romantic_orientation(c):
  records=clangensim_data.setdefault("romantic_orientation_v1",{})
  if c.ID not in records:
    import hashlib
    roll=int(hashlib.sha256(f"{game.clan.name if game.clan else ''}:{c.ID}:orientation".encode()).hexdigest()[:12],16)%100
    partners=[Cat.all_cats[mid] for mid in c.mate if mid in Cat.all_cats]
    same=any(m.gender==c.gender for m in partners)
    different=any(m.gender!=c.gender for m in partners)
    records[c.ID]="bisexual" if same and different else "gay" if same else "straight" if different else "straight" if roll<94 else "bisexual" if roll<99 else "gay"
  return records[c.ID]

def _romantic_attraction(a,b):
  if b.ID in a.mate:return True
  orientation=_romantic_orientation(a)
  return orientation=="bisexual" or (a.gender==b.gender)==(orientation=="gay")

_original_orientation_mate_check=Cat.is_potential_mate
def _orientation_mate_check(self,other_cat,*args,**kwargs):
  if not _feature_enabled("mate formation") and other_cat is not None and other_cat.ID not in self.mate:return False
  if game.clan and other_cat is not None and other_cat.ID not in self.mate:
    if not game.clan.clan_settings.get("medicine cat relationships",True) and any(c.status in ("medicine cat","medicine cat apprentice") for c in (self,other_cat)):return False
  if not _original_orientation_mate_check(self,other_cat,*args,**kwargs):return False
  return _romantic_attraction(self,other_cat) and _romantic_attraction(other_cat,self)
Cat.is_potential_mate=_orientation_mate_check

_original_natural_name_init=Name.__init__
def _natural_name_init(self,prefix=None,suffix=None,biome=None,specsuffix_hidden=False,load_existing_name=False,cat=None):
  _original_natural_name_init(self,prefix,suffix,biome,specsuffix_hidden,load_existing_name,cat)
  if load_existing_name or suffix is not None or not self.prefix:return
  if "dawn" in clangensim_data:
    self.suffix=""
    self.specsuffix_hidden=True
    return
  if cat is not None and getattr(cat,"status",None) in ("loner","rogue","kittypet"):return
  used={(str(c.name.prefix)+str(c.name.suffix)).lower() for c in Cat.all_cats.values() if c is not cat and not c.dead and not c.outside and getattr(c,"name",None)}
  self.suffix=_natural_suffix(self.prefix,self.suffix,used)
Name.__init__=_natural_name_init

# Persistent career transitions and forbidden relationship stories.
_JUSTICE_CODE.update({"medicine cat parenthood":3,"forbidden cross-clan relationship":3})
_CAREER_TRACKS={"apprentice":"apprentice","warrior":"apprentice","medicine cat":"medicine cat apprentice","medicine cat apprentice":"medicine cat apprentice","mediator":"mediator apprentice","mediator apprentice":"mediator apprentice"}
def _career_mentors(c,target):
  return [m for m in Cat.all_cats.values() if m.ID!=c.ID and _training_member(m) and m.status in _TRAINING_MENTORS[target] and _mentor_allowed(m) and not _recovery_blocks_learning(m) and not _queen_duty(m)]
def _career_change_request(c,rec):
  if c.status not in _CAREER_TRACKS or rec.get("retraining") or c.apprentice or _queen_duty(c) or _recovery_blocks_learning(c):return None
  if game.clan.age-rec.get("lastRoleChange",-100)<12:return None
  if c.status=="medicine cat" and not any(m.ID!=c.ID and _training_member(m) and m.status=="medicine cat" for m in Cat.all_cats.values()):return None
  trait=_survival_trait_label(c)
  favored={"compassionate":"medicine cat apprentice","gentle":"medicine cat apprentice","devoted":"medicine cat apprentice","empathetic":"mediator apprentice","diplomatic":"mediator apprentice","protective":"apprentice","reckless":"apprentice","bold":"apprentice"}
  points=_special_skill_record(c)["points"]
  def score(role):
    skills=_DEV_ASSESSMENTS[role]
    return sum(points[s] for s in skills)/len(skills)+(25 if rec.get("enjoys") in skills else 0)+(25 if favored.get(trait)==role else 0)
  current=_CAREER_TRACKS[c.status]
  choices=[role for role in _TRAINING_MENTORS if role!=current and (role!="apprentice" or not _warrior_disqualified(c)) and _career_mentors(c,role)]
  if not choices:return None
  target=max(choices,key=score)
  if score(target)<score(current)+12 or random.random()>.35:return None
  return "role change",f"They want to train as a {_TRAINING_PROMOTION[target]} instead of continuing their current duties.",target
def _begin_role_retraining(c,target):
  if target=="apprentice" and _warrior_disqualified(c):raise ValueError("This cat cannot safely perform warrior duties")
  if target not in _TRAINING_MENTORS or c.status not in _CAREER_TRACKS or target==_CAREER_TRACKS[c.status] or c.apprentice or _recovery_blocks_learning(c):raise ValueError("Role change is no longer eligible")
  mentors=_career_mentors(c,target)
  if not mentors:raise ValueError("No qualified healthy mentor")
  if c.status=="medicine cat" and not any(m.ID!=c.ID and _training_member(m) and m.status=="medicine cat" for m in Cat.all_cats.values()):raise ValueError("The Clan needs another qualified healer first")
  rec=_development_record(c)
  rec["lastRoleChange"]=game.clan.age
  rec["retraining"]={"started":game.clan.age+1,"healthyMoons":0,"suffix":c.name.suffix,"oldRole":c.status}
  rec["career"]=None;rec["careerAchieved"]=False;rec["assessment"]=None
  _elite_state()["members"].pop(c.ID,None)
  c.status_change(target,resort=True)
  c.update_mentor()
  _dev_memory(c,f"Begins retraining as a {_TRAINING_PROMOTION[target]}.","neutral")
def _retraining_tick():
  for c in Cat.all_cats.values():
    if not _training_member(c) or c.status not in _TRAINING_MENTORS:continue
    rec=_development_record(c);r=rec.get("retraining")
    if not r or _recovery_blocks_learning(c):continue
    mentor=_training_mentor(c)
    if mentor and not _recovery_blocks_learning(mentor):r["healthyMoons"]+=1
def _medicine_pregnancy_case(parent):
  if not _feature_enabled("justice system"):return
  marker=clangensim_data.setdefault("parenthood_pregnancies_v1",{}).setdefault(parent.ID,{})
  key=marker.setdefault("justiceCase","medpreg:"+parent.ID+":"+str(game.clan.age))
  case=_justice_create(parent,None,"medicine cat parenthood",key)
  case["evidence"]=100
  marker["secret"]=False
  if not case["publicApplied"]:
    _justice_public(case)
    _justice_event(f"{parent.name}'s announced pregnancy breaks the medicine cat code. The Clan must decide how to respond.",[parent.ID],True)
  return case
def _secret_parenthood_tick():
  for cid,marker in clangensim_data.get("parenthood_pregnancies_v1",{}).items():
    c=Cat.all_cats.get(cid)
    if c and _training_member(c) and marker.get("secret") and cid in game.clan.pregnancy_data:
      _dev_emotion(_development_record(c),stress=8,fear=5)
      if random.random()<.25:game.cur_events_list.append(Single_Event(f"{c.name} struggles to conceal their pregnancy while tending to the Clan.",["misc"],[c.ID]))
  for rec in clangensim_data.get("secret_parenthood_v1",{}).values():
    if rec["revealed"]:continue
    parent=Cat.all_cats.get(rec["parent"])
    caregiver=Cat.all_cats.get(rec["caregiver"])
    kits=[Cat.all_cats.get(k) for k in rec["kits"]]
    kits=[k for k in kits if k and _training_member(k)]
    if not kits:continue
    if caregiver and _training_member(caregiver) and any(k.moons<6 for k in kits):
      _dev_emotion(_development_record(caregiver),stress=5)
      if random.random()<.18:game.cur_events_list.append(Single_Event(f"{caregiver.name} struggles with the extra demands of raising a secret litter.",["misc"],[caregiver.ID]))
    older=[k for k in kits if k.moons>=6 and k.ID not in rec["knows"]]
    if older and random.random()<.035:
      k=random.choice(older);rec["knows"].append(k.ID)
      _dev_emotion(_development_record(k),stress=12)
      _dev_memory(k,"Discovered the truth about their biological parent.","negative")
      game.cur_events_list.append(Single_Event(f"{k.name} discovers the truth about their parentage.",["misc"],[k.ID,rec["parent"]]))
    if random.random()<.015+(.025 if rec["knows"] else 0):
      rec["revealed"]=True
      game.cur_events_list.append(Single_Event("The Clan discovers the truth about a secret litter.",["misc"],[rec["parent"],rec["caregiver"]]+[k.ID for k in kits]))
      if parent and _training_member(parent) and _feature_enabled("justice system"):
        case=_justice_create(parent,None,"medicine cat parenthood","secretlitter:"+rec["parent"]+":"+str(rec["moon"]))
        case["evidence"]=100
        if not case["publicApplied"]:_justice_public(case)

def _forbidden_birth(parent,kits):
  tradition=_justice_beliefs(parent)["tradition"]
  _dev_emotion(_development_record(parent),stress=8+tradition//5,fear=5+tradition//5)
  _dev_memory(parent,"Fears the consequences of breaking the medicine cat code." if tradition>=50 else "Feels conflicted about breaking the medicine cat code.","negative")
  marker=clangensim_data.get("parenthood_pregnancies_v1",{}).get(parent.ID,{})
  if marker.get("secret"):
    siblings=[c for c in Cat.all_cats.values() if c.ID!=parent.ID and _training_member(c) and c.moons>=12 and c.status not in ("medicine cat","medicine cat apprentice") and set(p for p in (c.parent1,c.parent2) if p)&set(p for p in (parent.parent1,parent.parent2) if p) and _justice_bond(parent,c)>=20]
    if siblings and random.random()<.65:
      caregiver=max(siblings,key=lambda c:_justice_bond(parent,c))
      key=parent.ID+":"+str(game.clan.age)
      clangensim_data.setdefault("secret_parenthood_v1",{})[key]={"parent":parent.ID,"caregiver":caregiver.ID,"kits":[k.ID for k in kits],"moon":game.clan.age,"knows":[],"revealed":False}
      for k in kits:
        if caregiver.ID not in k.adoptive_parents:k.adoptive_parents.append(caregiver.ID)
      _dev_memory(caregiver,"Agreed to raise a sibling's secret litter.","neutral")
      game.cur_events_list.append(Single_Event(f"{caregiver.name} agrees to raise {parent.name}'s kits in secret.",["misc"],[caregiver.ID,parent.ID]+[k.ID for k in kits]))
      return
  if not _feature_enabled("justice system"):return
  if marker.get("justiceCase") and any(c["id"]==marker["justiceCase"] for c in _justice_state()["cases"]):return
  key="medbirth:"+parent.ID+":"+str(game.clan.age)
  case=_justice_create(parent,None,"medicine cat parenthood",key)
  case["evidence"]=90
  _dev_emotion(_development_record(parent),stress=12,fear=8)
  game.cur_events_list.append(Single_Event(f"{parent.name} struggles to conceal the truth about their newborn kits.",["misc"],[parent.ID]))
def _forbidden_relationship_tick():
  moon=game.clan.age
  adults=_justice_adults()
  for case in (_justice_state()["cases"] if _feature_enabled("justice system") else []):
    if case["offense"] not in ("medicine cat parenthood","forbidden cross-clan relationship") or case["visibility"]!="secret":continue
    c=Cat.all_cats.get(case["actor"])
    if not _training_member(c):continue
    witnesses=[w for w in adults if w.ID!=c.ID]
    if not witnesses:continue
    if random.random()<.25:
      w=random.choice(witnesses)
      case["visibility"]="private";case["witnesses"]=[w.ID];case["evidence"]=85
      game.cur_events_list.append(Single_Event(f"{w.name} discovers {c.name}'s secret and must decide whether to tell the Clan.",["misc"],[w.ID,c.ID]))
  if not game.clan.clan_settings.get("cross clan relationships",True):return
  records=clangensim_data.setdefault("forbidden_romances_v1",{})
  rivals=_rival_states()
  for c in adults:
    if c.moons<15:continue
    rec=records.get(c.ID)
    if rec:
      if rec.get("ended"):continue
      other=next((x for x in rivals.get(rec["clan"],{}).get("cats",[]) if x["id"]==rec["partner"] and x["state"]=="living"),None)
      if not other:rec["ended"]=True;continue
      if moon-rec["last"]<2 or random.random()>.45:continue
      rec["last"]=moon;rec["stage"]+=1
      name=other["prefix"]+other["suffix"]
      if rec["stage"]==2:
        game.cur_events_list.append(Single_Event(f"{c.name} grows increasingly fond of {name} from {rec['clan']}Clan.",["relation"],[c.ID]))
      elif rec["stage"]==3:
        game.cur_events_list.append(Single_Event(f"{c.name} and {name} confess their feelings in secret.",["relation"],[c.ID]))
        if _feature_enabled("justice system"):
          case=_justice_create(c,None,"forbidden cross-clan relationship","crosslove:"+c.ID+":"+str(moon))
          case["partnerName"]=name;case["partnerClan"]=rec["clan"]
      continue
    if not game.clan.clan_settings.get("medicine cat relationships",True) and c.status=="medicine cat":continue
    if not rivals or random.random()>.002*(1+(100-_justice_beliefs(c)["tradition"])/100):continue
    candidates=[(cl,x) for cl,s in rivals.items() for x in s["cats"] if x["state"]=="living" and x["moons"]>=15 and x["rank"] in ("warrior","mediator","medicine cat","deputy","leader") and not x.get("mate")]
    if not game.clan.clan_settings.get("medicine cat relationships",True):candidates=[(cl,x) for cl,x in candidates if x["rank"]!="medicine cat"]
    if not candidates:continue
    cl,x=random.choice(candidates)
    records[c.ID]={"clan":cl,"partner":x["id"],"stage":1,"last":moon}
    game.cur_events_list.append(Single_Event(f"{c.name} feels an unexpected connection with {x['prefix']+x['suffix']} from {cl}Clan.",["relation"],[c.ID]))
