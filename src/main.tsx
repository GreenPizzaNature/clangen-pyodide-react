import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

// general fonts
// @ts-expect-error - fonts are missing type declarations
import "@fontsource-variable/outfit";
// @ts-expect-error - fonts are missing type declarations
import "@fontsource/bubblegum-sans";

// fonts for allegiances page
// @ts-expect-error - fonts are missing type declarations
import "@fontsource/balthazar";
// @ts-expect-error - fonts are missing type declarations
import "@fontsource-variable/eb-garamond";
// @ts-expect-error - fonts are missing type declarations
import "@fontsource/amatic-sc";

import "./styles/misc.css";
import "./styles/themes.css";
import "./styles/base.css";

const root = createRoot(document.getElementById("root")!);
root.render(<main style={{maxWidth:480,margin:"15vh auto",padding:24,textAlign:"center"}}><h2>Loading your Clan…</h2><p>Preparing the game and checking your local save. Large Clans may take a little longer.</p><p role="status">Please keep this tab open.</p></main>);
import("./App.tsx").then(({default:App}) => {
  root.render(<StrictMode><App /></StrictMode>);
}).catch(error => {
  console.error(error);
  root.render(<main style={{maxWidth:480,margin:"15vh auto",padding:24}}><h2>Could not load your Clan</h2><p>Try reopening the game. Do not clear your browser data, as it contains your saves.</p><button onClick={()=>window.location.reload()}>Retry loading</button></main>);
});
