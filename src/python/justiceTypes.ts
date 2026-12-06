import type {CatRef} from "./organizationTypes";
export type JusticeCase={id:string;actor:string;actorName:string;victim:string|null;victimName:string|null;offense:string;severity:number;moon:number;visibility:string;witnesses:string[];guilty:boolean;remorse:string;status:string;evidence:number;punishment:string|null;until:number|null;reformed:boolean;previousSentences?:{punishment:string|null;status:string;reviewMoon:number}[];options?:string[]};
export type Conduct={beliefs:Record<string,number>;cases:JusticeCase[]};
export type JusticeData={mode:string;cases:JusticeCase[];code:{offense:string;severity:number}[];politics:{leader:CatRef|null;approval:number|null;stage:number;oppositionMoons:number;members:{cat:CatRef;approval:number;stance:string;influence:number}[]}};
