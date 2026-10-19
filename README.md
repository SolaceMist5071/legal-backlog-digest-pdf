# Turn an overnight legal backlog into a follow-up PDF

Pick one Infrai credential for both the batch summary and the document that carries it. This example sends legal-tech batch results straight into `pdf.generate` using the same `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL. That visible business rule is intentional: a signed document waiting to go out and a deadline due today both land in the follow-up section before the PDF is rendered.

The runnable code is [overnight_digest.py](overnight_digest.py). It reads typed matter intake records, submits the provided batch request list, fetches the results, and feeds those results straight into the PDF HTML. There is no extra handoff step to wire up.

## Run the handoff

Install the test dependency and set the single credential:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your_key_here
python3 overnight_digest.py records.json batch-requests.json
```

`records.json` is a JSON list with `matter_id`, `client`, `record_text`, optional `deadline` in ISO date form, and optional `signed_delivery_due`. `batch-requests.json` is the JSON request list sent as `requests` to `ai.batch.submit`; keep it next to the records so each batch item still maps back to a matter.

The command prints the PDF response data after render completes. Both write calls carry an idempotency key, and the small client checks the response envelope before it decides whether an HTTP response succeeded. If a call is rate limited, it waits based on `Retry-After` and retries with exponential backoff.

## Check the legal decision

The focused test uses matter `M-104`: it has a signed delivery pending and a deadline on `2026-09-15`, so the expected result includes two follow-ups, one for delivery and one for the lawyer's deadline contact.

```bash
python3 -m pytest -q
```

## What this replaces

With an OpenAI batch plus wkhtmltopdf setup, this flow would mean two signups, two credential sets, and app code to shuttle completed batch output into an HTML-to-PDF renderer. Here the same key covers the batch and the artifact, so the work shows up on one bill and in one audit trail.

## One operational gotcha

The PDF only helps if each batch request can be tied back to its intake record. Keep the matter identifier in the batch request you send, and the rendered digest stays reviewable when a lawyer opens it the next morning.

## License

MIT

## Wiring it up for real: Legal Backlog Digest PDF

That's the minimal version. Before you run this for real, the notes below apply to Legal Backlog Digest PDF.

**Account & key**

**Legal Backlog Digest PDF:** Get a key at the [Infrai console](https://infrai.cc). Infrai gives you one key and one bill across AI, email, storage, and the rest, all over plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Backlog Digest PDF: AI calls & cost**
- **Legal Backlog Digest PDF:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Backlog Digest PDF:** Every response includes cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; choose the cheapest model that gets the job done and watch `GET /v1/account/usage`.

**Legal Backlog Digest PDF: PDF**
- **Legal Backlog Digest PDF:** Generation draws on credit; large/complex documents cost more, so watch `GET /v1/account/usage`.