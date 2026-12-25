---
title: "Quarterly report: cloud migration (Q4 2026)"
author:
  - Ana Smith
  - Joseph Miller
date: 2026-12-15
lang: en
---

# 1. Summary

During the **fourth quarter** we moved 85% of the workloads to AWS & GCP. The
cost went from $12,500 to $9,800 a month, and *uptime* reached 99.95%. The
setting `MAX_CONN_POOL` is in `config/prod_settings.yaml`; logs are kept in
C:\Users\ana\logs. Cancelled items are ~~closed~~ rescheduled: see the
[board](https://example.com/board?id=42&view=all#q4_2026). The team called it
"faster than expected".

## 1.1 Scope

What is in:

* Web services
    * Public API (`/v2/*`)
* Databases

What is out:

1. Legacy mainframe
2. Payroll systems

   ```sql
   SELECT count(*) FROM payroll WHERE year = 2026;
   ```

   Payroll moves next year.
3. Telephony

- [x] Server inventory
- [ ] Datacentre shutdown: 50 % done

Results by service
==================

| Service | Before (ms) | After (ms) | Change | Notes |
|:--------|------------:|-----------:|:------:|-------|
| Public API | 240 | 95 | −60% | cache in `redis_cluster` |
| Reports & BI | 5400 | 5100 | −6% | bottleneck: disk \| network |

Table 1: Latency before and after the migration.

Latency follows $L = L_0 \cdot e^{-kt}$ with $k \approx 0.3$.

![Logo of the project](logo.png)

Figure 1: The logo of the migration project.

> [!WARNING]
> The datacentre contract ends on 31 March 2027.

Term
: Definition of the term with `code`.

Symbols: → ≤ ≥ ± × ° µ “quotes” … and a missing picture:

![Final architecture](img/architecture.png)
