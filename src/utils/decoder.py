import struct
from dataclasses import dataclass
from enum import Enum
from typing import Literal


class MessageType(Enum):
    BEGIN = b"B"
    COMMIT = b"C"
    RELATION = b"R"
    INSERT = b"I"
    UPDATE = b"U"
    DELETE = b"D"


class TupleMarker(Enum):
    KEY_ONLY = b"K"
    OLD_ROW = b"O"
    NEW_ROW = b"N"


class ColumnKind(Enum):
    NULL = b"n"
    UNCHANGED_TOAST = b"u"
    TEXT = b"t"


@dataclass(frozen=True)
class TableSchema:
    qualified_name: str
    column_names: list[str]


@dataclass(frozen=True)
class RowChange:
    operation: Literal["insert", "update", "delete"]
    table: str
    before: dict[str, str | None] | None = None
    after: dict[str, str | None] | None = None


class ByteCursor:
    def __init__(self, data: bytes) -> None:
        self._data = data
        self._offset = 0

    def read_byte(self) -> bytes:
        value = self._data[self._offset : self._offset + 1]
        self._offset += 1
        return value

    def read_uint16(self) -> int:
        (value,) = struct.unpack_from("!H", self._data, self._offset)
        self._offset += 2
        return value

    def read_uint32(self) -> int:
        (value,) = struct.unpack_from("!I", self._data, self._offset)
        self._offset += 4
        return value

    def read_cstring(self) -> str:
        null_index = self._data.index(b"\x00", self._offset)
        text = self._data[self._offset : null_index].decode("utf-8")
        self._offset = null_index + 1
        return text

    def read_text(self, length: int) -> str:
        text = self._data[self._offset : self._offset + length].decode("utf-8")
        self._offset += length
        return text

    def skip(self, byte_count: int) -> None:
        self._offset += byte_count


class PgOutputDecoder:
    def __init__(self) -> None:
        self._schemas_by_relation_id: dict[int, TableSchema] = {}

    def decode(self, payload: bytes) -> RowChange | None:
        if not payload:
            return None

        cursor = ByteCursor(payload)
        raw_type = cursor.read_byte()
        if raw_type not in MessageType._value2member_map_:
            return None

        message_type = MessageType(raw_type)
        if message_type is MessageType.RELATION:
            self._remember_schema(cursor)
            return None
        if message_type is MessageType.INSERT:
            return self._parse_insert(cursor)
        if message_type is MessageType.UPDATE:
            return self._parse_update(cursor)
        if message_type is MessageType.DELETE:
            return self._parse_delete(cursor)
        return None  # BEGIN and COMMIT carry no row data

    def _remember_schema(self, cursor: ByteCursor) -> None:
        relation_id = cursor.read_uint32()
        schema_name = cursor.read_cstring()
        table_name = cursor.read_cstring()
        cursor.skip(1)  # replica identity setting

        column_count = cursor.read_uint16()
        column_names = [self._read_column_name(cursor) for _ in range(column_count)]

        self._schemas_by_relation_id[relation_id] = TableSchema(
            qualified_name=f"{schema_name}.{table_name}",
            column_names=column_names,
        )

    @staticmethod
    def _read_column_name(cursor: ByteCursor) -> str:
        cursor.skip(1)  # key flags
        name = cursor.read_cstring()
        cursor.skip(4)  # Postgres data type OID
        cursor.skip(4)  # Postgres type modifier
        return name

    def _parse_insert(self, cursor: ByteCursor) -> RowChange:
        schema = self._schemas_by_relation_id[cursor.read_uint32()]
        cursor.read_byte()  # NEW_ROW marker
        after = self._read_row(cursor, schema.column_names)
        return RowChange(operation="insert", table=schema.qualified_name, after=after)

    def _parse_update(self, cursor: ByteCursor) -> RowChange:
        schema = self._schemas_by_relation_id[cursor.read_uint32()]
        marker = TupleMarker(cursor.read_byte())

        before = None
        if marker in (TupleMarker.KEY_ONLY, TupleMarker.OLD_ROW):
            before = self._read_row(cursor, schema.column_names)
            cursor.read_byte()  # NEW_ROW marker following old row

        after = self._read_row(cursor, schema.column_names)
        return RowChange(
            operation="update",
            table=schema.qualified_name,
            before=before,
            after=after,
        )

    def _parse_delete(self, cursor: ByteCursor) -> RowChange:
        schema = self._schemas_by_relation_id[cursor.read_uint32()]
        cursor.read_byte()  # KEY_ONLY or OLD_ROW marker
        before = self._read_row(cursor, schema.column_names)
        return RowChange(operation="delete", table=schema.qualified_name, before=before)

    @staticmethod
    def _read_row(cursor: ByteCursor, column_names: list[str]) -> dict[str, str | None]:
        column_count = cursor.read_uint16()
        row: dict[str, str | None] = {}

        for column_name in column_names[:column_count]:
            kind = ColumnKind(cursor.read_byte())
            if kind is ColumnKind.TEXT:
                length = cursor.read_uint32()
                row[column_name] = cursor.read_text(length)
            else:
                row[column_name] = None

        return row
