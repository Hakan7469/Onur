# ingestion/

Faz 2: live ingest into SQLite. No valuation, no TMS 29 rewrite, no AL/SAT.

```bash
.venv/bin/python scripts/ingest.py faz2           # XU100 list + E2 test five
.venv/bin/python scripts/ingest.py faz2 --xu100   # financials/prices for current XU100
```

Order: BIST CSV universe → KAP enrich → isyatirimhisse financials → borsapy adj prices → KAP disclosures → EVDS (if key).
