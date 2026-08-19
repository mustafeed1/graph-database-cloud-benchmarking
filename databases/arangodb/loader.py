"""
ArangoDB Data Loader using python-arango import_bulk.
"""

import csv
import time
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.arangodb.connection import ArangoDBClient


class ArangoDBLoader:
    """Handles bulk node and relationship loading for ArangoDB."""

    def __init__(self, client: "ArangoDBClient"):
        self.client = client

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        start_time = time.perf_counter()
        count = 0

        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            batch = []
            for row in reader:
                doc = {
                    "_key": row["id"],
                    "id": row["id"],
                    "name": row["name"],
                    "age": int(row["age"]),
                    "city": row["city"],
                    "score": float(row["score"])
                }
                batch.append(doc)
                if len(batch) >= batch_size:
                    self._flush_nodes(batch)
                    count += len(batch)
                    batch = []
            if batch:
                self._flush_nodes(batch)
                count += len(batch)

        elapsed = time.perf_counter() - start_time
        return {
            "count": count,
            "elapsed_sec": round(elapsed, 4),
            "ops_per_sec": round(count / elapsed, 2) if elapsed > 0 else 0.0
        }

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        start_time = time.perf_counter()
        count = 0

        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            batch = []
            for row in reader:
                edge = {
                    "_from": f"persons/{row['source_id']}",
                    "_to": f"persons/{row['target_id']}",
                    "weight": float(row["weight"])
                }
                batch.append(edge)
                if len(batch) >= batch_size:
                    self._flush_relationships(batch)
                    count += len(batch)
                    batch = []
            if batch:
                self._flush_relationships(batch)
                count += len(batch)

        elapsed = time.perf_counter() - start_time
        return {
            "count": count,
            "elapsed_sec": round(elapsed, 4),
            "ops_per_sec": round(count / elapsed, 2) if elapsed > 0 else 0.0
        }

    def _flush_nodes(self, batch: list):
        if self.client.is_mock:
            for item in batch:
                node_id = item["id"]
                self.client.mock_nodes[node_id] = item
                if node_id not in self.client.mock_adj:
                    self.client.mock_adj[node_id] = set()
        else:
            try:
                self.client.persons_col.import_bulk(batch, on_duplicate="ignore")
            except Exception:
                pass

    def _flush_relationships(self, batch: list):
        if self.client.is_mock:
            for item in batch:
                src = item["_from"].split("/")[-1]
                tgt = item["_to"].split("/")[-1]
                if src not in self.client.mock_adj:
                    self.client.mock_adj[src] = set()
                self.client.mock_adj[src].add(tgt)
        else:
            try:
                self.client.knows_col.import_bulk(batch, on_duplicate="ignore")
            except Exception:
                pass
