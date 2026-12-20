from __future__ import annotations

from app.core.config import settings
from app.services.data_service import DataService
from app.services.forecast_service import ForecastService
from app.services.hotspot_service import HotspotService
from app.services.model_service import ModelService
from app.services.realtime_hub import RealtimeHub
from app.services.sync_service import SyncService
from app.services.traffic_service import TrafficService
from app.services.weather_service import WeatherService


class AppState:
    def __init__(self) -> None:
        self.data_service = DataService(settings)
        self.model_service = ModelService(settings)
        self.forecast_service = ForecastService(settings)
        self.hotspot_service = HotspotService(settings)
        self.weather_service = WeatherService()
        self.traffic_service = TrafficService()
        self.sync_service = SyncService(settings)
        self.realtime_hub = RealtimeHub()

    def startup(self) -> None:
        self.data_service.load()
        self.model_service.load()


app_state = AppState()
