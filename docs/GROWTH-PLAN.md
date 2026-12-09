<!-- Proposal for taking Paper Trail to a public audience: identity, funding, credibility, coverage, distribution. -->
# Growth plan: from class project to public product

A proposal, drafted 2026-12-06 UTC (the evening of 2026-12-05 in America/Chicago) from two chat brainstorms: one on
reaching a real audience (a professional product, perhaps a small donate link for hosting, officials beyond Congress),
one on standing apart from other class projects that, by the owner's account, share the name "Paper Trail" and the
same public sources. The ideas were checked against `STATUS.md`, `docs/PRODUCT-PLAN.md` and
`docs/SOURCE-EXPANSION.md`, and one of them was measured (`docs/house-clerk-direct.md`).

This plan adds an audience and a funding track to `PRODUCT-PLAN.md`. It does not replace that plan's order and does
not reopen a settled decision. The owner chose a running-costs page on 2026-12-08 and dropped it on 2026-12-09
(section 3), so the settled "no donation prompts" rule in STATUS is unchanged. Nothing outside this repository was checked unless a
line says so; section 4 lists what was not.

**Owner gate.** Every item marked **owner** waits for the owner or the team. So does anything else, marked or not, that
spends money, contacts a person or an organisation (applications, outreach, posts, messages), creates an account,
accepts terms, changes a scheduled job or deployment settings, or publishes or deploys. This plan authorises none of
those; it lists them so the owner can decide.

## 1. Review of the brainstorms

| Idea | Verdict | Why |
|---|---|---|
| Sell an API, a paid tier, ads | **Dropped** | Settled: free, no ads; 5 U.S.C. 13107(c) (STATUS). FEC data carries a similar limit, 52 U.S.C. 30111(a)(4) (`SOURCE-EXPANSION.md` 3.6, not re-verified there) |
| Donate link | **Dropped, owner 2026-12-09** | Settled: no donation prompts on data pages. The owner first chose one very small running-costs page (2026-12-08), then dropped it (2026-12-09, section 3); it was removed before merge |
| Rebuild House trades from Clerk files to be fresher | **Dropped** | Measured on one snapshot: the dataset lists all 7,762 PTRs in the Clerk's 2014 to 2026 indexes, up to the same filing date (`docs/house-clerk-direct.md`). The Clerk's index becomes an independent check instead |
| Attribute Clerk filings by district and date | **Dropped** | Gives the wrong member for five 2025 PTRs (same document); names are never a matching method |
| Senate holdings from eFD | **Blocked** | Owner and counsel decision (`SOURCE-EXPANSION.md` 3.1) |
| Officials beyond Congress (federal judges, executive branch) | **Deferred, owner** | `PRODUCT-PLAN.md` puts executive, judicial and state populations outside the first release. Sources, identifiers and terms for them were not examined; a survey like `SOURCE-EXPANSION.md` comes first |
| Paying for hosting | **Measure first** | Vercel has been on the free plan since 2026-11-23 (STATUS). STATUS carries two estimates for the R2 release archive (about 12 MB a day from one measured day with each distinct file stored once; about 86 GB a year unthinned in its next-actions list). No bill was looked at |
| In-kind hosting programmes, grants, sponsorship | **Owner, unchecked** | No programme's terms or eligibility were read |
| New name or custom domain | **Owner decided: both kept** | The owner keeps the site's current domain (2026-12-08) and the name "Paper Trail", with no custom domain for now (2026-12-09, section 3). The name clash is the owner's account; no other project was examined. A custom domain for R2 is a separate item already listed in STATUS (r2.dev answered 429 on 2026-11-16); neither of the owner's answers (2026-12-08, 2026-12-09) addressed it |
| Homepage that states the project's standards | **Kept** | The standards are settled decisions and published method (section 2, C2); each claim must be checked against the build before it is shown |
| Saved boards, embeds, feeds, share images, exports | **Already built** | `PRODUCT-PLAN.md` R3.2 and R4.1 (STATUS) |

## 2. Tracks

### A. Identity (owner)

1. Domain: decided 2026-12-08. The owner keeps the site's current domain, so no domain is bought and no deployment
   setting changes for the site's address. Confirmed 2026-12-09: no custom domain for now.
2. Name: decided 2026-12-09, keep "Paper Trail". The names floated in the brainstorm (Red Thread, As Filed, Matter of
   Record) are not pursued; none was checked for availability or prior use.
3. If a rename comes back, it touches `README.md`, site metadata, the pitch material and the repository name; do it in one pull request.

