from datetime import date, time

import httpx

from app.services.adapters.base import BaseAdapter, EPGEntry


class TVmazeAdapter(BaseAdapter):
    source_name = "tvmaze"

    async def fetch_entries(self, for_date: date, *, country: str = "FR") -> list[EPGEntry]:
        url = f"https://api.tvmaze.com/schedule?country={country}&date={for_date.isoformat()}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
            except Exception:
                return []

        entries = []
        for item in data:
            show = item.get("show") or {}
            network = show.get("network") or item.get("network") or {}
            channel = network.get("name", "Unknown")
            title = show.get("name") or item.get("name", "")
            airdate_str = item.get("airdate", "")
            airtime_str = item.get("airtime", "")

            if not title or not airdate_str:
                continue

            try:
                air_date = date.fromisoformat(airdate_str)
            except ValueError:
                continue

            air_time = None
            if airtime_str:
                try:
                    air_time = time.fromisoformat(airtime_str)
                except ValueError:
                    pass

            entries.append(EPGEntry(
                raw_title=title,
                channel=channel,
                air_date=air_date,
                air_time=air_time,
                country=country,
                platform_type="tv",
                source=self.source_name,
            ))

        return entries
