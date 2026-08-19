"""
FalkorDB Benchmark Query Execution Engine.
"""

import time
from typing import Dict, Any, Set, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.falkordb.connection import FalkorDBClient


class FalkorDBBenchmark:
    """Benchmark query runner for FalkorDB."""

    def __init__(self, client: "FalkorDBClient"):
        self.client = client

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.is_mock:
                found = node_id in self.client.mock_nodes
                records_found = 1 if found else 0
            else:
                cypher = f"MATCH (n:Person {{id: '{node_id}'}}) RETURN n.id"
                res = self.client.query_graph(cypher)
                records_found = 1 if (res and hasattr(res, 'result_set') and len(res.result_set) > 0) else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": records_found, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.is_mock:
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
                cypher = f"MATCH (n:Person {{id: '{start_node_id}'}})-[:KNOWS*{hops}]->(m:Person) RETURN count(DISTINCT m)"
                res = self.client.query_graph(cypher)
                records_found = res.result_set[0][0] if (res and hasattr(res, 'result_set') and res.result_set) else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": records_found, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.is_mock:
                count = sum(1 for node, neighbors in self.client.mock_adj.items() if len(neighbors) >= min_degree)
            else:
                cypher = f"MATCH (n:Person)-[r:KNOWS]->() WITH n, count(r) AS degree WHERE degree >= {min_degree} RETURN count(n)"
                res = self.client.query_graph(cypher)
                count = res.result_set[0][0] if (res and hasattr(res, 'result_set') and res.result_set) else 0

            t1 = time.perf_counter_ns()
            return {"success": True, "records_found": count, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_found": 0, "latency_ns": t1 - t0, "error": str(e)}

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.is_mock:
                self.client.mock_nodes[node_id] = {"id": node_id, "name": f"Dynamic_{node_id}"}
                if node_id not in self.client.mock_adj:
                    self.client.mock_adj[node_id] = set()
                self.client.mock_adj[node_id].add(rel_target_id)
                written = 2
            else:
                cypher = f"CREATE (a:Person {{id: '{node_id}'}}) WITH a MATCH (b:Person {{id: '{rel_target_id}'}}) CREATE (a)-[:KNOWS]->(b)"
                self.client.query_graph(cypher)
                written = 2

            t1 = time.perf_counter_ns()
            return {"success": True, "records_written": written, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_written": 0, "latency_ns": t1 - t0, "error": str(e)}
