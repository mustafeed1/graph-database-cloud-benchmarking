"""
Neo4j Bulk Batch Loader using Cypher UNWIND.
"""

import csv
import time
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.neo4j.connection import Neo4jClient


class Neo4jLoader:
    """Handles bulk node and relationship loading for Neo4j using UNWIND parameter batching."""

    def __init__(self, client: "Neo4jClient"):
        self.client = client

    def load_nodes(self, csv_path: str, batch_size: int = 1000) -> Dict[str, Any]:
        start_time = time.perf_counter()
        count = 0

        if not self.client.is_mock and self.client.driver:
            with self.client.driver.session(database=self.client.database) as session:
                try:
                    session.run("CREATE CONSTRAINT person_id_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE;")
                except Exception:
                    pass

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

    def load_relationships(self, csv_path: str, batch_size: int = 1000) -> Dict[str, Any]:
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

    def _flush_nodes(self, batch: list, sub_chunk_size: int = 500):
        if self.client.is_mock:
            for item in batch:
                self.client.mock_nodes[item["id"]] = item
                if item["id"] not in self.client.mock_adj:
                    self.client.mock_adj[item["id"]] = set()
        else:
            cypher = """
            UNWIND $batch AS row
            CREATE (p:Person {id: row.id, name: row.name, age: row.age, city: row.city, score: row.score})
            """
            for i in range(0, len(batch), sub_chunk_size):
                chunk = batch[i:i + sub_chunk_size]
                with self.client.driver.session(database=self.client.database) as session:
                    session.run(cypher, batch=chunk)

    def _flush_relationships(self, batch: list, sub_chunk_size: int = 500):
        if self.client.is_mock:
            for item in batch:
                src, tgt = item["source_id"], item["target_id"]
                if src not in self.client.mock_adj:
                    self.client.mock_adj[src] = set()
                self.client.mock_adj[src].add(tgt)
        else:
            cypher = """
            UNWIND $batch AS row
            MATCH (a:Person {id: row.source_id})
            MATCH (b:Person {id: row.target_id})
            CREATE (a)-[r:KNOWS {weight: row.weight}]->(b)
            """
            for i in range(0, len(batch), sub_chunk_size):
                chunk = batch[i:i + sub_chunk_size]
                with self.client.driver.session(database=self.client.database) as session:
                    session.run(cypher, batch=chunk)
