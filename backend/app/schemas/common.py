from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer


def _as_utc_iso(value: datetime) -> str:
    """SQLite returns naive datetimes, so stamp them as UTC before they reach the browser."""
    return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).isoformat()


UTCDateTime = Annotated[datetime, PlainSerializer(_as_utc_iso, return_type=str)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
