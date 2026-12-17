from sqlalchemy.dialects.sqlite import insert
from common.runtime import owner
from common.storage import get, save
from .models import Notification


def record(db, event):
    statement = insert(Notification).values(
        id=str(event.event_id),
        recipient_id=str(event.user_id),
        task_id=str(event.task_id),
        text=f"Создана задача «{event.title}»",
    )
    db.execute(statement.on_conflict_do_nothing(index_elements=["id"]))
    db.commit()


def listing(db, user):
    return (
        db.query(Notification)
        .filter_by(recipient_id=user)
        .order_by(Notification.created_at.desc())
        .all()
    )


def mark_read(db, key, user):
    item = get(db, Notification, key)
    owner(item.recipient_id, user)
    item.is_read = True
    return save(db, item)
