# universe/

BIST 100 (XU100) is the locked scan universe.

Faz 1 defines `Company` and `IndexConstituent` plus the `companies` /
`index_constituents` tables. No hardcoded ticker list. Membership is a
point-in-time snapshot from a live source (open decision: official BIST CSV,
borsapy Index, KAP, or a user-supplied list).
