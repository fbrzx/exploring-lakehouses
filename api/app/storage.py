from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

try:  # pragma: no cover - optional dependency during linting/tests
    from pyspark.sql import DataFrame, SparkSession
    from pyspark.sql.functions import col
    from pyspark.sql.types import (
        StringType,
        StructField,
        StructType,
        TimestampType,
    )
except ImportError:  # pragma: no cover - Spark not available outside docker
    SparkSession = None  # type: ignore
    DataFrame = object  # type: ignore

    def col(name: str) -> str:  # type: ignore
        raise RuntimeError("pyspark is required for SparkCustomerStorage")

    StringType = StructField = StructType = TimestampType = object  # type: ignore

from .models import Customer


@dataclass
class CustomerRecord:
    id: str
    payload: Dict[str, Any]

    @classmethod
    def from_customer(cls, customer: Customer) -> "CustomerRecord":
        return cls(
            id=customer.id,
            payload=customer.model_dump(mode="json", exclude_none=True),
        )

    def to_customer(self) -> Customer:
        return Customer.model_validate(self.payload)


class SparkCustomerStorage:
    """Persist customer profiles in Parquet via Spark."""

    def __init__(self, spark_master: str, data_path: Path) -> None:
        if SparkSession is None:  # pragma: no cover - surface clear error outside spark environment
            raise RuntimeError("pyspark must be installed to use SparkCustomerStorage")
        self.data_path = Path(data_path)
        self.spark = (
            SparkSession.builder.master(spark_master)
            .appName("lakehouse-customer-api")
            .config("spark.sql.session.timeZone", "UTC")
            .getOrCreate()
        )
        self.schema = StructType(
            [
                StructField("id", StringType(), False),
                StructField("payload", StringType(), False),
                StructField("created_at", TimestampType(), False),
                StructField("updated_at", TimestampType(), True),
            ]
        )
        self.data_path.parent.mkdir(parents=True, exist_ok=True)

    def _load_frame(self) -> DataFrame:
        if self.data_path.exists():
            return self.spark.read.schema(self.schema).parquet(str(self.data_path))
        return self.spark.createDataFrame([], schema=self.schema)

    def _write_frame(self, frame: DataFrame) -> None:
        frame.write.mode("overwrite").parquet(str(self.data_path))

    @staticmethod
    def _row_to_customer(row: Any) -> Customer:
        data = json.loads(row["payload"])
        # Ensure latest timestamps are sourced from authoritative columns
        data["created_at"] = row["created_at"].isoformat()
        if row["updated_at"] is not None:
            data["updated_at"] = row["updated_at"].isoformat()
        return Customer.model_validate(data)

    def list_customers(self) -> List[Customer]:
        frame = self._load_frame()
        records = frame.orderBy(col("created_at").desc()).collect()
        return [self._row_to_customer(row) for row in records]

    def get_customer(self, customer_id: str) -> Optional[Customer]:
        frame = self._load_frame()
        match = frame.filter(col("id") == customer_id).limit(1).collect()
        if not match:
            return None
        return self._row_to_customer(match[0])

    def upsert_customer(self, customer: Customer) -> Customer:
        frame = self._load_frame()
        rows = [
            (
                row["id"],
                row["payload"],
                row["created_at"],
                row["updated_at"],
            )
            for row in frame.collect()
            if row["id"] != customer.id
        ]
        updated_frame = self.spark.createDataFrame(rows, schema=self.schema)
        payload = json.dumps(customer.model_dump(mode="json", exclude_none=True))
        new_row = self.spark.createDataFrame(
            [
                (
                    customer.id,
                    payload,
                    customer.created_at,
                    customer.updated_at,
                )
            ],
            schema=self.schema,
        )
        combined = updated_frame.unionByName(new_row)
        self._write_frame(combined)
        return customer

    def delete_customer(self, customer_id: str) -> bool:
        frame = self._load_frame()
        rows = frame.collect()
        filtered = [
            (
                row["id"],
                row["payload"],
                row["created_at"],
                row["updated_at"],
            )
            for row in rows
            if row["id"] != customer_id
        ]
        if len(filtered) == len(rows):
            return False
        updated = self.spark.createDataFrame(filtered, schema=self.schema)
        self._write_frame(updated)
        return True


class InMemoryCustomerStorage:
    def __init__(self) -> None:
        self._records: Dict[str, CustomerRecord] = {}

    def list_customers(self) -> List[Customer]:
        return [record.to_customer() for record in self._records.values()]

    def get_customer(self, customer_id: str) -> Optional[Customer]:
        record = self._records.get(customer_id)
        return record.to_customer() if record else None

    def upsert_customer(self, customer: Customer) -> Customer:
        self._records[customer.id] = CustomerRecord.from_customer(customer)
        return customer

    def delete_customer(self, customer_id: str) -> bool:
        return self._records.pop(customer_id, None) is not None

    def load(self, customers: Iterable[Customer]) -> None:
        for customer in customers:
            self.upsert_customer(customer)
