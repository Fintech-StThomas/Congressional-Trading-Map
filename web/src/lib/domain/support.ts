// Whether the site takes contributions, and where the link goes: PT_SUPPORT_URL, read when the site is built.
// /about and /about/costs are prerendered, so setting or changing it takes effect only after a redeploy.
// Only an https address with a host and no user name or password is accepted; anything else means "no support page",
// so a missing or mistyped setting hides the page and its link instead of publishing a broken or unsafe address.

export function supportUrl(raw: string | undefined): string | null {
  if (!raw) return null;
  try {
    const u = new URL(raw.trim());
    return u.protocol === "https:" && u.hostname && !u.username && !u.password ? u.toString() : null;
  } catch {
    return null;
  }
}

export const SUPPORT_URL = supportUrl(typeof process !== "undefined" ? process.env.PT_SUPPORT_URL : undefined);
