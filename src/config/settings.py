from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "INGESTION_"}

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_client_id: str = "energy-ingestion-service"
    mqtt_topic: str = "factory/+/machines/+/power"

    influxdb_url: str = "http://localhost:8086"
    influxdb_token: str = "energy-dev-token-2026"
    influxdb_org: str = "energy-platform"
    influxdb_bucket: str = "energy_data"

    batch_size: int = 50
    flush_interval_ms: int = 5000


settings = Settings()
