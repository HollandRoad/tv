from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tv_rights"
    tvmaze_countries: str = "FR,GB,US,BE,CH"
    ingest_schedule_hour: int = 6
    fuzzy_match_threshold: int = 85

    # Streaming platform adapter (JustWatch)
    # Provider IDs: nfx=Netflix, prv=Amazon Prime Video, dnp=Disney+,
    #               atp=Apple TV+, hbm=Max, par=Paramount+, pct=Peacock
    justwatch_providers: str = "nfx,prv,dnp"
    justwatch_countries: str = "FR,GB,US,BE,CH"

    @property
    def countries_list(self) -> list[str]:
        return [c.strip() for c in self.tvmaze_countries.split(",")]

    @property
    def justwatch_providers_list(self) -> list[str]:
        return [p.strip() for p in self.justwatch_providers.split(",") if p.strip()]

    @property
    def justwatch_countries_list(self) -> list[str]:
        return [c.strip() for c in self.justwatch_countries.split(",") if c.strip()]


settings = Settings()
