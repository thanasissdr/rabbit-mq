import os
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True)
class PostgresCDCSettings:
    database: str
    username: str
    password: str
    host: str = "postgres"
    port: int = 5432
    replication_slot: str = "cdc_slot"
    publication: str = "cdc_pub"

    @classmethod
    def from_env(cls) -> Self:
        return cls(
            database=os.getenv("POSTGRES_DB", "postgres"),
            username=os.getenv("POSTGRES_USER", "postgres"),
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            replication_slot=os.getenv("POSTGRES_REPLICATION_SLOT", "cdc_slot"),
            publication=os.getenv("POSTGRES_PUBLICATION", "cdc_pub"),
        )
