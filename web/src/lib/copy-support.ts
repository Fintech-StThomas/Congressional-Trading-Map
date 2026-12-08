// Wording for the small running-costs page (/about/costs) and the one line on /about that leads to it.
// Owner decision 2026-12-08: a very small contribution page reached only from the foot of /about; never on data pages.
// The wording names no hosting plan, price or date: it is read long after it is written, so it must not go stale.

export const SUPPORT = {
  footLink: "Running costs",
  title: "Running costs",
  description: "Paper Trail's running costs, and how readers can help with them.",
  fundingOpen:
    "Paper Trail is not funded by any organisation. It is free to use, carries no advertising, and nothing on its data pages asks for money.",
  intro:
    "Keeping the site and its archive of past data releases online takes hosting and storage, and those may have to be paid for as the archive grows. If you want to help with that, you can contribute below.",
  rules: [
    "A contribution never changes what the site shows: no record is added, removed, reworded or delayed because of money.",
    "Contributors get nothing in return: no access, no early data, no say over coverage.",
    "The site, the data and the code stay free for everyone.",
  ],
  button: "Contribute",
  back: "Back to About",
} as const;
