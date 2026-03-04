import logging
from datetime import datetime

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

from src.config.settings import settings
from src.validation.schema import SensorMessage

logger = logging.getLogger(__name__)


class InfluxDBWriter:
    def __init__(self) -> None:
        self._client = InfluxDBClient(
            url=settings.influxdb_url,
            token=settings.influxdb_token,
            org=settings.influxdb_org,
        )
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
        self._bucket = settings.influxdb_bucket
        self._org = settings.influxdb_org

    def write(self, message: SensorMessage) -> None:
        try:
            raw = message.timestamp.removesuffix("Z")
            ts = datetime.fromisoformat(raw)
        except ValueError:
            logger.error("Invalid timestamp: %s", message.timestamp)
            return

        # Write power metrics
        power_point = (
            Point("machine_power")
            .tag("factory_id", message.factory_id)
            .tag("machine_id", message.machine_id)
        )
        if message.machine_type:
            power_point = power_point.tag("machine_type", message.machine_type)

        power_point = power_point.field("power_kw", message.metrics.power_kw)

        if message.metrics.voltage is not None:
            power_point = power_point.field("voltage", message.metrics.voltage)
        if message.metrics.current is not None:
            power_point = power_point.field("current", message.metrics.current)
        if message.metrics.power_factor is not None:
            power_point = power_point.field("power_factor", message.metrics.power_factor)
        if message.metrics.temperature is not None:
            power_point = power_point.field("temperature", message.metrics.temperature)
        if message.metrics.pressure is not None:
            power_point = power_point.field("pressure", message.metrics.pressure)
        if message.metrics.flow_rate is not None:
            power_point = power_point.field("flow_rate", message.metrics.flow_rate)

        power_point = power_point.time(ts, WritePrecision.S)

        self._write_api.write(bucket=self._bucket, org=self._org, record=power_point)

        # Write machine status separately
        if message.status:
            status_point = (
                Point("machine_status")
                .tag("factory_id", message.factory_id)
                .tag("machine_id", message.machine_id)
                .field("state", message.status)
                .time(ts, WritePrecision.S)
            )
            if message.machine_type:
                status_point = status_point.tag("machine_type", message.machine_type)
            self._write_api.write(bucket=self._bucket, org=self._org, record=status_point)

        logger.debug("Wrote data for %s to InfluxDB", message.machine_id)

    def close(self) -> None:
        self._write_api.close()
        self._client.close()
        logger.info("InfluxDB writer closed")
