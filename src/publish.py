from dataclasses import dataclass

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.exceptions import AMQPError


@dataclass
class Publisher:
    channel: BlockingChannel
    queue: str
    exchange: str = ""

    def __post_init__(self) -> None:
        self.set_queue()

    def publish(self, body: str) -> None:
        try:
            self.channel.basic_publish(
                exchange=self.exchange,
                routing_key=self.queue,
                body=body,
                properties=pika.BasicProperties(
                    delivery_mode=pika.DeliveryMode.Persistent,
                ),
            )
        except AMQPError as err:
            raise RuntimeError(f"Could not publish message {body}") from err

    def set_queue(self):
        return self.channel.queue_declare(self.queue, durable=True)
