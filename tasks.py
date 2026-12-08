from celery_app import celery
import requests
import time
from database import SessionLocal
from models import Delivery, DeliveryLog, Webhook, Event
from datetime import datetime, timedelta

# wait time before each retry: 30s, 2min, 10min, 30min
RETRY_DELAYS = [30, 120, 600, 1800]


@celery.task(bind=True, max_retries=4)
def send_webhook(self, delivery_id):
    db = SessionLocal()

    try:
        delivery = db.query(Delivery).filter(Delivery.id == delivery_id).first()

        if not delivery:
            print("Delivery not found:", delivery_id)
            return

        webhook = db.query(Webhook).filter(Webhook.id == delivery.webhook_id).first()
        event = db.query(Event).filter(Event.id == delivery.event_id).first()

        if not webhook or not event or not webhook.is_active:
            delivery.status = "cancelled"
            db.commit()
            return

        status_code = 0
        body = ""
        ok = False
        start = time.time()

        try:
            response = requests.post(webhook.target_url, json=event.payload, timeout=5)
            status_code = response.status_code
            body = response.text[:200]
            ok = 200 <= status_code < 300
        except Exception as e:
            body = str(e)[:200]

        latency = int((time.time() - start) * 1000)

        delivery.attempt_count += 1

        log = DeliveryLog(
            delivery_id=delivery.id,
            attempt_number=delivery.attempt_count,
            response_code=status_code,
            response_body=body,
            latency_ms=latency
        )
        db.add(log)

        # success
        if ok:
            delivery.status = "success"
            delivery.delivered_at = datetime.utcnow()
            delivery.next_retry_at = None
            db.commit()
            print("Sent:", webhook.target_url, status_code)
            return

        # failed and no retries left
        if self.request.retries >= self.max_retries:
            delivery.status = "dead"
            delivery.next_retry_at = None
            db.commit()
            print("Moved to DLQ:", webhook.target_url)
            return

        # failed, retry later
        delay = RETRY_DELAYS[self.request.retries]
        delivery.status = "retrying"
        delivery.next_retry_at = datetime.utcnow() + timedelta(seconds=delay)
        db.commit()

        raise self.retry(countdown=delay)

    finally:
        db.close()