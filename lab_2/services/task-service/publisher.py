import json, pika
from sqlalchemy.orm import Session
from common.events import QUEUE, worker
from common.runtime import request_id
from .database import engine
from .models import Outbox
from .config import settings
from .logging_config import log


def publish(channel, stop):
    channel.confirm_delivery()
    while not stop.is_set():
        with Session(engine) as db:
            event = db.query(Outbox).order_by(Outbox.created_at).first()
            if event:
                request_id.set(event.request_id)
                channel.basic_publish(
                    exchange="",
                    routing_key=QUEUE,
                    mandatory=True,
                    body=json.dumps(event.payload).encode(),
                    properties=pika.BasicProperties(
                        delivery_mode=2,
                        message_id=event.id,
                        correlation_id=event.request_id,
                        headers={"X-Request-ID": event.request_id},
                        content_type="application/json",
                    ),
                )
                log(f"TaskCreated confirmed {event.id}")
                db.delete(event)
                db.commit()
                continue
        channel.connection.process_data_events(time_limit=0.5)


lifespan = worker(settings, log, publish)
