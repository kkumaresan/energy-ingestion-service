from pydantic import BaseModel, field_validator


class Metrics(BaseModel):
    power_kw: float
    voltage: float | None = None
    current: float | None = None
    power_factor: float | None = None
    temperature: float | None = None
    pressure: float | None = None
    flow_rate: float | None = None

    @field_validator("power_kw")
    @classmethod
    def power_non_negative(cls, v: float) -> float:
        if v < 0:
            raise ValueError("power_kw must be >= 0")
        return v


class SensorMessage(BaseModel):
    factory_id: str
    machine_id: str
    machine_type: str | None = None
    timestamp: str
    metrics: Metrics
    status: str | None = None
