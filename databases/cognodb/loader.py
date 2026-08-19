"""
CognoDB Cloud Data Loader implementation supporting Cypher UNWIND over Bolt protocol, HTTP REST, and Mock mode.
"""

import csv
import time
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.cognodb.connection import CognoDBClient

try:
    from neo4j.exceptions import TransientError, ServiceUnavailable
except ImportError:
    TransientError = Exception
    ServiceUnavailable = Exception


class CognoDBLoader:
    """Handles bulk node and relationship loading for CognoDB with sub-batch chunking and retries."""

    def __init__(self, client: "CognoDBClient"):
        self.client = client

    def load_nodes(self, csv_path: str, batch_size: int = 1000) -> Dict[str, Any]:
        start_time = time.perf_counter()
        count = 0
        
        # Create schema index if driver connected
        if self.client.driver:
            with self.client.driver.session() as session:
                try:
                    session.run("CREATE CONSTRAINT FOR (p:Person) REQUIRE p.id IS UNIQUE")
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

    def _flush_nodes(self, batch: list, sub_chunk_size: int = 250):
        if self.client.driver:
            cypher = """
            UNWIND $batch AS row
            MERGE (p:Person {id: row.id})
            ON CREATE SET p.name = row.name, p.age = row.age, p.city = row.city, p.score = row.score
            """
            for i in range(0, len(batch), sub_chunk_size):
                chunk = batch[i:i + sub_chunk_size]
                self._run_with_retry(cypher, {"batch": chunk})
        elif self.client.is_mock:
            for item in batch:
                self.client.mock_nodes[item["id"]] = item
                if item["id"] not in self.client.mock_adj:
                    self.client.mock_adj[item["id"]] = set()
        else:
            try:
                self.client.session.post(
                    f"{self.client.endpoint}/v1/nodes/batch",
                    json={"nodes": batch},
                    timeout=self.client.timeout
                )
            except Exception:
                pass

    def _flush_relationships(self, batch: list, sub_chunk_size: int = 250):
        if self.client.driver:
            cypher = """
            UNWIND $batch AS row
            MATCH (a:Person {id: row.source_id})
            MATCH (b:Person {id: row.target_id})
            MERGE (a)-[r:KNOWS {weight: row.weight}]->(b)
            """
            for i in range(0, len(batch), sub_chunk_size):
                chunk = batch[i:i + sub_chunk_size]
                self._run_with_retry(cypher, {"batch": chunk})
        elif self.client.is_mock:
            for item in batch:
                src, tgt = item["source_id"], item["target_id"]
                if src not in self.client.mock_adj:
                    self.client.mock_adj[src] = set()
                self.client.mock_adj[src].add(tgt)
        else:
            try:
                self.client.session.post(
                    f"{self.client.endpoint}/v1/relationships/batch",
                    json={"relationships": batch},
                    timeout=self.client.timeout
                )
            except Exception:
                pass

    def _run_with_retry(self, cypher: str, params: dict, max_retries: int = 5):
        for attempt in range(max_retries):
            try:
                with self.client.driver.session() as session:
                    session.run(cypher, **params)
                return
            except (TransientError, ServiceUnavailable, Exception) as e:
                if attempt == max_retries - 1:
                    print(f"[-] Sub-batch write failed after {max_retries} attempts: {e}")
                    raise e
                time.sleep(1.0 * (attempt + 1))
