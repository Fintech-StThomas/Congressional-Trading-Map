// The credit line above the site header: "Built by" and the team's names, linked to /about. Server-rendered by the
// root layout. Names come from ABOUT.team (lib/copy.ts), wording from TEAM_UI (lib/copy-ui.ts). Styles: styles/team.css.
import Link from "next/link";
import { ABOUT } from "@/lib/copy";
import { TEAM_UI } from "@/lib/copy-ui";
import { andList } from "@/lib/format";

export function TeamBand() {
  return (
    <div className="team-band" role="note" aria-label={TEAM_UI.aria} data-testid="team-band">
      <p className="team-band__inner">
        <span className="team-band__lead">{TEAM_UI.lead}</span>{" "}
        <Link href="/about" className="team-band__names" title={TEAM_UI.linkTitle}>
          {andList([...ABOUT.team])}
        </Link>
      </p>
    </div>
  );
}
