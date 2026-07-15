# Reconciliation Operations Runbook

A reconciliation job may remain blocked when:

1. Its parent taskflow has not completed.
2. The control status is not `R`.
3. A required dependency condition evaluates to false.
4. The scheduled job code does not apply to the current date.
5. A prior run remains in an incomplete state.

Investigate in dependency order. Do not change production control records until the
cause is confirmed and the change is approved.
