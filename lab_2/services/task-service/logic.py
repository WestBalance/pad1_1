from fastapi import HTTPException
from common.runtime import call, owner, request_id
from common.storage import get, save, lock
from .config import settings
from .models import Task
from uuid import uuid4
from .models import Outbox


def check_parent(key, request):
    call(settings, f"{settings.project_url}/api/projects/{key}", request=request)


def has_children(db, key):
    lock(db)
    return db.query(Task).filter_by(project_id=str(key)).first() is not None


def accessible(db, key, user, request):
    item = get(db, Task, key)
    check_parent(item.project_id, request)
    return item


def create(db, data, user, request):
    lock(db)
    check_parent(data.project_id, request)
    item = Task(**data.model_dump(mode="json"))

    db.add(item)
    db.flush()
    event = dict(
        type="TaskCreated",
        event_id=str(uuid4()),
        task_id=item.id,
        title=item.title,
        project_id=item.project_id,
        user_id=user,
    )
    db.add(Outbox(id=event["event_id"], payload=event, request_id=request_id.get()))
    return save(db, item)


def listing(db, key, request):
    check_parent(key, request)
    return db.query(Task).filter_by(project_id=str(key)).order_by(Task.created_at).all()


def remove(db, key, user, request):
    lock(db, exclusive=True)
    item = accessible(db, key, user, request)
    if call(
        settings,
        f"{settings.comment_url}/internal/comments/exists/task/{key}",
        private=True,
    ).json():
        raise HTTPException(409, "Remove comments first")
    db.delete(item)
    db.commit()
