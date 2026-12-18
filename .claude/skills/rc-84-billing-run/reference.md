# rc-84-billing-run: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0), billing setup and billing operations, reviewed 05fd64ac. Billing setup decisions and the operations reference are in K19 (billing) in the mesh numbering. Feeds RC-82 (finance cockpit) and RC-85 (collections on the overdue invoices).

## API calls used (Release 264)
| Step | Call | Notes |
|---|---|---|
| Generate | `POST /commerce/invoicing/invoices/collection/actions/generate` `{"billingScheduleIds":[…],"action":"Draft","invoiceDate":"YYYY-MM-DD","targetDate":"<today>"}` | Generation is asynchronous, so poll for the new Draft invoice. Send only schedules due on or before the target date, or the whole request is rejected |
| Post | `POST /commerce/invoicing/invoices/collection/actions/post` `{"invoiceIds":[…]}` | An empty response was seen once and the retry posted cleanly. The script retries once |
| Credit | `POST /commerce/invoicing/invoices/{id}/actions/credit` `{"type":"POSTED","taxStrategy":"Calculate","taxEffectiveDate":…,"effectiveDate":…,"invoiceLines":[{"invoiceLineId":…,"amountToCredit":2000}]}` | See the rules below on tax strategy and order |
| Payment | Create a `Payment` record (`Status` Processed, `Type` Sale, `ProcessingMode` External), then `POST /commerce/billing/payments/{id}/actions/apply` `{"appliedToId":<invoice or line id>,"amount":…,"effectiveDate":"YYYY-MM-DDT00:00:00.000Z"}` | `effectiveDate` must be a **dateTime**. `appliedToId` must be an invoice or a line, depending on the application level |

## Verified upstream (Release 264)
Rules learned in validation (QuantumBit admin demo org, Dec 18 2026):
- **Credit before payment.** A credit plus its tax may not exceed the open balance. A credit attempted after a full payment fails ("Adjust the credit and tax amounts…").
- **Use `taxStrategy: "Calculate"` for partial credits.** `CopyFromInvoiceLine` copies the **entire** line's tax: a 2,000 credit on a 60,000 + 6,000 tax line produced an 8,000 credit memo. `Calculate` produced 2,000 + 200.
- **Credit API failures come back as HTTP 200** with `success: false` inside `output`. Check the body, not just the status code.
- **Reversing a wrong credit memo:** unapply it first, then void it. A void is refused while the memo is still applied.
- **Payment application level differs by org.** The apply call tells you which level the org expects ("Specify an InvoiceId…" or "…InvoiceLineId…").
- Invoices take their **invoice date from the plan**; the due date follows the payment terms (+30 days). Back-dated invoices create overdue balances without date hacking.
- Don't delete posted invoices. Void them (this creates a credit memo) or credit them.

Validated run: 11 posted invoices, 7 payments, 1 credit memo.

| Account | Invoices | Paid | Open balance | Story |
|---|---|---|---|---|
| Acme | 2 | 2 | 0 | Clean payer |
| Apex Dynamics | 2 | 0 | 37,785 (33,000 overdue since Mar; 4,785 not yet due) | Overdue account |
| Global Media | 2 | 1 full, 1 partial (1,500) | 2,064 overdue | Partial payment |
| Infinitech | 4 | 2 | 80,300 overdue (includes a 2,200 goodwill credit) | Large overdue, credit issued |
| salesforce.com | 1 | 1 | 0 | Clean payer |

All 11 schedules ended *Completely Billed*. Seven payments totalled 156,864.
