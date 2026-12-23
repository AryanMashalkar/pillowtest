"""Read or delete one stored measurement."""

from fastapi import APIRouter

from pillowtest.api.deps import Db, Id, Owner
from pillowtest.storage import measurements

router = APIRouter(prefix="/measurements", tags=["measurements"])


@router.get("/{measurement_id}")
def get_measurement(measurement_id: Id, db: Db, owner: Owner) -> dict:
    return measurements.get(db, owner, measurement_id)


@router.delete("/{measurement_id}", status_code=204)
def delete_measurement(measurement_id: Id, db: Db, owner: Owner) -> None:
    measurements.delete(db, owner, measurement_id)
