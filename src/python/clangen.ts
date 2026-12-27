import { loadPyodide, PyodideInterface } from "pyodide";
import localforage from "localforage";

import type {
  CatEdit,
  Cat,
  ClanInfo,
  PatrolAction,
  PatrolType,
  PatrolIntro,
  Relationship,
  MediationConflict,
  Condition,
  Event,
  Family,
  Name,
  OtherClan,
  WarPrisoner,
} from "./types";

import clangenApiUrl from "./clangen_api.py?url";
import type {OrganizationData} from "./organizationTypes";
import type {TrainingRow,TrainingHistory} from "./trainingTypes";

class Clangen {
  private _pyodide?: PyodideInterface;
  private _clangenApi: any;
  private _loaded;
  private _loading?: Promise<void>;
  private _saveQueue: Promise<void> = Promise.resolve();

  private async _backupDiskSave() {
    if (this.isolated) return;
    if (!this._pyodide!.FS.analyzePath("/mnt/saves").exists) return;
    this._pyodide!.runPython(`import shutil\nshutil.make_archive("/autosave_snapshot", "zip", "/mnt/saves")`);
    const bytes = this._pyodide!.FS.readFile("/autosave_snapshot.zip");
    this._pyodide!.FS.unlink("/autosave_snapshot.zip");
    const previous = await localforage.getItem("clanAutosaveLatest");
    if (previous) await localforage.setItem("clanAutosavePrevious", previous);
    await localforage.setItem("clanAutosaveLatest", { timestamp: Date.now(), bytes });
  }

  constructor(private readonly isolated = false) {
    this._loaded = false;
  }

  private async _syncFS(populate: boolean) {
    if (this.isolated) return;
    return new Promise<void>((resolve, reject) => {
      this._pyodide!.FS.syncfs(populate, (err: Error) => {
        if (err) reject(err);
        else resolve();
      });
    });
  }

  public async loadClangen(): Promise<void> {
    if (this._loaded) return;
    if (!this._loading) this._loading = this._initialize();
    return this._loading;
  }

  private async _initialize(): Promise<void> {

    this._pyodide = await loadPyodide();

    // update this whenever RESOURCES change bc it caches them for better init speed
    const VERSION = "0.12.2";
    const mountDir = "/mnt";
    this._pyodide.FS.mkdirTree(mountDir);
    if (!this.isolated) this._pyodide.FS.mount(this._pyodide.FS.filesystems.IDBFS, {}, mountDir);

    const storedVersion = this.isolated ? null : await localforage.getItem("resourcesLoaded");
    if (storedVersion !== VERSION) {
      // make sure to load saves first so they don't get wiped when syncing back
      await this._syncFS(true);

      console.log("Delete existing resources...");
      this._pyodide.runPython(`
      import shutil
      shutil.rmtree("/mnt/sprites", True)
      shutil.rmtree("/mnt/resources", True)
      `);

      console.log("Loading resources...");
      const zipResources = await fetch("/res.zip");
      if (!zipResources.ok) throw new Error("Game resources could not be downloaded.");
      const binaryResources = await zipResources.arrayBuffer();
      this._pyodide.unpackArchive(binaryResources, "zip", {
        extractDir: "/mnt",
      });

      await this._syncFS(false);
      if (!this.isolated) await localforage.setItem("resourcesLoaded", VERSION);
    } else {
      console.log("Loading existing resources...");
      await this._syncFS(true);
    }

    // Preserve the on-disk save before running any updated game code.
    try { await this._backupDiskSave(); } catch (err) { console.warn("Optional startup backup failed", err); }

    // install "clangen-lite"
    await this._pyodide.loadPackage("/clangen_lite-0.0.1-py2.py3-none-any.whl");
    await this._pyodide.runPythonAsync(`
      from pyodide.http import pyfetch
      response = await pyfetch("${clangenApiUrl}")
      with open("clangen_api.py", "wb") as f:
          f.write(await response.bytes())
      `);
    this._clangenApi = this._pyodide.pyimport("clangen_api");

    // load clan
    try {
      // reload because this can get called twice in rare circumstances
      this._clangenApi.reload_clan();
      this._loaded = true;
    } catch (err) {
      console.error(err);
      throw err;
    }
  }

  public async reloadClan() {
    this._clangenApi.reload_clan();
  }

