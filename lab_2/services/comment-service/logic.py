from fastapi import HTTPException
from common.runtime import call, owner, request_id
from common.storage import get, save, lock
from .config import settings
from .models import Comment


def check_parent(key, request):
    call(settings, f"{settings.task_url}/api/tasks/{key}", request=request)


def has_children(db, key):
    lock(db)
    return db.query(Comment).filter_by(task_id=str(key)).first() is not None


def accessible(db, key, user, request):
    item = get(db, Comment, key)
    owner(item.author_id, user)
    check_parent(item.task_id, request)
    return item


def create(db, data, user, request):
    lock(db)
    check_parent(data.task_id, request)
    item = Comment(author_id=user, **data.model_dump(mode="json"))
    return save(db, item)


def listing(db, key, request):
    check_parent(key, request)
    return (
        db.query(Comment).filter_by(task_id=str(key)).order_by(Comment.created_at).all()
    )


def remove(db, key, user, request):
    lock(db, exclusive=True)
    item = accessible(db, key, user, request)
    db.delete(item)
    db.commit()
