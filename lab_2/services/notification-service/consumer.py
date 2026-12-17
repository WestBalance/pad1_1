from sqlalchemy.orm import Session
from common.events import QUEUE, worker
from common.runtime import request_id
from .database import engine
from .schemas import TaskCreated
from .logic import record
from .config import settings
from .logging_config import log


def consume(channel, stop):
    channel.basic_qos(prefetch_count=1)
    for method, props, body in channel.consume(QUEUE, inactivity_timeout=1):
        if stop.is_set():
            break
        if method:
            request_id.set(props.correlation_id or "-")
            event = TaskCreated.model_validate_json(body)
            with Session(engine) as db:
                record(db, event)
            channel.basic_ack(method.delivery_tag)
            log(f"TaskCreated processed {event.event_id}")


lifespan = worker(settings, log, consume)
