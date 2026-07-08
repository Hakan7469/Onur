# Safety Guard — Değiştirilmemesi Gerekenler

```text
REPLAY_REVIEW_READY = NO
EXECUTION = NO
LIVE_ORDER = NO
NO_PHASE_TRANSITION
AUTHORIZATION = 0%
real_order_will_be_sent = false
proof_qualified_score = 0
live_readiness = 0/100
```

## Yasak

- `POST /api/v3/order`
- `DELETE /api/v3/order`
- `POST /fapi/v1/order`
- `DELETE /fapi/v1/order`
- exchange order constructor
- `new WebSocket`
- `new EventSource`
- proof rule change
- `/api/run` schema change
- current candle scoring
- future data / oracle filter

Research/backtest/chart/AI çıktıları proof veya live readiness sayılmayacak.
