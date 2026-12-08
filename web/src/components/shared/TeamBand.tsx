// The credit line above the site header: "Built by", the team's names each linked to their LinkedIn profile, and the
// university. Server-rendered by the root layout. Names come from ABOUT.team (lib/copy.ts), links and wording from
// TEAM_UI (lib/copy-ui.ts). Styles: styles/team.css.
import { Fragment } from "react";
import { ABOUT } from "@/lib/copy";
import { TEAM_UI } from "@/lib/copy-ui";

export function TeamBand() {
  const names = ABOUT.team;
  return (
    <div className="team-band" role="note" aria-label={TEAM_UI.aria} data-testid="team-band">
      <p className="team-band__inner">
        <span className="team-band__lead">{TEAM_UI.lead}</span>{" "}
        {names.map((name, i) => {
          const url = TEAM_UI.linkedin[name];
          const sep = i === 0 ? "" : i === names.length - 1 ? " and " : ", ";
          return (
            <Fragment key={name}>
              {sep}
              {url ? (
                <a className="team-band__name" href={url} target="_blank" rel="noopener noreferrer" title={TEAM_UI.linkTitle(name)}>
                  {name}
                </a>
              ) : (
                <span className="team-band__name">{name}</span>
              )}
            </Fragment>
          );
        })}
        <span className="team-band__sep" aria-hidden="true"> · </span>
        <span className="team-band__school">{TEAM_UI.university}</span>
      </p>
    </div>
  );
}
