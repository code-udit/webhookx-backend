# WebhookX Backend

### 👨‍💻 Developed By

**Udit U Gunagi**

A scalable webhook delivery engine built with FastAPI, PostgreSQL, Redis, and Celery that supports asynchronous webhook delivery, retry mechanisms, dead letter queues, logging, and delivery analytics.

---

## 🔗 Links

### ⚙️ Backend Repository
https://github.com/code-udit/webhookx-backend.git

---

## 🚀 Overview

WebhookX Backend is the core engine responsible for:

- Managing webhook registrations
- Receiving events
- Processing asynchronous deliveries
- Retrying failed deliveries
- Logging delivery attempts
- Handling dead letter queues
- Providing analytics APIs

The system is designed for reliability, scalability, and production-grade webhook processing.

---

## 🛠 Tech Stack

- FastAPI
- PostgreSQL
- SQLAlchemy
- Redis
- Celery
- JWT Authentication
- Python 3.11

---

## 🧱 System Architecture

```text
Client → FastAPI → PostgreSQL
                ↓
             Redis Queue
                ↓
           Celery Workers
                ↓
        External Webhook URLs
````

---

## 📁 Project Structure

```bash
webhookx-backend/
│
├── routers/
│   ├── auth.py
│   ├── webhook.py
│   ├── event.py
│   └── deliveries.py
│
├── celery_app.py
├── config.py
├── database.py
├── models.py
├── tasks.py
├── main.py
└── requirements.txt
```

---

## ✨ Features

### 🔐 Authentication

* User Registration
* User Login
* JWT Authentication
* Password Hashing
* Protected APIs

### 🔗 Webhook Management

* Create Webhooks (per event type)
* Delete Webhooks
* List User Webhooks
* Secret Key Generation

### ⚡ Event Processing

* Event Ingestion API (JWT protected)
* Event Storage
* Async Delivery Queue
* Multi-Webhook Dispatching (only the user's own active webhooks)

### 🚚 Delivery Engine

* HTTP POST Delivery
* Background Processing
* Response Tracking
* Latency Measurement

### 🔄 Retry Logic

Exponential Backoff Retry Strategy:

| Attempt | Delay             |
| ------- | ----------------- |
| 1       | 30 Seconds        |
| 2       | 2 Minutes         |
| 3       | 10 Minutes        |
| 4       | 30 Minutes        |
| 5       | Dead Letter Queue |

A delivery is tried 5 times in total. Only `2xx` responses count as success; `4xx`/`5xx` responses and network errors are retried.

### ☠️ Dead Letter Queue

* Store Permanently Failed Deliveries
* Retry Failed Jobs Manually
* Failure Tracking

### 📊 Logging & Metrics

* Delivery Logs
* Success Rate
* Failed Deliveries
* Average Latency
* Delivery Analytics

---

## 🗄 Database Schema

### users

| Column        | Type     |
| ------------- | -------- |
| id            | Integer  |
| email         | String   |
| password_hash | String   |
| created_at    | DateTime |

### webhooks

| Column     | Type     |
| ---------- | -------- |
| id         | Integer  |
| user_id    | Integer  |
| target_url | String   |
| event_type | String   |
| secret_key | String   |
| is_active  | Boolean  |
| created_at | DateTime |

### events

| Column     | Type     |
| ---------- | -------- |
| id         | Integer  |
| event_type | String   |
| payload    | JSON     |
| created_at | DateTime |

### deliveries

| Column        | Type     |
| ------------- | -------- |
| id            | Integer  |
| webhook_id    | Integer  |
| event_id      | Integer  |
| status        | String   |
| attempt_count | Integer  |
| next_retry_at | DateTime |
| delivered_at  | DateTime |
| created_at    | DateTime |

### delivery_logs

| Column         | Type     |
| -------------- | -------- |
| id             | Integer  |
| delivery_id    | Integer  |
| attempt_number | Integer  |
| response_code  | Integer  |
| response_body  | Text     |
| latency_ms     | Integer  |
| attempted_at   | DateTime |

---

## ⚙️ Environment Variables

Set these environment variables (the app reads them from the environment).

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/webhookx
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REDIS_URL=redis://localhost:6379/0
```

---

## 📦 Installation

### 1. Clone Repository

```bash
git clone https://github.com/code-udit/webhookx-backend.git
cd webhookx-backend
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

### 3. Activate Environment

#### Windows

```bash
venv\Scripts\activate
```

#### Mac/Linux

```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## ▶️ Run Application

### Start FastAPI Server

```bash
uvicorn main:app --reload
```

Application runs on:

```bash
http://localhost:8000
```

---

## ⚡ Run Celery Worker

```bash
celery -A tasks worker --loglevel=info
```

---

## 📡 API Endpoints

All endpoints except `/auth/register` and `/auth/login` need a JWT: `Authorization: Bearer <token>`

### Authentication

| Method | Endpoint       | Description                  |
| ------ | -------------- | ---------------------------- |
| POST   | /auth/register | Create a user                |
| POST   | /auth/login    | Get a JWT access token       |
| GET    | /auth/me       | Current user                 |

### Webhooks

| Method | Endpoint                                      | Description                                   |
| ------ | --------------------------------------------- | --------------------------------------------- |
| POST   | /webhook/create?url=...&event_type=default    | Create a webhook (`event_type` is optional)   |
| GET    | /webhook/list                                 | List my webhooks                              |
| DELETE | /webhook/delete/{webhook_id}                  | Delete a webhook and its deliveries           |
| GET    | /webhook/dlq                                  | Dead letter queue (deliveries that gave up)   |
| POST   | /webhook/retry/{delivery_id}                  | Manually retry a dead delivery                |

### Events

| Method | Endpoint      | Description                                                        |
| ------ | ------------- | ------------------------------------------------------------------ |
| POST   | /event/create | Send an event: `{"event_type": "...", "payload": {...}}`           |

### Deliveries

| Method | Endpoint          | Description                                                   |
| ------ | ----------------- | ------------------------------------------------------------- |
| GET    | /deliveries/      | All deliveries with status, attempts and next retry time      |
| GET    | /deliveries/logs  | Every attempt: response code, body, latency, time             |
| GET    | /deliveries/stats | Success rate, failed count, average latency, counts by status |

---

## 🔄 Delivery Workflow

1. User registers webhook
2. Authenticated event is received and matched to the user's active webhooks with the same event type
3. One delivery job is created per matching webhook
4. Celery worker processes job
5. Webhook POST request sent
6. Response logged
7. Retry scheduled if failed
8. Final failure moved to DLQ

---

## 👨‍💻 Author

Developed by **Udit U Gunagi**