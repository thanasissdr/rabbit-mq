from dataclasses import dataclass
from typing import Any

from pika.adapters.blocking_connection import BlockingChannel

from src.utils.parser import parse_bytes


@dataclass
class Subscriber:
    channel: BlockingChannel
    queue: str

    def __post_init__(self) -> None:
        self.channel.queue_declare(self.queue, durable=True)

    def consume(self):
        return self.channel.basic_consume(
            queue=self.queue,
            on_message_callback=self._callback,
            auto_ack=False,
        )

    def _callback(self, ch: BlockingChannel, method, properties, body: bytes) -> None:
        try:
            decoded_body: Any = parse_bytes(body)
            print(decoded_body)
        except Exception:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            raise
        else:
            ch.basic_ack(delivery_tag=method.delivery_tag)
