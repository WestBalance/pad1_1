from common.storage import get, save
from .models import Profile


def create(db, data):
    return db.get(Profile, str(data.id)) or save(
        db, Profile(**data.model_dump(mode="json"))
    )


def profile(db, user, patch=None):
    item = get(db, Profile, user)
    return save(db, item, patch) if patch else item
