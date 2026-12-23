"""One room: edit, history and comparisons."""

from fastapi import APIRouter

from pillowtest.api.deps import Db, Id, Owner
from pillowtest.api.routers.homes import RoomIn
from pillowtest.storage import homes, insights, measurements

router = APIRouter(prefix="/rooms/{room_id}", tags=["rooms"])


@router.put("")
def update_room(room_id: Id, body: RoomIn, db: Db, owner: Owner) -> dict:
    return homes.update_room(db, owner, room_id, body.name, body.is_bedroom)


@router.delete("", status_code=204)
def delete_room(room_id: Id, db: Db, owner: Owner) -> None:
    homes.delete_room(db, owner, room_id)


@router.get("/history")
def history(room_id: Id, db: Db, owner: Owner) -> list[dict]:
    return measurements.history(db, owner, room_id)


@router.get("/door-comparison")
def door_comparison(room_id: Id, db: Db, owner: Owner) -> dict:
    return insights.door_comparison(db, owner, room_id)


@router.get("/trend")
def trend(room_id: Id, db: Db, owner: Owner) -> dict:
    return insights.trend(db, owner, room_id)
