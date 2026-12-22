from dataclasses import asdict

from dotenv import load_dotenv

from src.config.db.cdc_settings import PostgresCDCSettings
from src.config.rabbitmq.channel import build_channel
from src.forwarder import forward_changes
from src.publish import Publisher
from src.utils.decoder import PgOutputDecoder
from src.utils.parser import stringify

load_dotenv("./.env")


def main() -> None:
    settings = PostgresCDCSettings.from_env()
    channel = build_channel(host="localhost")
    publisher = Publisher(channel=channel, queue="hello", exchange="")
    decoder = PgOutputDecoder()

    try:
        forward_changes(
            settings=settings,
            publisher=publisher,
            decoder=decoder,
            serialize=lambda change: stringify(asdict(change)),
        )
    except KeyboardInterrupt:
        print("Stopping CDC forwarder...")
    finally:
        if channel.is_open:
            channel.close()


if __name__ == "__main__":
    main()
