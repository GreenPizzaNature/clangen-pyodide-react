type ClanInfo = {
  territorySites?: {id:string;name:string;kind:string;known:boolean;visits?:number;discovered?:number;lastVisit?:number;discoverers?:string[]}[];
  name: string;
  age: number;
  gameMode: string;
  dawnDay?: number;
  season: string;
  biome: string;
  campBg: string;
  freshkill?: number;
  requiredFreshkill?: number;
  symbol: string;
  temperament: string;
  reputation: number;
};

type Pelt = {
  name: string;
  colour: string;
  skin: string;
  pattern: string | undefined;
  tortieBase: string | undefined;
  tortiePattern: string | undefined;
  tortieColour: string | undefined;
  spritesName: string;
  whitePatches: string | undefined;
  points: string | undefined;
  vitiligo: string | undefined;
  eyeColour: string;
  eyeColour2: string | undefined;
  scars: Array<string> | undefined;
  tint: string;
  whitePatchesTint: string;
  accessory: string | undefined;
  catSprites: Record<string, number>;
  reverse: boolean;
};

type Name = {
  prefix: string;
  suffix: string;
  display: string;
  specSuffixHidden: boolean;
};

type Severity = "major" | "minor";
type ConditionType = "injury" | "condition" | "illness";

type Condition = {
  name: string;
  type: ConditionType;
  moonStart: number;
  moonsWith: number;
  severity: Severity;
  infectious: boolean;
};

type Cat = {
  ID: string;
  name: Name;
  moons: number;
  conduct?: import('./justiceTypes').Conduct|null;
  generation?: number | null;
  nameOrigin?: {kind:string;prefix:string;text:string;parentID:string;sourceID:string|null;moon:number}|null;
  ambition?: string | null;
  ambitionProgress?: string;
  reputationLabels?: string[];
  fertility?: string | null;
  fertilityMultiplier?: number | null;
  gender: string;
  sex: "male" | "female";
  pronouns: string;
  trait: string;
  skillString: string;
  development?: {emotions:Record<string,number>; memories:{moon:number;age:number;text:string;kind:string}[]; fears:Record<string,number>; parenting:string; enjoys:string; dislikes:string; career:string|null; careerAchieved:boolean; careerProgress:number; upbringing:{support:number;pressure:number;neglect:number}; assessmentDetails:{requirements:{name:string;level:number;required:number}[];ready:boolean;last:{moon:number;result:string}|null}|null; assessment:{moon:number;result:string}|null} | null;
  specializedSkills?: {name: string; level: number; aptitude: string; multiplier: number; specialty: boolean}[];
  status: string;
  careerRole?: string;
  outsideParentOrigin?: {origin:string;clan:string|null}|null;
  emotionalCare?: {kind:string;cause:string;moon:number;recovery:number;sessions:number;requested:boolean;lastSession:number}[];
  queenDuty?: boolean;
  individuality?: {axes:Record<string,number>;secondary:string[];beliefs:Record<string,number>}|null;
  parenthood?: {desire:number; preference:string; career:string|null; training:number; children:number}|null;
  pelt: Pelt;
  age: string;
  outside: boolean;
  pendingRecruit?: boolean;
  prisonerClan?: string | null;
  exiled: boolean;
  isDrivenOff: boolean;
  experienceLevel: string;
  experience: number;
  thought: string;
  description: string;
  canWork: boolean;
  visiblyUnwell?: boolean;
  lives?: number;
  /* this is the display text of the backstory */
  backstory: string;
  dead: boolean;
  inDarkForest: boolean;
  /* TODO: fix these types
     The following fields are only Cats for the first "layer".
     After that, they're strings. */
  mentor: Cat | undefined;
  mentorUnwell?: boolean;
  patrolSubstitutes?: string[];
  apprentices: Cat[];
  formerApprentices: Cat[];
  parents: Cat[];
  adoptiveParents: Cat[];
  mates: Cat[];
  toggles: Toggles;
};

