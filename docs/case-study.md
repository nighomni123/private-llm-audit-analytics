# Private AI for journal entry testing

## Can an auditor check the AI's work?

Two payments of 2,056.25 hit account 5100 on 3 February and 25 September. Their vendor and reference match. Should an auditor investigate one exception or two? The answer depends on the question. The reviewer has one suspected duplicate to investigate and two ledger entries to trace.

That distinction exposed an error in an AI-generated workbook. The duplicate rule caught all eight planted payment entries, yet the summary displayed 50% precision. It divided four events by eight entries. Recalculating at a consistent level restored the link between the summary and the underlying rows.

## How the experiment worked

I used Hermes with a privately hosted Qwen4 model to develop five Python checks in the Audit Analytics workspace. The model helped write and run code. Standalone Python rules made each flag reproducible without model access. The existing application's native engine was outside this test.

The first run created 9,980 background entries. Twenty planted events added 28 rows because eight events had two legs. That left 10,008 entries, eight above the requested count. The agent's final response was truncated and one of four original tests failed. I retained that population for the baseline so the results can be traced back to the original files.

## What crossed the network

The workstation ran the generator, ledger checks and workbook export. Hermes sent prompts and selected tool results, including sample synthetic rows, through an authenticated Cloudflare Worker and tunnel to a private Kaggle session. I used invented data because the hosted model and network services sit outside the workstation.

## What the review established

With seed 42 the five checks flagged 28 distinct entries. Each of the 20 events had all its entries flagged by the intended rule. No unlabelled entry was flagged. Precision, recall and F1 were each 100% on this deliberately constructed population.

The test removes descriptive clues and masks references while preserving equality. The same entries still match. This matters because the generator labels cases through reference prefixes. A second test checks that finding only one leg of a pair leaves the event incomplete.

## A reviewer's next step

For entries JE009980 and JE009981, inspect the invoices, payment approvals and bank movements before concluding that money moved twice. A shared reference can also reflect a legitimate split settlement. A weekend posting may reflect routine operations, and the reversal rule accepts either date order.

## Limits and next experiment

The background generator avoids weekends, uses a bounded amount range and gives normal entries unique references. Those choices make the planted cases unusually easy to separate. A stronger test would use an independently prepared holdout with routine weekend activity, valid repeated references and partial reversals. Measure the review workload as well as missed entries.

## Corrected population

After resuming Hermes with 128K context, I checked a second population of 9,972 background entries and 28 labelled entries. The replay reached exactly 10,000 rows and again recovered all 20 events. It uses the same rule design, so it is a reconciliation check rather than an independent validation set.
