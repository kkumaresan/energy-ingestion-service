import json
import logging

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from src.config.settings import settings
from src.storage.influxdb_writer import InfluxDBWriter
from src.validation.schema import SensorMessage

logger = logging.getLogger(__name__)


class MQTTSubscriber:
    def __init__(self, writer: InfluxDBWriter) -> None:
        self._writer = writer
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.mqtt_client_id,
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        self._message_count = 0
        self._error_count = 0

    def _on_connect(self, client, userdata, flags, rc, properties=None) -> None:
        if rc == 0:
            logger.info("Connected to MQTT broker, subscribing to %s", settings.mqtt_topic)
            client.subscribe(settings.mqtt_topic, qos=1)
        else:
            logger.error("MQTT connection failed (rc=%s)", rc)

    def _on_disconnect(self, client, userdata, flags, rc, properties=None) -> None:
        logger.warning("Disconnected from MQTT broker (rc=%s)", rc)

    def _on_message(self, client, userdata, msg) -> None:
        try:
            payload = json.loads(msg.payload.decode())
            message = SensorMessage(**payload)
            self._writer.write(message)
            self._message_count += 1

            if self._message_count % 100 == 0:
                logger.info(
                    "Processed %d messages (%d errors)",
                    self._message_count,
                    self._error_count,
                )
        except json.JSONDecodeError:
            self._error_count += 1
            logger.error("Invalid JSON on topic %s", msg.topic)
        except ValidationError as e:
            self._error_count += 1
            logger.error("Validation error: %s", e)
        except Exception:
            self._error_count += 1
            logger.exception("Unexpected error processing message")

    def connect(self) -> None:
        logger.info("Connecting to MQTT broker %s:%s", settings.mqtt_host, settings.mqtt_port)
        self._client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=60)

    def run(self) -> None:
        """Blocking loop that processes MQTT messages."""
        self.connect()
        logger.info("Ingestion service running — waiting for messages...")
        self._client.loop_forever()

    def stop(self) -> None:
        self._client.disconnect()
        logger.info("MQTT subscriber stopped")
