// /about/costs: the small running-costs page. Reached only from a footnote on /about, not in navigation or search
// results, and absent (404) unless PT_SUPPORT_URL holds a valid https address (lib/domain/support.ts).
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { SUPPORT } from "@/lib/copy-support";
import { SUPPORT_URL } from "@/lib/domain/support";

export const metadata: Metadata = {
  title: SUPPORT.title,
  description: SUPPORT.description,
  robots: { index: false, follow: false },
};

export default function CostsPage() {
  if (!SUPPORT_URL) notFound();
  return (
    <div className="page page--read">
      <h1>{SUPPORT.title}</h1>
      <p>{SUPPORT.intro}</p>
      <ul>
        {SUPPORT.rules.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      <p>
        <a href={SUPPORT_URL} rel="noopener noreferrer nofollow" data-testid="support-link">
          {SUPPORT.button}
        </a>
      </p>
      <p>
        <Link href="/about">{SUPPORT.back}</Link>
      </p>
    </div>
  );
}