  /**
   * Saves the game.
   */
  public async saveGame(): Promise<void> {
    const job = this._saveQueue.catch(() => {}).then(async () => {
      this._clangenApi.save_game();
      await this._syncFS(false);
      try { await this._backupDiskSave(); } catch (err) { console.warn("Save synced, optional backup failed", err); }
    });
    this._saveQueue = job;
    await job;
  }

  /**
   * Initializes starter cats used in Clan creation.
   *
   * These get added to the cat list, so you should run `refreshCats()`
   * at some point after calling this if you don't run `createClan()`.
   */
  public async initializeStarterCats(): Promise<Cat[]> {
    return this._clangenApi.initialize_starting_cats();
  }

  public async createClan(
    clanName: string,
    leader: string,
    deputy: string,
    medCat: string,
    biome: string,
    camp: string,
    gameMode: string,
    members: string[],
    season: string,
  ): Promise<void> {
    this._clangenApi.create_clan(
      clanName,
      leader,
      deputy,
      medCat,
      biome,
      camp,
      gameMode,
      members,
      season,
    );
    await this.saveGame();
  }

  /**
   * Gets Cat from ID.
   */
  public async getCat(id: string): Promise<Cat> {
    return this._clangenApi.get_cat(id);
  }

  /**
   * Geta random name for cat with ID.
   */
  public async getRandomCatName(id: string): Promise<Name> {
    return this._clangenApi.get_random_cat_name(id);
  }

  /**
   * Edits cat with ID according to CatEdit object.
   * Also saves the game.
   */
  public async editCat(id: string, edit: CatEdit): Promise<void> {
    this._clangenApi.edit_cat(id, edit);
    await this.saveGame();
  }

  /**
   * Gets notes for cat with ID.
   */
  public async getCatNotes(id: string): Promise<string | undefined> {
    return this._clangenApi.get_cat_notes(id);
  }

  /**
   * Destroys accessory belonging to cat with specified ID.
   * Also saves the game.
   */
  public async destroyAccessory(id: string): Promise<void> {
    this._clangenApi.destroy_accessory(id);
    await this.saveGame();
  }

  /**
   * Exiles cat with specified ID.
   * Also saves the game.
   */
  public async exileCat(id: string): Promise<void> {
    this._clangenApi.exile_cat(id);
    await this.saveGame();
  }

  /**
   * Kills cat with specified ID.
   * Also saves the game.
   */
  public async killCat(
    id: string,
    history: string,
    takeNineLives?: boolean,
  ): Promise<void> {
    this._clangenApi.kill_cat(id, history, takeNineLives);
    await this.saveGame();
  }

  /**
   * Gets every cat in the save.
   */
  public async decideRecruitment(id: string, accept: boolean): Promise<void> {
    this._clangenApi.decide_recruitment(id, accept);
    await this.saveGame();
  }

  public async getJustice():Promise<import('./justiceTypes').JusticeData>{return this._clangenApi.get_justice();}
  public async setJusticeMode(mode:string):Promise<void>{this._clangenApi.set_justice_mode(mode);await this.saveGame();}
  public async decideJustice(id:string,decision:string):Promise<void>{this._clangenApi.decide_justice(id,decision);await this.saveGame();}
  public async setQuarantine(id:string,enabled:boolean):Promise<void>{this._clangenApi.set_quarantine(id,enabled);await this.saveGame();}
  public async getOrganization():Promise<OrganizationData>{return this._clangenApi.get_organization();}
  public async getFavorites():Promise<string[]>{return Array.from(this._clangenApi.get_favorites());}
  public async toggleFavorite(id:string):Promise<boolean>{const value=this._clangenApi.toggle_favorite(id);await this.saveGame();return value;}
  public async getCats(): Promise<Cat[]> {
    return this._clangenApi.get_cats();
  }

  /**
   * Gets leader ceremony.
   */
  public async getLeaderCeremony(): Promise<string | undefined> {
    return this._clangenApi.get_leader_ceremony();
  }

  /**
   * Gets potential mates for cat of specified ID.
   *
   * WARNING: This includes CURRENT MATES of the selected cat.
   */
  public async getPotentialMates(id: string): Promise<Cat[]> {
    return this._clangenApi.get_potential_mates(id);
  }

  /**
   * Gets potential adoptive parents for cat of specified ID.
   */
  public async getPotentialAdoptiveParents(id: string): Promise<Cat[]> {
    return this._clangenApi.get_potentional_adoptive_parents(id);
  }

