<!-- Plan for taking Paper Trail to a public audience: identity, funding, credibility, coverage, distribution. -->
# Growth plan: from class project to public product

Drafted 2026-12-06 from two brainstorms in a chat session (2026-12-05), reviewed against `STATUS.md`,
`docs/PRODUCT-PLAN.md`, `docs/SOURCE-EXPANSION.md` and checks run on 2026-12-06. This plan adds an audience and a
funding track to `PRODUCT-PLAN.md`; it does not replace that plan's order (release reliability → citations →
analysis → investigation views → distribution and sources). It reopens no settled decision.

**Owner gate.** Every item marked **owner** waits for the owner or the team. So does anything else, marked or not, that
spends money, contacts a person or an organisation (applications, outreach, posts, messages), creates an account,
accepts terms, changes a scheduled job or deployment settings, or publishes or deploys. This plan authorises none of
those; it lists them so the owner can decide.

## 1. Review of the brainstorms

| Idea | Verdict | Why |
|---|---|---|
| Sell an API, a paid tier, ads | **Dropped** | 5 U.S.C. 13107(c) and 52 U.S.C. 30111(a)(4); settled "free, no ads" |
| Donate button next to a trade or a post | **Changed** | Settled: no donation prompts on data pages. A site footer also appears on data pages, so even a footer Support link needs the owner's reading of that decision; counsel should say whether 13107(c)'s solicitation bar reaches it |
| Rebuild House trades from Clerk files to be fresher | **Changed** | Measured: the dataset holds all 7,762 PTRs in the Clerk's 2014 to 2026 indexes, up to the same day. Use the Clerk as an independent check instead (`docs/house-clerk-direct.md`) |
| Attribute Clerk filings by district and date | **Dropped** | Gives the wrong member for Manning's and McCormick's 2025 PTRs (DocIDs in `docs/house-clerk-direct.md`); names are never a matching method |
| Ingest Senate eFD | **Blocked** | Terms-gated site; owner and counsel decision (`SOURCE-EXPANSION.md` 3.1) |
| Federal judges (CourtListener), executive branch (OGE 278) | **Kept, gated** | Assets are named in text with no ticker; a tie needs a reviewed crosswalk, like `org_overrides.csv`. New entity kinds need a contract change |
| Vercel Pro for cost | **Reframed** | Pro already ended 2026-11-26 (STATUS). The real costs are the R2 release archive (about 86 GB a year unthinned) and the r2.dev rate limit |
| Vercel open-source sponsorship, Cloudflare Project Galileo | **Kept, unverified** | Programs recalled, not checked this session; check eligibility before applying |
| New name or custom domain | **Kept, owner** | The team reports several class projects named "Paper Trail" at the December 2026 presentations (team's account; not otherwise sourced) |
| Homepage built on our standards | **Kept** | Exact-key ties, chance baselines, citable releases, validation counts are already true and unusual |
| Saved boards, embeds, feeds, exports | **Already planned** | `PRODUCT-PLAN.md` R3.2 and R4.1 |

## 2. Tracks

### A. Identity (owner)

1. Choose: keep "Paper Trail" with a distinctive domain, or rename. Shortlist from the brainstorm: Red Thread (matches
   the board and "red means a tie"), As Filed, Matter of Record. Before choosing, check domain, GitHub, USPTO and
   social handles.
2. Buy the domain (spends money); point Vercel at it (deployment settings); put R2 behind a custom domain at the same time (already an optimisation in
   STATUS: r2.dev answered 429 on 2026-11-16).
3. A rename touches `README.md`, site metadata, the pitch material and the repository name; do it in one pull request.

### B. Funding (owner, every item)

1. Know the bill first: measure the R2 archive after retention is decided (`docs/RELEASE-OPERATIONS.md`). Whether
   storage is the main R2 cost (egress pricing) was not checked this session.
2. **Owner:** apply for in-kind hosting programmes (Cloudflare Project Galileo; Vercel's open-source programme) after
   checking current eligibility. An application is contact and may create an account.
3. **Owner:** GitHub Sponsors on the repository (creates an account; no prompt on the site).
4. **Owner:** if readers are asked at all, one link to a `/support` page that states costs, who pays, and that money
   never buys coverage or changes data (see the donate row above on footers and 13107(c)). Open Collective through a
   fiscal sponsor is one way to show expenses openly; its terms were not checked.
5. **Owner:** grants once there is a domain and one story that cites the site: journalism and civic-tech funders, and
   the university. The pitch material in `docs/pitch/` is most of an application.

### C. Credibility: what makes this project different (no owner gate unless noted)

1. **Clerk index check** (started, report only): every PTR the Clerk lists is in the build, by DocID. Next: define a
   `meta.json` report line in the data dictionary; then (**owner**) run it in the daily job, a scheduled-job change, and
   show it on `/status` (wording, and report-only versus blocking).
2. **Homepage claims**, each linked to its proof: every red line names both ends in a filed record; every flag is
   compared against chance; every figure has a permanent, citable link; N checks passed on this release. Copy goes
   through the wording rules; layout through the `impeccable` skill.
3. Finish the open human reviews (trade sample, McCaul, 205 org overrides, committee-to-SIC table). Unfinished
   sign-offs are the weakest point in a public launch.
4. Before launch (**owner**): a media-law review, for example through a law school clinic or the Reporters Committee
   for Freedom of the Press (whether either takes this project, and at what cost, was not checked).

### D. Coverage (in `SOURCE-EXPANSION.md` order, each behind its gate)

1. Lobbying: team signs off the LDA sample (already the plan).
2. House votes as plain records (exact bioguide ids).
3. Senate holdings: owner and counsel decision on eFD.
4. New groups, each starting as a small reviewed set: federal judges, then executive officials. Both need a new entity
   kind in the contract and a reviewed asset crosswalk.

### E. Distribution (after A, and after R1 releases are live)

1. Share images per member, sitemap and schema.org markup (site code; a merge to `main` deploys, so the owner merges).
2. **Owner:** feeds exist; an email digest and a neutral bot post per new flagged filing (same titles as the feed) each
   need an account and post publicly.
3. **Owner:** newsroom outreach with a per-state delegation page; data-journalism communities (IRE, NICAR). Outreach is
   drafted by agents, never sent by them. A "how to cite us" page is site code, as in E1.
4. Measure with the existing cookie-free Vercel Analytics; no new tracking.

## 3. Order

1. Now: C1 report (done in this branch), this plan, STATUS.
2. Owner decisions, in one sitting: name/domain (A1), Support link (B4), Clerk check display (C1), media-law review (C4).
3. Then, as the owner approves each: domain + R2 custom domain (A2) → homepage claims (C2) → C1 in the daily job →
   human reviews (C3).
4. Then distribution (E) in step with `PRODUCT-PLAN.md` R4.1; sources (D) one at a time.

## 4. Not checked

- Sponsorship programme terms, Vercel Hobby terms on donation links, Open Collective and fiscal-sponsor terms, R2
  pricing, media-law help, and grant deadlines were not fetched.
- Whether 5 U.S.C. 13107(c) or 52 U.S.C. 30111(a)(4) limit donations, sponsorships or grants for a site built on this
  data: a question for counsel, not answered here.
