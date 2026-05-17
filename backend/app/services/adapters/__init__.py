from app.services.adapters.base import BaseAdapter, EPGEntry
from app.services.adapters.justwatch import JustWatchAdapter
from app.services.adapters.manual import ManualAdapter
from app.services.adapters.tvmaze import TVmazeAdapter

__all__ = ["BaseAdapter", "EPGEntry", "JustWatchAdapter", "ManualAdapter", "TVmazeAdapter"]
