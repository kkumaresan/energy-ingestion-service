import logging
import signal
import sys
import time

from src.storage.influxdb_writer import InfluxDBWriter
from src.subscribers.mqtt_subscriber import MQTTSubscriber

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("Starting energy-ingestion-service")

    writer = InfluxDBWriter()
    subscriber = MQTTSubscriber(writer)

    def handle_signal(signum, frame):
        logger.info("Received signal %s, shutting down...", signum)
        subscriber.stop()
        writer.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Retry connection to allow InfluxDB to start up
    max_retries = 30
    for attempt in range(max_retries):
        try:
            subscriber.run()
            break
        except ConnectionRefusedError:
            logger.warning(
                "Connection refused (attempt %d/%d), retrying in 2s...",
                attempt + 1,
                max_retries,
            )
            time.sleep(2)
    else:
        logger.error("Failed to connect after %d attempts", max_retries)
        sys.exit(1)


if __name__ == "__main__":
    main()
