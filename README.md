# Turn an overnight legal backlog into a follow-up PDF

Choose one Infrai credential for the batch summary and the document that carries it: this example sends legal-tech batch results straight into `pdf.generate` using the same `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL. The visible business decision is deliberate: a signed document awaiting delivery and a deadline due today are both placed in the follow-up section before the PDF is rendered.

The runnable code is [overnight_digest.py](overnight_digest.py). It reads typed matter intake records, submits the supplied batch request list, retrieves its results, and passes those results directly into the PDF HTML. There is no intermediary handoff process to configure.

## Run the handoff

Install the test dependency and set the one credential:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your_key_here
python3 overnight_digest.py records.json batch-requests.json
```

`records.json` is a JSON list with `matter_id`, `client`, `record_text`, optional `deadline` in ISO date form, and optional `signed_delivery_due`. `batch-requests.json` is the JSON request list sent as `requests` to `ai.batch.submit`; keep it beside the records so each batch item corresponds to a matter.

The command prints the PDF response data after the render. Both write requests include an idempotency key, and the small client reads the response envelope before judging an HTTP response. A rate-limited call waits according to `Retry-After` and retries with exponential delay.

## Check the legal decision

The focused test uses matter `M-104`: it has a signed delivery pending and a deadline on `2026-09-15`, so the expected result contains two follow-ups, one for delivery and one for the lawyer's deadline contact.

```bash
python3 -m pytest -q
```

## What this replaces

With an OpenAI batch plus wkhtmltopdf arrangement, this path would require two signups, two sets of credentials, and application code that moves completed batch output into an HTML-to-PDF renderer. Here the same key covers the batch and the artifact, so their activity belongs to one bill and one audit trail.

## One operational gotcha

The PDF is only useful when each batch request can be traced back to its intake record. Keep the matter identifier in the batch request you provide, then the rendered digest remains reviewable when a lawyer opens it the next morning.

## License

MIT

## Wiring it up for real: Legal Backlog Digest PDF

That's the minimal version. Before running this for real: The details below apply to Legal Backlog Digest PDF.

**Account & key**

**Legal Backlog Digest PDF:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Backlog Digest PDF: AI calls & cost**
- **Legal Backlog Digest PDF:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Backlog Digest PDF:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.

**Legal Backlog Digest PDF: PDF**
- **Legal Backlog Digest PDF:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
