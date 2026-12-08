// Wording for the small running-costs page (/about/costs) and the one line on /about that leads to it.
// Owner decision 2026-12-08: a very small contribution page reached only from the foot of /about; never on data pages.

export const SUPPORT = {
  footLink: "Running costs",
  title: "Running costs",
  description: "How Paper Trail's hosting is paid for, and how readers can help.",
  fundingOpen:
    "Paper Trail is not funded by any organisation. It is free to use, carries no advertising, and nothing on its data pages asks for money.",
  intro:
    "The site runs on free hosting plans today. As the data archive grows, keeping every release online may need paid hosting and storage. If you want to help with those costs, you can contribute below.",
  rules: [
    "A contribution never changes what the site shows: no record is added, removed, reworded or delayed because of money.",
    "Contributors get nothing in return: no access, no early data, no say over coverage.",
    "The site, the data and the code stay free for everyone.",
  ],
  button: "Contribute",
  back: "Back to About",
} as const;
