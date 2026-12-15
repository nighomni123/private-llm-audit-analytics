# Reconciliation and scoring

The 64K run requested 10,000 transactions. Its generator subtracted 20 events to create 9,980 background rows, then appended 28 entries. Four duplicate pairs and four opposite-sign pairs contributed 16 entries. Twelve individual items supplied the rest. One of the four original tests failed on the resulting 10,008 rows. This reproduction fixes the population at the observed size to preserve the experiment. Seed 42 regenerates the two baseline CSV files byte for byte.

| Procedure | Trigger | Reviewer follow-up |
|---|---|---|
| Duplicate payment | Same vendor, account, signed amount and reference on multiple rows | Match invoices to settlement records |
| Unusual journal entry | Absolute amount deviates from the account median by at least 3.5 scaled median absolute deviations | Inspect supporting schedules and approval |
| Round amount | Absolute amount at least 1,000 and divisible by 1,000 | Inspect estimates and manual accruals |
| Weekend posting | Saturday or Sunday posting date | Compare with operating calendar and authorisation |
| Suspicious reversal | Equal magnitude, same account, opposite signs within 30 days in either order | Verify dates, linkage and economic purpose |

The outlier rule uses 1.4826 times the median absolute deviation and skips accounts with fewer than eight entries or zero dispersion. The reversal fixture places the negative leg first. The rule checks proximity only. One reference can appear on both payment rows.

## Scoring contract

Run detection before opening the labels. For each category compare distinct flagged IDs with labelled IDs in that category. For the overall entry score compare unions. TP counts matches, FP counts extra flags and FN counts missed entries. Precision is TP / (TP + FP), recall is TP / (TP + FN) and F1 is 2TP / (2TP + FP + FN). Undefined ratios are null. Count an event as complete only if its intended rule flagged every leg.

The first workbook divided four events by eight entries in each paired category. Its overall count mixed events and individual false positives. The revised workbook uses entries throughout the three metrics and reports full events separately.

The generator uses reference prefixes to build labels. A test replaces references with opaque codes preserving equality, blanks descriptions, reverses row order and blocks file reads during detection. A separate test gives the scorer a partial pair and a false alarm. The rules and synthetic cases share design assumptions, so the results cannot predict accuracy on unseen ledgers.
