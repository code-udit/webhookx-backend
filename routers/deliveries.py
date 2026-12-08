from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Delivery, DeliveryLog, User, Webhook
from routers.auth import get_current_user

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def get_deliveries(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    user = db.query(User).filter(User.email == current_user).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    deliveries = db.query(Delivery, Webhook).join(Webhook).filter(
        Webhook.user_id == user.id
    ).all()

    result = []

    for d, w in deliveries:
        result.append({
            "id": d.id,
            "status": d.status,
            "attempt_count": d.attempt_count,
            "webhook_url": w.target_url,
            "next_retry_at": d.next_retry_at,   # set while status is "retrying"
            "delivered_at": d.delivered_at,
            "created_at": d.created_at
        })

    return result


@router.get("/logs")
def get_delivery_logs(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    user = db.query(User).filter(User.email == current_user).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    logs = db.query(DeliveryLog, Delivery, Webhook)\
        .join(Delivery, DeliveryLog.delivery_id == Delivery.id)\
        .join(Webhook, Delivery.webhook_id == Webhook.id)\
        .filter(Webhook.user_id == user.id)\
        .order_by(DeliveryLog.id.desc())\
        .all()

    result = []

    for log, delivery, webhook in logs:
        result.append({
            "id": log.id,
            "delivery_id": delivery.id,
            "status": delivery.status,
            "attempt_count": delivery.attempt_count,
            "webhook_url": webhook.target_url,
            # what happened in this one attempt
            "attempt_number": log.attempt_number,
            "response_code": log.response_code,
            "response_body": log.response_body,
            "latency_ms": log.latency_ms,
            "attempted_at": log.attempted_at
        })

    return result


@router.get("/stats")
def get_delivery_stats(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    user = db.query(User).filter(User.email == current_user).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # how many deliveries are in each status (only this user's webhooks)
    rows = db.query(Delivery.status, func.count(Delivery.id))\
        .select_from(Delivery)\
        .join(Webhook, Delivery.webhook_id == Webhook.id)\
        .filter(Webhook.user_id == user.id)\
        .group_by(Delivery.status)\
        .all()

    by_status = {status: count for status, count in rows}

    total = sum(by_status.values())
    successful = by_status.get("success", 0)
    failed = by_status.get("dead", 0)   # retries exhausted -> DLQ
    in_progress = by_status.get("pending", 0) + by_status.get("retrying", 0)

    # success rate is calculated on finished deliveries only
    finished = successful + failed
    success_rate = round(successful / finished * 100, 1) if finished else 0.0

    # average latency of attempts that got an HTTP response
    avg_latency = db.query(func.avg(DeliveryLog.latency_ms))\
        .select_from(DeliveryLog)\
        .join(Delivery, DeliveryLog.delivery_id == Delivery.id)\
        .join(Webhook, Delivery.webhook_id == Webhook.id)\
        .filter(Webhook.user_id == user.id, DeliveryLog.response_code > 0)\
        .scalar()

    return {
        "total_deliveries": total,
        "successful": successful,
        "failed": failed,
        "in_progress": in_progress,
        "success_rate": success_rate,
        "average_latency_ms": round(float(avg_latency)) if avg_latency is not None else 0,
        "by_status": by_status
    }