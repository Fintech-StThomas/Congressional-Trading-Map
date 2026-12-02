"use client";
// Federal contract awards in "Around this trade": the company's $10M+ awards signed within 30 days either side of the
// trade, from the organisation file (loaded once by TradeAround). Context only, never a review flag, so no badge and no
// count. The block is left out for a build without the contracts stage; a company with no reviewed contractor record
// reads "not shown", never "no contracts" (lib/domain/contracts.ts).
import type { OrgFileWire } from "@/lib/types";
import type { TradeRow } from "@/lib/data/decode";
import { AROUND } from "@/lib/copy-flags";
import { awardsNear, awardUrl, contractState } from "@/lib/domain/contracts";
import { date, money } from "@/lib/format";
import { ExternalIcon } from "@/components/shared/ExternalIcon";

export function ContractBlock({ t, org }: { t: TradeRow; org: OrgFileWire | undefined }) {
  const state = contractState(org?.contract_coverage, t.date);
  const list = state === "covered" || state === "outside" ? awardsNear(org?.contract_awards, t.date) : [];
  const note = state === "undated" ? AROUND.contractNoDate : state === "unlisted" ? AROUND.contractUnlisted
    : t.notCounted ? AROUND.contractNotCounted : state === "outside" ? AROUND.contractOutside : list.length === 0 ? AROUND.contractNone : null;
  return (
    <>
      {note && <p className="around__note" data-testid="around-contract-note">{note}</p>}
      {list.length > 0 && (
        <table className="around__table" data-testid="around-contracts">
          <thead><tr><th scope="col">{AROUND.contractCols.date}</th><th scope="col">{AROUND.contractCols.what}</th><th scope="col">{AROUND.contractCols.agency}</th><th scope="col">{AROUND.contractCols.amount}</th></tr></thead>
          <tbody>
            {list.map((a) => (
              <tr key={a.id}>
                <td className="mono">{date(a.date)}<span className="sub"> {AROUND.secDays(a.offset)}</span></td>
                <td>
                  {a.description || a.piid || ""}{a.recipient && <span className="sub"> ({a.recipient})</span>}{" "}
                  <a href={awardUrl(a.id)} target="_blank" rel="noopener noreferrer" aria-label={`${AROUND.contractCols.link} ${a.piid ?? a.id} on USAspending.gov`}>USAspending <ExternalIcon /></a>
                </td>
                <td>{a.subagency || a.agency || "n/a"}</td>
                <td className="mono">{money(a.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {(state === "covered" || state === "outside") && <p className="around__note sub">{AROUND.contractNote}</p>}
    </>
  );
}
