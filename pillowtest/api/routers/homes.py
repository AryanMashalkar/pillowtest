"""Homes, their rooms, ranking and reminders."""

from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict

from pillowtest.api.deps import Db, Id, Owner
from pillowtest.storage import homes, insights

router = APIRouter(tags=["homes"])


class HomeIn(BaseModel):
    name: str
    model_config = ConfigDict(json_schema_extra={"examples": [{"name": "Grandma's flat"}]})


class RoomIn(BaseModel):
    name: str
    is_bedroom: bool = True
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"name": "Back bedroom", "is_bedroom": True}]}
    )


@router.post("/homes", status_code=201)
def create_home(body: HomeIn, db: Db, owner: Owner) -> dict:
    return homes.add_home(db, owner, body.name)


@router.get("/homes")
def list_homes(db: Db, owner: Owner) -> list[dict]:
    return homes.list_homes(db, owner)


@router.put("/homes/{home_id}")
def rename_home(home_id: Id, body: HomeIn, db: Db, owner: Owner) -> dict:
    return homes.rename_home(db, owner, home_id, body.name)


@router.delete("/homes/{home_id}", status_code=204)
def delete_home(home_id: Id, db: Db, owner: Owner) -> None:
    homes.delete_home(db, owner, home_id)


@router.post("/homes/{home_id}/rooms", status_code=201)
def create_room(home_id: Id, body: RoomIn, db: Db, owner: Owner) -> dict:
    return homes.add_room(db, owner, home_id, body.name, body.is_bedroom)


@router.get("/homes/{home_id}/rooms")
def list_rooms(home_id: Id, db: Db, owner: Owner) -> list[dict]:
    return homes.list_rooms(db, owner, home_id)


@router.get("/homes/{home_id}/ranking")
def ranking(home_id: Id, db: Db, owner: Owner) -> list[dict]:
    return insights.rank_rooms(db, owner, home_id)


@router.get("/reminders")
def reminders(db: Db, owner: Owner, every_days: Annotated[int, Query(ge=1, le=3650)] = 180
              ) -> list[dict]:
    return insights.reminders(db, owner, every_days)
