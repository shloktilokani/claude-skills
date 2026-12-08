# Chaos Experiment Record — Template

Copy one block per experiment. Fill the first half **before** injecting anything; fill the second half from measured data, not memory. Keep records in version control next to the code they test.

## Before the run

| Field | Value |
|---|---|
| Experiment ID | `CHAOS-<AREA>-<NNN>` |
| Date / time | |
| Environment | local / dev / staging / production (production or shared = Red tier, approval reference: …) |
| System / component under test | |
| Objective | One sentence: what question this answers |
| Steady state (baseline, measured) | User-facing metrics with values, e.g. success rate, p95 latency, "completes with a result or clean error within N s" |
| Hypothesis | If [fault] happens to [target], then [system] will [respond via mechanism] and [metric] stays within [threshold] |
| Expected today | pass / fail, and why (e.g. "fail: no request-level timeout on this client") |
| Fault and injection method | e.g. "patch the client's send to sleep 120 s", "Toxiproxy +2 s latency", "kill one throwaway DB connection mid-query" |
| Blast radius | Smallest scope: one request / process / connection / % of traffic |
| Duration | |
| Stop conditions (automatic) | e.g. error rate > X% over baseline, p95 > Y ms, any unrelated service degrading, pool unusable for other requests |
| Rollback | How the fault is removed, automatically and manually |
| People informed / abort channel | |
| Metrics to watch | |

## After the run

| Field | Value |
|---|---|
| Timeline | Fault start, first error, alert fired (or not), failover, fault removed, steady state regained — with timestamps |
| Measured results | Numbers against each hypothesis threshold |
| Verdict | Held / did not hold |
| Severity of any finding | Rank by user harm: confident wrong answer > silent hang > crash > slow > cosmetic |
| Root cause | Call site or configuration responsible |
| Backstop added | Test (with path), guard (timeout / bounded retry / circuit breaker / schema validation / fallback), alert, or monitoring query |
| Sibling paths checked | Other call sites with the same pattern, and whether they had the same gap |
| Re-run result | Date and verdict after the fix; a finding is not fixed until this is filled |
| Observability gaps found | Anything you could not see during the run |
| Next step | Widen scope, automate into CI, or close |
| Author | |

## Worked example (generic)

| Field | Value |
|---|---|
| Experiment ID | CHAOS-LLM-001 |
| Environment | local, single process |
| Objective | Does a hung model-provider call fail cleanly? |
| Steady state | Every chat request ends with an answer or a clean error within 90 s |
| Hypothesis | If the model call never returns, the request fails with a user-facing timeout error in under 75 s and other concurrent requests are unaffected |
| Expected today | Fail: the client retries on HTTP status codes but sets no request timeout, so a stall with no status never ends |
| Fault | Patch the SDK's generate call to sleep 120 s |
| Blast radius | One request in a local test run |
| Stop conditions | The stall blocks other concurrent requests |
| Measured results | Request still open at 120 s; a second request queued behind it |
| Verdict | Did not hold (as predicted). Severity: silent hang |
| Backstop added | Request timeout of 60 s on every model client; a regression test that injects the stall and asserts a clean error under 75 s; sibling call sites checked and fixed |
| Re-run result | Clean timeout error at 60.4 s; concurrent request unaffected |

## Game day checklist

- [ ] Scenario, scope and success criteria agreed in advance; Red-tier approval recorded if outside local/non-prod
- [ ] Participants, roles (driver, observer, scribe, abort owner) and abort channel set
- [ ] Dashboards and steady-state queries open before the start
- [ ] Rollback rehearsed once in a lower environment
- [ ] Time-boxed; stop conditions read out at the start
- [ ] Debrief within a day: findings ranked, backstops assigned, records filed with this template