### B. Funding (owner, every item)

1. Know the bill first. Observe R2 usage once release retention is decided (`docs/RELEASE-OPERATIONS.md`); R2 pricing
   was not read for this plan.
2. If there is a bill worth covering, the options from the brainstorm are in-kind hosting programmes, a sponsorship
   account for the repository, grants, and a `/support` page that states costs, who pays, and that money never buys
   coverage or changes data. Each one is an application, an account or a published page, and each needs its terms read
   and the 13107(c) question answered first. The owner dropped the page on 2026-12-09 (section 3); the other options
   were not examined.

### C. Credibility: what the project can show for itself (no owner gate unless noted)

1. **Clerk index check** (started, report only): `python -m pipeline.clerk_index` compares the trades dataset with the
   House Clerk's yearly filing index by DocID. Its `meta.json` report line is defined (contract only,
   `docs/house-clerk-direct.md`); next, approved by the owner on 2026-12-09: run it in the daily job and show its
   result on `/status`.
2. **Homepage claims**, each linked to its proof and each verified against the current build before it ships.
   Candidates: a tie is drawn only when a filed record names both ends or a published rule is met (settled decision);
   where a flag rule has a chance baseline, the baseline is shown beside the count (`docs/review-flags.md`); pages
   served from an archived release have a permanent link (STATUS, citations); the validator's check and failure counts
   for the release. Copy goes through the wording rules; layout through the `impeccable` skill.
3. Finish the open human reviews listed in STATUS (trade sample and the McCaul recheck, 205 company overrides, the
   committee table that `docs/review-flags.md` says is drafted for team review). Open sign-offs are stated limits today
   (`docs/pitch/limits.md`); a public launch makes them more visible.
4. Before launch (**owner**). Options found 2026-12-08 by web search, eligibility not confirmed for a data site: the
   Reporters Committee for Freedom of the Press (free pre-publication review for freelancers and nonprofit newsrooms,
   a legal hotline, and ProJourn, which matches journalists with pro bono law firms); the Student Press Law Center (for
   student journalists, no formal opinion); First Amendment clinics at law schools; media-law faculty at the
   university. Cost and fit were not confirmed with any of them.

### D. Coverage (in `SOURCE-EXPANSION.md` order, each behind its gate)

1. Lobbying: the team signs off the LDA sample (settled decision).
2. House votes as plain records (exact bioguide ids; `SOURCE-EXPANSION.md` 3.2).
3. Senate holdings: owner and counsel decision on eFD.
4. Officials beyond Congress: a feasibility survey first (**owner** decides whether to start one). It would need a new
   entity kind in the data contract and exact identifiers or a reviewed crosswalk, as for every existing source.

### E. Distribution

1. Not built yet, site code: a sitemap, structured-data markup, a "how to cite" page. A merge to `main` deploys, so
   the owner merges.
2. **Owner:** anything that posts or contacts: an email digest, a bot account, newsroom or community outreach.
   Agents may draft; they never send.
3. Measure with the existing cookie-free Vercel Analytics; no new tracking.

## 3. Order

**Owner decisions, 2026-12-08.** A1: keep the current domain. B2: one very small running-costs page (dropped the next
day). C1: report only; a gap never blocks a publish.

**Owner decisions, 2026-12-09.** A1: no custom domain for now. A2: keep the name "Paper Trail". B2: no running-costs
or donation page; the built page was removed before merge. C1: run it in the daily job and show its result on
`/status`, as the agent recommended. Still open: C4, D4.

1. Done in this change: the C1 report and findings, this plan, the STATUS entry.
2. Owner decisions still open (the decisions so far are above): media-law review (C4), a survey of officials beyond
   Congress (D4).
3. Without waiting for those: the `meta.json` line for C1 (defined, not written by any job), the human reviews (C3),
   drafting homepage claims (C2).
4. Approved 2026-12-09, not built yet: C1 in the daily job, shown on `/status`. Then, as the owner approves each:
   homepage, distribution (E), sources (D) one at a time.

## 4. Not checked

- Any hosting, sponsorship or grant programme; Cloudflare's current terms and prices. Media-law help: only the web
  search listed in C4.
- Whether 5 U.S.C. 13107(c) or 52 U.S.C. 30111(a)(4) limit sponsorships or grants for a site built on this
  data: a question for counsel, not answered here.
- Other projects using the name "Paper Trail" (the owner kept the name on 2026-12-09).
- Sources for judges and executive-branch officials.
