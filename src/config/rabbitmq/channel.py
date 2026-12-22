import os
from dataclasses import dataclass

from pika import Connection, ConnectionParameters, PlainCredentials
from pika.adapters.blocking_connection import BlockingChannel


@dataclass
class ChannelBuilder:
    host: str

    def build(self) -> BlockingChannel:
        connection = self._set_connection()
        return connection.channel()  # pyright: ignore[reportReturnType]

    def _set_connection(self):
        connection_params = self._set_channel_connection_parameters()
        return Connection(connection_params)

    def _set_channel_connection_parameters(self):
        return ConnectionParameters(
            host=self.host,
            credentials=PlainCredentials(
                username=os.environ["RABBITMQ_DEFAULT_USER"],
                password=os.environ["RABBITMQ_DEFAULT_PASSWORD"],
            ),
        )


def build_channel(host: str):
    return ChannelBuilder(host).build()
