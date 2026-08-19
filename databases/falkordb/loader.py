"""
FalkorDB Batch Data Loader.
"""

import csv
import time
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.falkordb.connection import FalkorDBClient


class FalkorDBLoader:
    """Handles bulk node and relationship loading for FalkorDB."""

    def __init__(self, client: "FalkorDBClient"):
        self.client = client

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        start_time = time.perf_counter()
        count = 0

        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            batch = []
            for row in reader:
                row["age"] = int(row["age"])
                row["score"] = float(row["score"])
                batch.append(row)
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
                row["weight"] = float(row["weight"])
                batch.append(row)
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
                self.client.mock_nodes[item["id"]] = item
                if item["id"] not in self.client.mock_adj:
                    self.client.mock_adj[item["id"]] = set()
        else:
            cypher_statements = []
            for row in batch:
                stmt = f"CREATE (:Person {{id: '{row['id']}', name: '{row['name']}', age: {row['age']}, city: '{row['city']}', score: {row['score']}}})"
                cypher_statements.append(stmt)
            bulk_cypher = " ".join(cypher_statements)
            try:
                self.client.query_graph(bulk_cypher)
            except Exception:
                pass

    def _flush_relationships(self, batch: list):
        if self.client.is_mock:
            for item in batch:
                src, tgt = item["source_id"], item["target_id"]
                if src not in self.client.mock_adj:
                    self.client.mock_adj[src] = set()
                self.client.mock_adj[src].add(tgt)
        else:
            cypher_statements = []
            for row in batch:
                stmt = f"MATCH (a:Person {{id: '{row['source_id']}'}}), (b:Person {{id: '{row['target_id']}'}}) CREATE (a)-[:KNOWS {{weight: {row['weight']}}}]->(b)"
                cypher_statements.append(stmt)
            bulk_cypher = " ".join(cypher_statements)
            try:
                self.client.query_graph(bulk_cypher)
            except Exception:
                pass
