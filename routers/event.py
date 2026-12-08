from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Event, Webhook, Delivery, User
from routers.auth import get_current_user
from tasks import send_webhook
from pydantic import BaseModel

router = APIRouter()


class EventRequest(BaseModel):
    event_type: str
    payload: dict


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/create")
def create_event(
    data: EventRequest,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)   # events now need a login token
):
    user = db.query(User).filter(User.email == current_user).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 1. Save event
    event = Event(
        event_type=data.event_type,
        payload=data.payload
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    # 2. Find matching webhooks: only THIS user's, active ones, same event type
    webhooks = db.query(Webhook).filter(
        Webhook.user_id == user.id,
        Webhook.event_type == data.event_type,
        Webhook.is_active.is_(True)
    ).all()

    # 3. Create delivery jobs
    deliveries = []

    for webhook in webhooks:
        delivery = Delivery(
            webhook_id=webhook.id,
            event_id=event.id,
            status="pending"
        )
        db.add(delivery)
        deliveries.append(delivery)

    # commit first, so the worker can find these rows
    db.commit()

    # 4. Send jobs to celery
    for delivery in deliveries:
        send_webhook.delay(delivery.id)

    return {
        "message": "Event processed",
        "matched_webhooks": len(webhooks)
    }