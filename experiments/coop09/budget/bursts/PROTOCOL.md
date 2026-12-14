# Observation bursts, comparison 1

This separate comparison uses the [original study inputs and sensor contract](../study/PROTOCOL.md). It does not modify the original capture. Both ports measure the dirty-only control again. There is no pinned timing threshold. The objective is to complete every non-cancelled request before its original exclusive deadline and measure the extra work required.

## Three arms

* `dirty` immediately refreshes every actor in an edited cell.
* `cap8` has one pending complete view per actor, earliest deadline first, a target of eight looks and a ceiling of eight. A simultaneous burst has only six opportunities before expiring. At most 48 looks can complete. Even if all 16 stops at 256 actors remove waiting work, 240 looks remain and at least 40 per tick are necessary. A scheduler cannot rely on knowing future stops.
* `adaptive` uses the same dirty set and steady target of eight. For each pending deadline, count all requests due by then and divide by the remaining ticks, rounding up. Use the largest of those rates, subject to the target, queue size and ceiling. A simultaneous all-actor burst without cancellations needs at least 2, 11 and 43 looks per tick at 8, 64 and 256 actors respectively. Use ceilings of **8, 11 and 43**. This arm explicitly permits more work at the higher populations.

Both queued arms give urgency priority within the same deadline and preserve admission order among ties. Duplicate notifications preserve the first deadline. Every observation still covers all eight local rows. No carryover to a later deadline, stale observation, partial view, retry or hidden priority lane can count as service.

## Costs and audit

Repeat four 32-tick cycles after 16 warm-up ticks on separate state. Rotate the three arms as in the original study. The probes are generated in scratch space from the original host code with named policy substitutions. Cell edits, actor traversal, active intervals, local filtering, the shipped Perception calls and per-look timers stay unchanged.

The complete tick timer includes edits, stop and resume, selection, enqueue, expiry and planning scans, callbacks and all fresh observations. The ceiling limits looks. Housekeeping is separate CPU work inside that timer. `plan_time` measures from Step entry to the first callback, or through return when no work runs. It includes cleanup, planning and first dispatch overhead. It excludes admissions and subsequent callbacks. All raw durations are native timer counts. Report nearest-rank P50, P95, P99 and ticks above the 60 Hz interval.

An independent Python replay sorts by deadline, priority and arrival order. It searches integer rates for the smallest one satisfying every deadline. Validate arrival, order, estimated need, planned and actual volume, pressure flags, stop, expiry, all view and state checksums, cumulative accounting, and the service and age distributions on both ports. Report failed requests alongside timing. Always compare to the dirty control in this capture. Repeated runs may give different times.
