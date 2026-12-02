"""Federal contract awards from USAspending.gov for the companies members traded (docs/federal-contracts.md).

Exact identifiers only: an award belongs to a company when its recipient UEI is listed for that company in the
reviewed crosswalk pipeline/crosswalk/contract_recipients.csv, on the award's signing date. Off unless
PT_ENABLE_CONTRACTS=1 (pending owner approval). Modules: api (cached requests), crosswalk (reviewed rows),
candidates (proposes crosswalk rows for human review), run (the `contracts` stage).
"""
