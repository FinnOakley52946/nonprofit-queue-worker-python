import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.queue_worker import NonprofitJob, receipt_or_reminder


def test_donor_job_becomes_a_receipt_for_the_constituent():
    job = NonprofitJob("receipt-7", "donor_receipt", "donor-42")
    assert receipt_or_reminder(job) == "receipt:donor-42"


def test_volunteer_job_becomes_a_reminder():
    job = NonprofitJob("shift-7", "volunteer_reminder", "volunteer-9")
    assert receipt_or_reminder(job) == "reminder:volunteer-9"
