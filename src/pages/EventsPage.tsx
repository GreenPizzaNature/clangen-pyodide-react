import { useEffect, useState } from "react";
import { clangenRunner } from "../python/clangenRunner";
import Checkbox from "../components/generic/Checkbox";
import BasePage from "../layout/BasePage";
import { useQuery } from "@tanstack/react-query";

import { formatText } from "../utils";

import "../styles/events-page.css";
import CatDisplay from "../components/CatDisplay";
import { Cat } from "../python/types";
import { Link } from "react-router";

const crumbs = [
  {
    url: "/",
    label: "Home",
  },
  {
    url: "/events",
    label: "Events",
  },
];

function EventsPage() {
  const eventsQuery = useQuery({
    queryKey: ["events"],
    queryFn: async () => clangenRunner.getEvents(),
  });

  const events = eventsQuery.data === undefined ? [] : eventsQuery.data;
  const [cats, setCats] = useState<Record<string, Cat>>({});
  const [search, setSearch] = useState("");

  const [showRelEvents, setShowRelEvents] = useState(false);
  const [showRegEvents, setShowRegEvents] = useState(true);

  useEffect(() => {
    clangenRunner
      .getCats()
      .then((c) => {
        const temp: Record<string, Cat> = {};
        for (const cat of c) {
          temp[cat.ID] = cat;
        }
        return temp;
      })
      .then((c) => setCats(c));
  }, []);

  useEffect(() => {
    document.title = "Events | ClanGen Simulator";
  }, []);

  const visibleEvents = events.filter(event => (event.types.includes("interaction") ? showRelEvents : showRegEvents) && event.text.toLowerCase().includes(search.trim().toLowerCase()));
  const regularEvents = visibleEvents.filter(
    (event) => !event.types.includes("interaction"),
  );

  let eventsDisplay;
  if (regularEvents !== undefined) {
    if (visibleEvents.length === 0) {
      eventsDisplay = (
        <li className="event-display">
          {eventsQuery.isPending ? "Loading events…" : eventsQuery.isError ? "Unable to load events. Please try again." : "No events match your filters."}
        </li>
      );
    } else {
      eventsDisplay = (
        <>
          {visibleEvents.map((event, i) => {
            if (!showRelEvents && event.types.includes("interaction")) {
              return;
            }
            if (!showRegEvents && !event.types.includes("interaction")) {
              return;
            }
            return (
              <li className="event-display" key={`${i}-${event.text}`}>
                <div className="event-display__text">
                  <small style={{ display: "block", opacity: 0.8, marginBottom: 4 }}>{event.types.includes("interaction") ? "Relationship" : "Clan event"}</small>
                  {formatText(event.text)}
                </div>
                {event.cats_involved.length > 0 && (
                  <div className="event-display__cats">
                    {[...new Set(event.cats_involved)].filter(ID => Boolean(ID) && Boolean(cats[ID])).map(
                      (
                        ID, // sometimes cat doesn't exist?
                      ) => (
                        <Link
                          tabIndex={0}
                          key={`${event.text}_${ID}`}
                          to={`/cats/${ID}`}
                        >
                          <CatDisplay
                            fuzzy={true}
                            w="35px"
                            h="35px"
                            cat={cats[ID]}
                          />
                        </Link>
                      ),
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </>
      );
    }
  }

  return (
    <BasePage crumbs={crumbs}>
      <h2>Moon events</h2>
      <label style={{ display: "block", marginBottom: 12 }}>Search events<br/><input type="search" value={search} onChange={e => setSearch(e.target.value)} placeholder="Search names or events" style={{ width: "100%", boxSizing: "border-box", fontSize: 16, padding: 10 }} /></label>
      <p aria-live="polite">{visibleEvents.length} of {events.length} events shown</p>
      <Checkbox
        label="Show regular events"
        checked={showRegEvents}
        onChange={() => setShowRegEvents(!showRegEvents)}
      />
      <Checkbox
        label="Show relationship events"
        checked={showRelEvents}
        onChange={() => setShowRelEvents(!showRelEvents)}
      />

      <ul className="row-list">{eventsDisplay}</ul>
    </BasePage>
  );
}

export default EventsPage;
