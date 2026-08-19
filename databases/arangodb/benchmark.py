"""
ArangoDB AQL Benchmark Query Suite.
"""

import time
from typing import Dict, Any, Set, TYPE_CHECKING

if TYPE_CHECKING:
    from databases.arangodb.connection import ArangoDBClient


class ArangoDBBenchmark:
    """Benchmark query runner for ArangoDB AQL queries."""

    def __init__(self, client: "ArangoDBClient"):
        self.client = client

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        try:
            if self.client.is_mock:
                found = node_id in self.client.mock_nodes
                records_found = 1 if found else 0
            else:
                aql = "FOR p IN persons FILTER p._key == @key RETURN p._key"
                cursor = self.client.db.aql.execute(aql, bind_vars={"key": node_id})
                records_found = 1 if len(list(cursor)) > 0 else 0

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
                start_handle = f"persons/{start_node_id}"
                aql = f"""
                FOR v IN {hops}..{hops} OUTBOUND @startId GRAPH '{self.client.graph_name}'
                RETURN DISTINCT v._key
                """
                cursor = self.client.db.aql.execute(aql, bind_vars={"startId": start_handle})
                records_found = len(list(cursor))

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
                aql = """
                FOR e IN knows
                COLLECT src = e._from WITH COUNT INTO degree
                FILTER degree >= @min_degree
                COLLECT WITH COUNT INTO total
                RETURN total
                """
                cursor = self.client.db.aql.execute(aql, bind_vars={"min_degree": min_degree})
                res = list(cursor)
                count = res[0] if res else 0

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
                self.client.persons_col.insert({"_key": node_id, "id": node_id, "name": f"Dynamic_{node_id}"}, overwrite=True)
                self.client.knows_col.insert({"_from": f"persons/{node_id}", "_to": f"persons/{rel_target_id}"})
                written = 2

            t1 = time.perf_counter_ns()
            return {"success": True, "records_written": written, "latency_ns": t1 - t0, "error": None}
        except Exception as e:
            t1 = time.perf_counter_ns()
            return {"success": False, "records_written": 0, "latency_ns": t1 - t0, "error": str(e)}
