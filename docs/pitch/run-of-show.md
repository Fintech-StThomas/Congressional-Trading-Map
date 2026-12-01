<!-- Pitch material: the 10-minute launch pitch plus 3 minutes of Q&A, with who speaks when and who answers what. -->

# Run of show: 10-minute pitch, 3-minute Q&A

Format: present as a product launch to potential users or investors. Cover the user's problem, the product, our
reasoning, the evidence and the value. One live research scenario. No code. All four speak and all four can answer
any question below. The slides carry the speaker notes; `demo-script.md` has the longer demo and "Hard questions".

Speakers are a suggestion; swap freely, but keep each person's block together.

| Time | Slide | Speaker | Job |
|---|---|---|---|
| 0:00–0:30 | 1 Cover | Yuepheng | Hook: "Do they trade stock in companies whose PACs fund them? Almost nobody can answer that quickly." Introduce the team. |
| 0:30–1:30 | 2 The user's problem | Yuepheng | Who the users are (reporters who cover Congress, curious citizens) and why it is hard: four sources, no shared identifier, names matched by hand. |
| 1:30–2:30 | 3 The product | Jacob | One page per member, every filed tie linked to its source, rebuilt daily, free. |
| 2:30–5:00 | 4 Research scenario (live) | Jacob, then Cole | Rulli and Eli Lilly: the board, "Around this trade", the four rules, the original House filing. |
| 5:00–5:45 | 5 Across Congress (live `/flags`) | Cole | Same five rules for every trade; the chance figure beside the statistical rule; the 30-day view and RSS. |
| 5:45–6:30 | 6 Our reasoning | Nikhil | Both ends named, ranges never guesses, missing is not zero, records not accusations. |
| 6:30–7:15 | 7 The evidence | Nikhil | Daily build, about 16 million checks, any failure publishes nothing, citable snapshots, hand checks. |
| 7:15–7:45 | 8 We test our own rules | Nikhil | The 8-K rule fired at chance, so we dropped it. |
| 7:45–8:30 | 9 The value | Yuepheng | One place, proof attached, leads not verdicts, free and open. |
| 8:30–9:15 | 10 Honest limits | Cole | Read the six limits plainly. |
| 9:15–9:45 | 11 Next and our ask | Jacob | More sources, stronger statistics, more human checks; ask: use it and tell us what is wrong. |
| 9:45–10:00 | 12 Close | Yuepheng | "Every line is a filed public record you can open." Questions. |

Rehearse with a timer at least twice. If you are over at 5:00, cut the `/flags` switch to the 30-day view; if over at
8:30, read three limits instead of six.

## Before you start

- Open in tabs: the deck, the pinned Rulli page (`/r/4a04a60b…/m/R000619`, full link in `case-files.md`), the
  Rulli House filing PDF, and live `/flags`. Test them on the presentation machine and network.
- Backup if the network fails: stay on slide 4 and talk through the table; it has the same facts as the live page.
- Decide whether to show the "two other members" row: only if someone has opened the King and Mullin Senate filings.
- Words to avoid: suspicious, insider, timed, ahead of, corrupt. Say "the filing shows", "a published rule was met".

## Q&A (3 minutes): who answers first

Keep answers to about 20 seconds. Anyone may add one sentence.

| If they ask | First answer | Short answer |
|---|---|---|
| Is this accusing anyone? | Yuepheng | No. A flag means a published rule was met by a filed record. Many have ordinary explanations, such as managed accounts. |
| Who would pay for this? How does it last? | Jacob | It is free and open source by design, so newsrooms can trust and check it. It runs on low-cost hosting; growth paths are newsroom partnerships or grants, not ads. *(Team: agree this answer before the talk.)* |
| How is this different from stock-trade trackers? | Jacob | Trackers show trades. We join trades with holdings, PAC money and outside spending, link every tie to its filing, and publish our rules and their chance baselines. |
| Where does the trade data come from? Is it right? | Cole | A public compilation of House and Senate reports; every row links to the original filing. We found and fixed one upstream problem (amended filings counted twice). Open the original before publishing. |
| Aren't some "traded together" ties chance? | Nikhil | Yes, some. 45 of 734 pairs are drawn, with no correction for testing many pairs. They are labelled statistical; tighter tests are next. |
| How do you avoid matching the wrong company? | Nikhil | Exact identifiers or exact names only. A short list of name matches is being signed off by the team. |
| Why no Senate holdings? | Cole | The Senate site requires a person to accept its terms. It is on the list. |
| How current is it? | Cole | Rebuilt daily. Trades appear when the filing is public, which by law can be 45 days after the trade. |
| Privacy? | Yuepheng | Minors are redacted where the filing indicates one; street addresses are never published. |
| What did you each do? | Everyone | One sentence each, prepared in advance. |
