"""
CognoDB Cloud Benchmark Query Execution Suite (Bolt Cypher, REST API, & Mock).
"""

import time
from typing import Dict, Any, Set, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.cognodb.connection import CognoDBClient


class CognoDBBenchmark:
    """Benchmark query engine for CognoDB Cloud."""

    def __init__(self, client: "CognoDBClient"):
        self.client = client

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.driver:
                cypher = "MATCH (n:Person {id: $id}) RETURN n.id AS id"
                with self.client.driver.session() as session:
                    result = session.run(cypher, id=node_id)
                    records_found = 1 if result.single() else 0
            elif self.client.is_mock:
                found = node_id in self.client.mock_nodes
                records_found = 1 if found else 0
            else:
                resp = self.client.session.get(
                    f"{self.client.endpoint}/v1/nodes/{node_id}",
                    timeout=self.client.timeout
                )
                records_found = 1 if resp.status_code == 200 else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": records_found, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.driver:
                cypher = f"MATCH (n:Person {{id: $id}})-[:KNOWS*{hops}]->(m:Person) RETURN count(DISTINCT m) AS cnt"
                with self.client.driver.session() as session:
                    result = session.run(cypher, id=start_node_id)
                    record = result.single()
                    records_found = record["cnt"] if record else 0
            elif self.client.is_mock:
                current_nodes: Set[str] = {start_node_id}
                visited: Set[str] = {start_node_id}
                for _ in range(hops):
                    next_nodes: Set[str] = set()
                    for curr in current_nodes:
                        neighbors = self.client.mock_adj.get(curr, set())
                        for nxt in neighbors:
                            if nxt not in visited:
                                visited.add(nxt)
                                next_nodes.add(nxt)
                    current_nodes = next_nodes
                    if not current_nodes:
                        break
                records_found = len(visited) - 1
            else:
                resp = self.client.session.get(
                    f"{self.client.endpoint}/v1/traversals",
                    params={"start_id": start_node_id, "hops": hops},
                    timeout=self.client.timeout
                )
                records_found = len(resp.json().get("nodes", [])) if resp.status_code == 200 else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": records_found, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.driver:
                cypher = """
                MATCH (n:Person)-[r:KNOWS]->()
                WITH n, count(r) AS degree
                WHERE degree >= $min_degree
                RETURN count(n) AS cnt
                """
                with self.client.driver.session() as session:
                    result = session.run(cypher, min_degree=min_degree)
                    record = result.single()
                    count = record["cnt"] if record else 0
            elif self.client.is_mock:
                count = sum(1 for node, neighbors in self.client.mock_adj.items() if len(neighbors) >= min_degree)
            else:
                resp = self.client.session.get(
                    f"{self.client.endpoint}/v1/aggregations/degree",
                    params={"min_degree": min_degree},
                    timeout=self.client.timeout
                )
                count = resp.json().get("matching_nodes", 0) if resp.status_code == 200 else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": count, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.driver:
                cypher = """
                MERGE (a:Person {id: $node_id})
                WITH a
                MATCH (b:Person {id: $target_id})
                MERGE (a)-[r:KNOWS]->(b)
                RETURN count(r) AS cnt
                """
                with self.client.driver.session() as session:
                    session.run(cypher, node_id=node_id, target_id=rel_target_id)
                    written = 2
            elif self.client.is_mock:
                self.client.mock_nodes[node_id] = {"id": node_id, "name": f"Dynamic_{node_id}"}
                if node_id not in self.client.mock_adj:
                    self.client.mock_adj[node_id] = set()
                self.client.mock_adj[node_id].add(rel_target_id)
                written = 2
            else:
                resp = self.client.session.post(
                    f"{self.client.endpoint}/v1/write",
                    json={"node_id": node_id, "target_id": rel_target_id, "type": rel_type},
                    timeout=self.client.timeout
                )
                written = 2 if resp.status_code in (200, 201) else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_written": written, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_written": 0, "latency_ns": t1 - t0, "error": str(e)}
