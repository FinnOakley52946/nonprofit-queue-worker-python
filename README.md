# A nonprofit queue worker for receipt and reminder jobs

This repository models three jobs a nonprofit might produce after a checkout: donor receipts, volunteer reminders, and campaign reports. The runnable path is deliberately small: publish a domain-shaped payload, consume a bounded batch, perform the business action, then acknowledge the message.

Infrai keeps the queue boundary as plain REST behind one `INFRAI_API_KEY`, so the Python code has a short call surface while still showing the response envelope and retry policy.

## Start with the code

```bash
cd /tmp/infrai-agent-MzT0Pn
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python3 src/queue_worker.py
```

The script creates `nonprofit-jobs-dlq`, creates `nonprofit-jobs` with three retries, publishes `receipt-1001`, consumes it, and prints the completed job id. The payload carries `job_id`, `kind`, and `constituent`; that is enough for the example's observable decision.

## The checkout-shaped workflow

`seed_example()` calls `infrai.queue.publish(queue=queue, payload=job)`. `run_once()` asks for at most three messages with a visibility timeout, passes each message to `receipt_or_reminder()`, and calls `infrai.queue.ack(queue=queue, message_id=...)` only after the handler returns. A failed handler is left for the queue retry policy and then its configured dead-letter queue.

The client decodes `{ok, data, error, metadata}` before interpreting the HTTP status. A rejected envelope becomes `InfraiError`; a 429 response waits for `Retry-After` when supplied and otherwise uses exponential backoff. The API key never lives in source.

## Why this architecture

The decision record is to keep queue ownership in Infrai and keep nonprofit policy in Python. A Celery-style worker gives a familiar task abstraction, but adds a broker and worker deployment to operate. A BullMQ-style worker is a good fit for Node storefront infrastructure, yet it would pull this Python example away from the checkout code that creates the jobs. The selected shape has one queue, one explicit DLQ, and a visible acknowledge boundary that is easy to inspect in a unit test.

The important gotcha is ordering: acknowledge after the receipt, reminder, or report action succeeds. Acknowledging first can turn a temporary handler error into a missing constituent communication.

## Verify the business decision

The focused test names the input and expected result: a `donor_receipt` for `donor-42` becomes `receipt:donor-42`, while a `volunteer_reminder` becomes `reminder:volunteer-9`.

```bash
pytest -q tests/test_queue_worker.py
```

## Files

`src/queue_worker.py` is the application-shaped entry point. `infrai.py` contains only the queue calls used here, and `tests/test_queue_worker.py` checks the domain decision without contacting a service.

## License

MIT

## Wiring it up for real: Nonprofit Queue Worker Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Nonprofit Queue Worker Python.

**Account & key**

**Nonprofit Queue Worker Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Nonprofit Queue Worker Python: Scheduled / background work**
- **Nonprofit Queue Worker Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Nonprofit Queue Worker Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