  /**
   * Gets cats who can patrol this moon.
   */
  public async getMentorship():Promise<{id:string;name:string;role:string;skill:number;eligible:boolean;blocked:boolean;sessions:number;successful:number;reassigned:number;graduates:number;history:{moon:number;text:string}[]}[]>{return this._clangenApi.get_mentorship();}
  public async assignTrainingMentor(id:string,mentor:string):Promise<string>{const r=this._clangenApi.assign_training_mentor(id,mentor);await this.saveGame();return r;}
  public async setMentorBlacklist(id:string,blocked:boolean):Promise<string>{const r=this._clangenApi.set_mentor_blacklist(id,blocked);await this.saveGame();return r;}
  public async getTraining(): Promise<{rows:TrainingRow[];history:TrainingHistory[]}> {
    return this._clangenApi.get_training();
  }
  public async trainApprentice(id:string,lesson:string):Promise<string>{
    try{const result=this._clangenApi.train_apprentice(id,lesson);await this.saveGame();return result;}catch(e){console.error(e);throw Error("Training unavailable. Refresh and check the pair.");}
  }
  public async trainAllApprentices():Promise<string[]>{
    try{const result=this._clangenApi.train_all_apprentices();await this.saveGame();return Array.from(result);}catch(e){console.error(e);throw Error("Training could not finish. Refresh to check progress.");}
  }
  public async assessApprentice(id:string):Promise<string>{
    try{const result=this._clangenApi.assess_apprentice(id);await this.saveGame();return result;}catch(e){console.error(e);throw Error("Assessment unavailable. Refresh and check requirements.");}
  }
  public async cancelPendingPatrols():Promise<void>{this._clangenApi.cancel_pending_patrols();}
  public async getPatrollableCats(): Promise<Cat[]> {
    return this._clangenApi.get_patrollable_cats();
  }

  /*
   * Gets cats who were mediated together this moon.
   */
  public async getMediatedPairs(): Promise<[string, string][]> {
    return this._clangenApi.get_mediated_pairs();
  }

  /**
   * Gets cats who can mediate this moon.
   */
  public async getMediatorWorkloads():Promise<{id:string;used:number;capacity:number;burnout:number;rest:boolean;available:boolean;history:{moon:number;text:string;cost:number}[]}[]> {
    return this._clangenApi.get_mediator_workloads();
  }
  public async getMediatorAuto():Promise<boolean> {return this._clangenApi.get_mediator_auto();}
  public async setMediatorAuto(enabled:boolean) {this._clangenApi.set_mediator_auto(enabled);await this.saveGame();}
  public async setMediatorRest(id:string,rest:boolean) {this._clangenApi.set_mediator_rest(id,rest);await this.saveGame();}
  public async getFamilyCases():Promise<{id:string;members:string[];focus:string;moon:number;lastSession:number;sessions:number;progress:number;status:string;requested:boolean;history:{moon:number;text:string;participants:{id:string;engaged:boolean}[]}[]}[]> {
    return this._clangenApi.get_family_cases();
  }
  public async familySession(mid:string,members:string[],focus:string):Promise<string> {
    const result=this._clangenApi.family_session(mid,members,focus);
    await this.saveGame();
    return result;
  }
  public async therapySession(mediator:string,patient:string,index:number,focus:string):Promise<string> {
    const result=this._clangenApi.therapy_session(mediator,patient,index,focus);
    await this.saveGame();
    return result;
  }
  public async setMediatorSpecialty(id:string,specialty:string):Promise<string> {
    const result=this._clangenApi.set_mediator_specialty(id,specialty);
    await this.saveGame();
    return result;
  }
  public async getMediationConflicts(): Promise<MediationConflict[]> {
    return this._clangenApi.get_mediation_conflicts();
  }

  public async getPossibleMediators(): Promise<Cat[]> {
    return this._clangenApi.get_possible_mediators();
  }

  /**
   * Gets cats who can be mediated this moon.
   */
  public async getPossibleMediated(): Promise<Cat[]> {
    return this._clangenApi.get_possible_mediated();
  }

  /**
   * Gets possible mentors for a cat with specified apprentice role.
   */
  public async getPotentialMentors(apprenticeRole: string): Promise<Cat[]> {
    return this._clangenApi.get_potential_mentors(apprenticeRole);
  }

