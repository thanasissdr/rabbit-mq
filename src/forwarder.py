import select
from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any

import psycopg2
from psycopg2.extras import LogicalReplicationConnection

from src.config.db.cdc_settings import PostgresCDCSettings
from src.publish import Publisher
from src.utils.decoder import PgOutputDecoder, RowChange


@contextmanager
def open_replication_cursor(settings: PostgresCDCSettings) -> Generator[Any]:
    connection = psycopg2.connect(
        dbname=settings.database,
        user=settings.username,
        password=settings.password,
        host=settings.host,
        port=settings.port,
        connection_factory=LogicalReplicationConnection,
    )
    cursor = connection.cursor()
    try:
        cursor.start_replication(
            slot_name=settings.replication_slot,
            decode=False,
            options={
                "proto_version": "1",
                "publication_names": settings.publication,
            },
        )
        yield cursor
    finally:
        cursor.close()
        connection.close()


def forward_changes(
    settings: PostgresCDCSettings,
    publisher: Publisher,
    decoder: PgOutputDecoder,
    serialize: Callable[[RowChange], str],
) -> None:
    with open_replication_cursor(settings) as cursor:
        while True:
            frame = cursor.read_message()
            if frame is None:
                select.select([cursor], [], [], 1.0)
                continue

            row_change = decoder.decode(frame.payload)
            if row_change is not None:
                publisher.publish(serialize(row_change))

            cursor.send_feedback(flush_lsn=frame.data_start)
