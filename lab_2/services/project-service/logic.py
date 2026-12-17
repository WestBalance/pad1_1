from fastapi import HTTPException
from common.runtime import call, owner, request_id
from common.storage import get, save, lock
from .config import settings
from .models import Project


def accessible(db, key, user, request):
    item = get(db, Project, key)
    owner(item.owner_id, user)
    return item


def create(db, data, user, request):
    item = Project(owner_id=user, **data.model_dump(mode="json"))
    return save(db, item)


def listing(db, key, request):
    return (
        db.query(Project)
        .filter_by(owner_id=str(key))
        .order_by(Project.created_at)
        .all()
    )


def remove(db, key, user, request):
    lock(db, exclusive=True)
    item = accessible(db, key, user, request)
    if call(
        settings,
        f"{settings.task_url}/internal/tasks/exists/project/{key}",
        private=True,
    ).json():
        raise HTTPException(409, "Remove tasks first")
    db.delete(item)
    db.commit()
