import MultiplayerPage from "./pages/MultiplayerPage";
import FamilyTreesPage from "./pages/FamilyTreesPage";
import ElitesPage from "./pages/ElitesPage";
import DeputyPage from "./pages/DeputyPage";
import DawnPage from "./pages/DawnPage";
import { BrowserRouter, Route, Routes } from "react-router";
import SkillsPage from "./pages/SkillsPage";
import JusticePage from "./pages/JusticePage";
import OrganizationPage from "./pages/OrganizationPage";
import TrainingPage from "./pages/TrainingPage";
import OtherClansPage from "./pages/OtherClansPage";
import HomePage from "./pages/HomePage";
import NewClanPage from "./pages/NewClanPage";
import EventsPage from "./pages/EventsPage";
import PatrolsPage from "./pages/PatrolsPage";
import MediationPage from "./pages/MediationPage";
import CatsPage from "./pages/CatsPage";
import CatEditPage from "./pages/cats/CatEditPage";
import CatProfilePage from "./pages/cats/CatProfilePage";
import CatDangerousEditPage from "./pages/cats/CatDangerousEditPage";
import RelationshipsPage from "./pages/cats/RelationshipsPage";
import ConditionsPage from "./pages/cats/ConditionsPage";
import SettingsPage from "./pages/SettingsPage";
import ErrorNotFoundPage from "./pages/ErrorNotFoundPage";
import NextMoonPage from "./pages/NextMoonPage";
import SignUpPage from "./pages/SignUpPage";
import AllegiancesPage from "./pages/AllegiancesPage";
import WarriorsDenPage from "./pages/dens/WarriorsDenPage";
import LeadersDenPage from "./pages/dens/LeadersDenPage";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
const queryClient = new QueryClient();

function App() {
  return (
    <>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <Routes>
            <Route path="/multiplayer" element={<MultiplayerPage />} />
            <Route path="/dawn" element={<DawnPage />} />
            <Route path="/" element={<HomePage />} />
            <Route path="/new-clan" element={<NewClanPage />} />
            <Route path="/moonskip" element={<NextMoonPage />} />
            <Route path="/events" element={<EventsPage />} />
            <Route path="/elites" element={<ElitesPage />} />
            <Route path="/deputy" element={<DeputyPage />} />
            <Route path="/patrols" element={<PatrolsPage />} />
            <Route path="/training" element={<TrainingPage />} />
            <Route path="/mediate" element={<MediationPage />} />
            <Route path="/other-clans" element={<OtherClansPage />} />
            <Route path="/skills" element={<SkillsPage />} />
            <Route path="/justice" element={<JusticePage key="justice" view="justice"/>}/>
            <Route path="/politics" element={<JusticePage key="politics" view="politics"/>}/>
            <Route path="/code" element={<JusticePage key="code" view="code"/>}/>
            <Route path="/nursery" element={<OrganizationPage key="nursery" view="nursery" />} />
            <Route path="/medicine" element={<OrganizationPage key="medicine" view="medicine" />} />
            <Route path="/history" element={<OrganizationPage key="history" view="history" />} />
            <Route path="/statistics" element={<OrganizationPage key="statistics" view="statistics" />} />
            <Route path="/family-trees" element={<FamilyTreesPage />} />
            <Route path="/cats" element={<CatsPage />} />
            <Route path="/cats/:id" element={<CatProfilePage />} />
            <Route path="/cats/:id/edit" element={<CatEditPage />} />
            <Route
              path="/cats/:id/edit/dangerous"
              element={<CatDangerousEditPage />}
            />
            <Route
              path="/cats/:id/relationships"
              element={<RelationshipsPage />}
            />
            <Route path="/cats/:id/conditions" element={<ConditionsPage />} />
            <Route path="/dens/warriors-den" element={<WarriorsDenPage />} />
            <Route path="/dens/leaders-den" element={<LeadersDenPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/signup" element={<SignUpPage />} />
            <Route path="/allegiances" element={<AllegiancesPage />} />
            <Route path="*" element={<ErrorNotFoundPage />} />
          </Routes>
        </BrowserRouter>
      </QueryClientProvider>
    </>
  );
}

export default App;
