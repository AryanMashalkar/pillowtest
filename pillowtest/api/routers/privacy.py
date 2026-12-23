"""Export and erase the caller's data."""

from fastapi import APIRouter

from pillowtest.api.deps import Db, Owner
from pillowtest.storage import privacy

router = APIRouter(prefix="/my-data", tags=["privacy"])


@router.get("")
def export(db: Db, owner: Owner) -> dict:
    return privacy.export_all(db, owner)


@router.delete("")
def erase(db: Db, owner: Owner) -> dict:
    return {"deleted": privacy.delete_all(db, owner)}
