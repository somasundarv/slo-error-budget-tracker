# slo-error-budget-tracker

![CI](https://github.com/somasundarv/slo-error-budget-tracker/actions/workflows/ci.yml/badge.svg)

Tracks SLO error-budget consumption and multi-window burn rate per service —
the Google SRE workbook's multi-window, multi-burn-rate alerting approach,
without needing a Prometheus + alerting-rules stack to try it out.

The core idea: a single-window error-rate alert pages on noise (a 5-minute
blip looks identical to a real outage). Requiring a **short window and a
long window to agree** before raising severity filters that out, while still
catching real burns fast.

## How it works

1. **Catalog** (`catalog.py`) — each SLO: target percent (e.g. 99.9), window
   (e.g. 30 days), owner, criticality, and which SLI CSV to read.
2. **SLI data** (`sli.py`) — hourly `timestamp,total_requests,bad_requests`
   samples per service.
3. **Budget math** (`budget.py`):
   - **Burn rate** = (error rate in window) ÷ (allowed error rate from the
     SLO). `1.0x` means consuming the budget at exactly the sustainable
     pace; `50x` means consuming 50 days of budget per day.
   - **Consumed fraction** = cumulative bad requests ÷ allowed errors over
     the full SLO window. `≥100%` means the budget is already blown.
   - **Severity**: `critical` if consumed ≥100%, or both windows' burn rate
     ≥14.4x; `warning` if both ≥6x; `ok` otherwise. Thresholds are the
     standard Google SRE workbook values (14.4x ≈ exhausts a 30-day budget
     in 2 days; 6x ≈ 5 days).
4. **Analyzer** (`analyzer.py`) — ranks services by criticality × severity,
   most urgent first.

## Usage

```bash
pip install -e .

slo-error-budget-tracker \
  --catalog examples/slo_catalog.yaml \
  --sli-dir examples/sli \
  --format markdown
```

### Example

7 days of hourly SLI data per service, with the last 6 hours showing an
elevated error rate for two of the three:

```
_Evaluated as of 2026-03-03T23:00:00+00:00_

| Service | SLO | Window | Budget consumed | Burn (short) | Burn (long) | Severity | Hours to exhaustion |
|---|---|---|---|---|---|---|---|
| checkout-service | 99.90% | 30d | 178.6% | 50.0x | 50.0x | critical | 0.0 |
| recommendation-engine | 99.50% | 30d | 28.6% | 8.0x | 8.0x | warning | 64.3 |
| user-profile-service | 99.90% | 30d | 0.0% | 0.0x | 0.0x | ok | - |
```

- `checkout-service`: a 5% error rate against a 99.9% SLO is a 50x burn —
  budget for the month is already gone (178.6% consumed).
- `recommendation-engine`: 4% errors against a looser 99.5% SLO is only 8x —
  still has 28.6% of the month's budget left, but at this rate it runs out
  in 64.3 hours if it doesn't let up.
- `user-profile-service`: clean.

Gate CI/ops tooling on it:

```bash
slo-error-budget-tracker --catalog ... --sli-dir ... --fail-on-critical
```

## Input formats

```yaml
# slo_catalog.yaml
slos:
  - service: checkout-service
    owner: payments-team
    criticality: tier1
    slo_target_percent: 99.9
    window_days: 30
    sli_file: checkout-service.csv   # read from --sli-dir
```

```csv
# checkout-service.csv — one row per hour
timestamp,total_requests,bad_requests
2026-02-25T00:00:00Z,1000,0
2026-02-25T01:00:00Z,1000,0
```

## Development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

13 tests, all offline.

## Roadmap

- Pull SLI data live from Prometheus recording rules instead of static CSVs.
- Auto-generate a Grafana dashboard JSON (burn-rate panels, budget
  remaining) from the SLO catalog.
- Page on critical, file a ticket on warning, via Slack/PagerDuty/Jira.

## License

MIT
