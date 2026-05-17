from datetime import date

from app.services.adapters.base import BaseAdapter, EPGEntry


class ManualAdapter(BaseAdapter):
    """Adapter for pre-built entries — useful for testing and manual bulk imports."""
    source_name = "manual"

    def __init__(self, entries: list[EPGEntry]) -> None:
        self._entries = entries

    async def fetch_entries(self, for_date: date, **kwargs) -> list[EPGEntry]:
        return self._entries