type ConflictStats = {dislike:number; jealousy:number; trust:number; comfort:number; like:number; romance?:number; family?:boolean; mates?:boolean};
type BondMemory = {moon:number;text:string;changes:Record<string,number>;severity:string;kind:string};
type MediationConflict = {a:string; b:string; ab:ConflictStats|null; ba:ConflictStats|null; score:number; done:boolean;historyAB?:BondMemory[];historyBA?:BondMemory[];grudgeAB?:BondMemory|null;grudgeBA?:BondMemory|null};

type Relationship = {
  relationshipTypes?: string[];
  cat_to_id: string;
  cat_from_id: string;
  cat_to: Cat;
  mates: boolean;
  family: boolean;
  romantic_love: number;
  platonic_like: number;
  dislike: number;
  admiration: number;
  comfortable: number;
  jealousy: number;
  trust: number;
  log: string[];
  bondHistory?: BondMemory[];
  grudge?: BondMemory|null;
};

type Family = {
  parents: Cat[];
  siblings: Cat[];
  children: Cat[];
};

type Event = {
  text: string;
  types: Array<string>;
  cats_involved: Array<string>;
};

type Toggles = {
  preventKits: boolean;
  preventRetire: boolean;
  preventMates: boolean;
};

type CatEdit = {
  status: string;
  prefix: string;
  suffix: string;
  hideSpecialSuffix?: boolean;
  mentor?: string;
  mates?: string[];
  toggles?: Toggles;
  gender: string;
  pronouns?: string;
  afterlife?: string;
  notes?: string;
  adoptiveParents?: string[];
};

type PatrolType = "hunting" | "border" | "training" | "med";
type PatrolAction = "proceed" | "antag" | "decline";
type PatrolIntro = {
  text: string;
  canAntagonize: boolean;
  uuid: string;
  patrolArt: string;
};

type WarPrisoner = { cat: Cat; clan: string; capturedMoon: number };

type RivalDevelopment={skills:Record<string,number>;aptitudes:Record<string,number>;beliefs:Record<string,number>;emotions:Record<string,number>;fertility:number;ambition:string;achieved?:boolean;memories:{moon:number;text:string}[];conditions:Record<string,number>;reputation:Record<string,number>;relations:Record<string,{like:number;trust:number;dislike:number;romance:number}>;conduct:unknown[]};
type RivalExtended={leadership?:{leader:string|null;policies:Record<string,string|number>;legacy:{moon:number;leader:string;trait:string;inherited:Record<string,number>}[];deputyAgreement:number|null};leaderRelations?:{clans:string[];leaders:string[];affinity:number}[];culture:Record<string,number>;politics:{stage:number;oppositionMoons:number;leader:string|null;approval:number|null;members:{id:string;approval:number;stance:string;faction?:string}[]};cases:{actor:string;victim:string;offense:string;severity:number;moon:number;remorse:string;status:string;punishment:string|null}[];territory:number;food:number;herbs:number;status:string;diplomacy:{clans:string[];score:number;war:boolean;alliance:boolean}[];connections:{aClan:string;bClan:string;a:string;b:string;like:number;trust:number;romance:number;rivalry:number}[];playerConnections:{cat:string;catName:string;rivalName:string;like:number;trust:number}[];gatherings:{moon:number;news:{clan:string;text:string}[]}[]};
type RivalCat = { generation?:number;development?:RivalDevelopment; id: string; name: string; moons: number; sex: string; trait: string; rank: string; state: string; parents: string[]; mate: string | null };
type OtherClan = {
  extended?:RivalExtended;
  roster?: RivalCat[];
  history?: {moon: number; population: number}[];
  recentEvents?: {moon: number; text: string;category?:string}[];
  name: string;
  relations: number;
  temperament: string;
  symbol: string;
  isEnemy: boolean;
};

export type {
  CatEdit,
  Cat,
  ClanInfo,
  PatrolAction,
  PatrolType,
  PatrolIntro,
  Pelt,
  Relationship,
  MediationConflict,
  Condition,
  Event,
  Toggles,
  Family,
  Name,
  OtherClan,
  WarPrisoner,
};
