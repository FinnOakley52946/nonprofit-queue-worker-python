"""Process nonprofit work with a storefront operator's careful retry boundary."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class NonprofitJob:
    job_id: str
    kind: str
    constituent: str


def receipt_or_reminder(job: NonprofitJob) -> str:
    """Choose the observable action for one checkout-adjacent nonprofit job."""
    if job.kind == "donor_receipt":
        return f"receipt:{job.constituent}"
    if job.kind == "volunteer_reminder":
        return f"reminder:{job.constituent}"
    if job.kind == "campaign_report":
        return f"report:{job.constituent}"
    raise ValueError(f"unsupported nonprofit job: {job.kind}")


def run_once(infrai, queue: str, handle: Callable[[NonprofitJob], str]) -> list[str]:
    result = infrai.queue.consume(queue=queue, max_messages=3, visibility_timeout=30)
    messages = result.get("items") or []
    completed: list[str] = []
    for message in messages:
        payload = message.get("payload") or {}
        job = NonprofitJob(payload["job_id"], payload["kind"], payload["constituent"])
        handle(job)
        infrai.queue.ack(queue=queue, message_id=message["message_id"])
        completed.append(job.job_id)
    return completed


def seed_example(infrai, queue: str) -> dict:
    job = {"job_id": "receipt-1001", "kind": "donor_receipt", "constituent": "donor-42"}
    return infrai.queue.publish(queue=queue, payload=job)


if __name__ == "__main__":
    from infrai import infrai

    api = infrai()
    source = "nonprofit-jobs"
    dlq = "nonprofit-jobs-dlq"
    api.queue.create(name=dlq)
    api.queue.create(name=source, dead_letter_queue=dlq, max_retries=3)
    seed_example(api, source)
    print(run_once(api, source, receipt_or_reminder))
