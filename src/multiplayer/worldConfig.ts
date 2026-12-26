export type WorldMode = "normal" | "generations";
export interface WorldConfig {
  name: string;
  mode: WorldMode;
  totalClans: number;
  humanPlayers: 2;
  advancement: "all-ready";
  romance: boolean;
  migration: boolean;
  warfare: boolean;
}
export const defaultWorldConfig: WorldConfig = {
  name: "", mode: "generations", totalClans: 2, humanPlayers: 2,
  advancement: "all-ready", romance: true, migration: true, warfare: true,
};
export function validateWorldConfig(input: WorldConfig): WorldConfig {
  const name = input.name.trim();
  if (!name || name.length > 80) throw new Error("World name must contain 1–80 characters.");
  if (!Number.isInteger(input.totalClans) || input.totalClans < 2 || input.totalClans > 6)
    throw new Error("Choose between two and six Clans.");
  if (input.mode !== "normal" && input.mode !== "generations") throw new Error("Invalid game mode.");
  if (input.humanPlayers !== 2 || input.advancement !== "all-ready") throw new Error("Invalid player configuration.");
  for (const flag of [input.romance,input.migration,input.warfare]) if (typeof flag !== "boolean") throw new Error("Invalid world setting.");
  return {...input,name};
}
export function npcClanCount(config: WorldConfig): number {
  return validateWorldConfig(config).totalClans - 2;
}