  /**
   * Gets relationships for cat with specified ID.
   */
  public async getRelationships(id: string): Promise<Relationship[]> {
    return this._clangenApi.get_relationships(id);
  }

  /**
   * Gets conditions for cat with specified ID.
   */
  public async getConditions(id: string): Promise<Condition[]> {
    return this._clangenApi.get_conditions(id);
  }

  /**
   * Gets family for cat with specified ID.
   */
  public async getFamily(id: string): Promise<Family> {
    return this._clangenApi.get_family(id);
  }

  /**
   * Gets "next" and "previous" cats
   */
  public async getPrevAndNextCats(
    currentCatId: string,
  ): Promise<[string, string]> {
    const prevNext = this._clangenApi.get_prev_and_next_cats(currentCatId);
    return [prevNext[0], prevNext[1]];
  }

  /**
   * Skips one moon. Also saves the game.
   */
  public async dawnSkip(days:number):Promise<void>{this._clangenApi.dawn_skip(days);await this.saveGame();}
  public async moonskip(): Promise<void> {
    this._clangenApi.moonskip();
    await this.saveGame();
  }

  /**
   * Gets this moon's events.
   */
  public async getStoryJournal():Promise<{legacy?:{started:number;achievements:Record<string,{title:string;description:string;moon:number}>;records:Record<string,{title:string;value:number;moon:number;cat:string|null;name:string|null}>};events:(Event&{moon:number;day:number|null})[];arcs:{id:string;title:string;cats:string[];start:number;status:string;chapters:{moon:number;text:string}[]}[]}>{return this._clangenApi.get_story_journal();}
  public async getEvents(): Promise<Event[]> {
    return this._clangenApi.get_events();
  }

  /**
   * Starts a patrol. There can only be one patrol at a time.
   */
  public async startPatrol(
    patrolMembers: string[],
    patrolType: PatrolType,
    destination?: string,
  ): Promise<PatrolIntro> {
    try {
      return this._clangenApi.start_patrol(patrolMembers, patrolType, destination ?? null);
    } catch (exception: any) {
      // have to throw again because the pyodide errors don't work with comlink
      if (exception.type === "CatCantWork") {
        throw Error("A selected cat can't patrol this moon!");
      } else if (exception.type === "KeyError") {
        throw Error("A selected cat doesn't seem to exist!");
      }
      console.error(exception);
      const detail = String(exception?.message || exception).trim();
      throw Error(detail.split("\n").filter(Boolean).pop() || "Patrol setup failed.");
    }
  }

  /**
   * Finishes a patrol. There can only be one patrol at a time.
   * Also saves the game.
   *
   * Returns [outcome text, results text].
   */
  public async finishPatrol(
    uuid: string,
    action: PatrolAction,
  ): Promise<[string, string, string | undefined]> {
    try {
      // outcome text, results text
      const p = this._clangenApi.finish_patrol(uuid, action);
      await this.saveGame();
      // for some reason it doesn't work with comlink unless you do this
      return [String(p[0] ?? ""), String(p[1] ?? ""), p[2] == null ? undefined : String(p[2])];
    } catch (exception: any) {
      // have to throw again because the pyodide errors don't work with comlink
      if (exception.type === "KeyError") {
        throw Error("This patrol has already ended!");
      } else if(exception.type==="CatCantWork") {
        throw Error("A participant is no longer eligible for this patrol.");
      }
      console.error(exception);
      throw Error("Unknown");
    }
  }

  /**
   * Completes a mediation between specified cats by specified mediator.
   * Also saves the game.
   */
  public async mediate(
    mediator: string,
    mediated1: string,
    mediated2: string,
    sabotage = false,
    allowRomantic = false,
  ): Promise<string> {
    try {
      const s = this._clangenApi.mediate(
        mediator,
        mediated1,
        mediated2,
        sabotage,
        allowRomantic,
      );
      await this.saveGame();
      return s;
    } catch (exception: any) {
      if (exception.type === "PairAlreadyMediatedError") {
        throw Error("This pair has already been mediated!");
      } else if (exception.type === "CatCantWork") {
        throw Error("This mediator can't currently work!");
      }
      console.error(exception);
      throw Error("Unknown");
    }
  }

  /**
   * Exports Clan to a binary array that can be imported by `importClan()`.
   */
  public async exportClan(): Promise<ArrayBuffer> {
    return this._clangenApi.export_clan();
  }

