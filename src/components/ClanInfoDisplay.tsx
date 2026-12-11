import {tr,language} from "../language";
import useClanInfo from "../hooks/useClanInfo";
import Pluralize from "./generic/Pluralize";

function ClanInfoDisplay() {
  const query = useClanInfo();

  const clanInfo = query.data;

  if (query.status === "error") {
    console.error(query.error.message);
  }

  return (
    <div id="clan-info">
      <>
        <div className="clan-name">{clanInfo?.name}</div>
        <div className="clan-moons">
          {clanInfo?.age} {language()==="ko"?"달":<Pluralize num={clanInfo?.age}>moon</Pluralize>}
        </div>
        <div className="clan-season">{tr("Season:")} {tr(clanInfo?.season??"")}</div>
        <div className="clan-gamemode">{tr("Game Mode:")} {tr(clanInfo?.gameMode??"")}</div>
      </>
    </div>
  );
}

export default ClanInfoDisplay;
