// /about: who builds Paper Trail, how it is paid for, the licence, and what it keeps about visitors.
import type { Metadata } from "next";
import Link from "next/link";
import { ABOUT, SITE } from "@/lib/copy";
import { TEAM_UI } from "@/lib/copy-ui";
import { CorrectionLink } from "@/components/shared/CorrectionLink";
import { SUPPORT } from "@/lib/copy-support";
import { SUPPORT_URL } from "@/lib/domain/support";

export const metadata: Metadata = {
  title: "About",
  description: "Who builds Paper Trail, how it is paid for, the licence, and what the site keeps about visitors.",
};

export default function AboutPage() {
  return (
    <div className="page page--read">
      <h1>About {SITE.name}</h1>
      <p>{SITE.description}</p>
      <p>{SITE.disclaimer}</p>

      <section className="section" aria-labelledby="team-h">
        <h2 id="team-h">Who builds it</h2>
        <p>{ABOUT.origin}</p>
        <ul>
          {ABOUT.team.map((name) => {
            const url = TEAM_UI.linkedin[name];
            return (
              <li key={name}>
                {url ? (
                  <a href={url} target="_blank" rel="noopener noreferrer" title={TEAM_UI.linkTitle(name)}>
                    {name}
                  </a>
                ) : (
                  name
                )}
                {url ? <span className="sub"> · {TEAM_UI.linkedinLabel}</span> : null}
              </li>
            );
          })}
        </ul>
      </section>

      <section className="section" aria-labelledby="funding-h">
        <h2 id="funding-h">Funding and independence</h2>
        <p>{SUPPORT_URL ? SUPPORT.fundingOpen : ABOUT.funding}</p>
        <p>{ABOUT.independence}</p>
      </section>

      <section className="section" aria-labelledby="open-h">
        <h2 id="open-h">Open source</h2>
        <p>{ABOUT.openSource}</p>
        <p>
          <a href={ABOUT.repoUrl} rel="noopener noreferrer">
            Read the code on GitHub
          </a>
          {" · "}
          <Link href="/method">Sources and method</Link>
        </p>
      </section>

      <section className="section" aria-labelledby="visitors-h">
        <h2 id="visitors-h">What the site keeps about you</h2>
        <p>{ABOUT.visitors}</p>
      </section>

      <section className="section" aria-labelledby="wrong-h">
        <h2 id="wrong-h">Found something wrong?</h2>
        <p>
          Reports are public and every one is read. Members of Congress and their offices can use the same route to reply.
        </p>
        <p>
          <CorrectionLink />
        </p>
      </section>
      {SUPPORT_URL && (
        <p className="about-foot">
          <Link href="/about/costs">{SUPPORT.footLink}</Link>
        </p>
      )}
    </div>
  );
}
