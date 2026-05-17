from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, time


@dataclass
class EPGEntry:
    raw_title: str
    channel: str
    air_date: date
    country: str
    platform_type: str
    source: str
    air_time: time | None = None


class BaseAdapter(ABC):
    source_name: str

    @abstractmethod
    async def fetch_entries(self, for_date: date, **kwargs) -> list[EPGEntry]:
        ...