  /**
   * Imports binary array of a Clan exported by `exportClan()`.
   */
  public async importClan(saveFile: ArrayBuffer) {
    this._clangenApi.erase_clan();
    this._pyodide!.unpackArchive(saveFile, "zip", {
      extractDir: "/mnt/saves",
    });
    await this._syncFS(false);
  }

  /**
   * Gets random Clan name.
   */
  public async getRandomClanName(): Promise<string> {
    return this._clangenApi.get_random_clan_name();
  }

  /**
   * Gets info about Clan.
   */
  public async getClanInfo(): Promise<ClanInfo | null> {
    const clanInfo = this._clangenApi.get_clan_info();
    if (clanInfo) {
      return clanInfo;
    } else {
      // have to return null or tanstack complains
      return null;
    }
  }

  /**
   * Gets data about other Clans.
   */
  public async getWarPrisoners(): Promise<WarPrisoner[]> {
    return this._clangenApi.get_war_prisoners();
  }

  public async decidePrisoner(id: string, action: "release" | "negotiate" | "offer"): Promise<void> {
    this._clangenApi.decide_prisoner(id, action);
    await this.saveGame();
  }

  public async getOtherClans(): Promise<OtherClan[]> {
    return this._clangenApi.get_other_clans();
  }

  /**
   * Gets the Clan's current focus.
   */
  public async getFocus(): Promise<string> {
    return this._clangenApi.get_focus();
  }

  /**
   * Gets Clans being currently targetted by this Clan's focus.
   */
  public getTargettedClans(): Promise<string[]> {
    return this._clangenApi.get_targetted_clans();
  }

  /**
   * Gets possible focuses for this Clan.
   */
  public async getPossibleFocuses(): Promise<string[]> {
    return this._clangenApi.get_possible_focuses();
  }

  /**
   * Sets focus. otherClans is the other Clans involved, if
   * the focus is an interaction with other Clans.
   */
  public async setFocus(focus: string, otherClans?: string[]) {
    this._clangenApi.set_focus(focus, otherClans);
    await this.saveGame();
  }

  /**
   * Gets how many moons until the focus can be changed.
   * 0 when focus can be changed.
   */
  public async nextFocusChange(): Promise<number> {
    return this._clangenApi.next_focus_change();
  }

  /**
   * Schedules an interaction with an outsider.
   */
  public async scheduleOutsiderInteraction(
    cat_id: string,
    interaction_type: "search" | "invite" | "drive" | "hunt",
  ) {
    this._clangenApi.schedule_outsider_interaction(cat_id, interaction_type);
    await this.saveGame();
  }

  /**
   * Schedules an interaction with another Clan.
   */
  public async scheduleOtherClanInteraction(
    other_clan_name: string,
    interaction_type: "offend" | "praise",
  ) {
    this._clangenApi.schedule_other_clan_interaction(
      other_clan_name,
      interaction_type,
    );
    await this.saveGame();
  }

  /**
   * Removes cats that "don't exist".
   */
  public async refreshCats() {
    this._clangenApi.refresh_cats();
  }

  /**
   * Gets current game settings.
   */
  public async getAutonomyRequests():Promise<{id:string;cat:string;name:string;kind:string;reason:string;created:number;status:string}[]>{return this._clangenApi.get_autonomy_requests();}
  public async resolveAutonomyRequest(id:string,decision:string){this._clangenApi.resolve_autonomy_request(id,decision);await this.saveGame();}
  public async getElites():Promise<{enabled:boolean;officersReady:boolean;members:Record<string,string>;candidates:{id:string;name:string;skill:string;level:number;available:boolean;assessment?:{passed:boolean;leader:boolean;deputy:boolean;moon:number}}[];history:{moon:number;text:string}[];missionReady:boolean;missions:{id:string;name:string;risk:number}[]}>{return this._clangenApi.get_elites();}
  public async eliteAction(action:string,id:string){this._clangenApi.elite_action(action,id);await this.saveGame();}
  public async eliteMission(kind:string,ids:string[]){this._clangenApi.elite_mission(kind,ids);await this.saveGame();}
  public async getSettings(): Promise<Record<string, boolean>> {
    return this._clangenApi.get_settings();
  }

  /**
   * Sets new game settings.
   */
  public async setSettings(settings: Record<string, boolean>) {
    this._clangenApi.set_settings(settings);
    await this.saveGame();
  }
}

export default Clangen;
