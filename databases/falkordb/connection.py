"""
FalkorDB Client Connection Manager.
"""

import os
from typing import Dict, Any, Optional
from databases.base import BaseGraphDatabase

FALKORDB_AVAILABLE = False
REDIS_AVAILABLE = False

try:
    from falkordb import FalkorDB
    FALKORDB_AVAILABLE = True
except ImportError:
    try:
        import redis
        REDIS_AVAILABLE = True
    except ImportError:
        pass


class FalkorDBClient(BaseGraphDatabase):
    """
    FalkorDB connection client supporting native falkordb or redis graph commands with fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.host = self.config.get("host") or os.getenv("FALKORDB_HOST", "localhost")
        self.port = int(self.config.get("port") or os.getenv("FALKORDB_PORT", "6379"))
        self.password = self.config.get("password") or os.getenv("FALKORDB_PASSWORD", "")
        self.graph_name = self.config.get("graph_name") or os.getenv("FALKORDB_GRAPH_NAME", "benchmark_graph")

        self.driver = None
        self.graph = None
        self._connected = False
        self.mock_nodes = {}
        self.mock_adj = {}

    @property
    def name(self) -> str:
        return "falkordb"

    def connect(self) -> bool:
        if FALKORDB_AVAILABLE:
            try:
                self.driver = FalkorDB(host=self.host, port=self.port, password=self.password or None)
                self.graph = self.driver.select_graph(self.graph_name)
                # Verify ping
                self.graph.query("RETURN 1")
                self._connected = True
                self._is_mock = False
                print("[FalkorDB] Connected via native FalkorDB SDK.")
                return True
            except Exception as e:
                print(f"[FalkorDB] Native connection failed ({e}) -> Trying fallback.")

        if REDIS_AVAILABLE:
            try:
                import redis
                self.driver = redis.Redis(host=self.host, port=self.port, password=self.password or None)
                self.driver.ping()
                self._connected = True
                self._is_mock = False
                print("[FalkorDB] Connected via Redis protocol.")
                return True
            except Exception as e:
                print(f"[FalkorDB] Redis connection failed ({e}) -> Switching to Simulation Fallback.")

        self._is_mock = True
        self._connected = True
        print("[FalkorDB] Operating in Simulation Fallback Mode.")
        return True

    def close(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def query_graph(self, cypher: str, params: Optional[dict] = None):
        """Helper to run Cypher query on FalkorDB / RedisGraph."""
        if self.graph:
            return self.graph.query(cypher, params)
        elif self.driver and REDIS_AVAILABLE:
            # Execute GRAPH.QUERY command directly via redis client
            formatted_params = ""
            if params:
                param_strs = [f"{k}: '{v}'" if isinstance(v, str) else f"{k}: {v}" for k, v in params.items()]
                formatted_params = "CYPHER " + " ".join(param_strs) + " "
            full_query = formatted_params + cypher
            return self.driver.execute_command("GRAPH.QUERY", self.graph_name, full_query)
        raise RuntimeError("No active FalkorDB client connection.")

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.falkordb.loader import FalkorDBLoader
        return FalkorDBLoader(self).load_nodes(csv_path, batch_size)

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.falkordb.loader import FalkorDBLoader
        return FalkorDBLoader(self).load_relationships(csv_path, batch_size)

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        from databases.falkordb.benchmark import FalkorDBBenchmark
        return FalkorDBBenchmark(self).execute_lookup(node_id)

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        from databases.falkordb.benchmark import FalkorDBBenchmark
        return FalkorDBBenchmark(self).execute_traversal(start_node_id, hops)

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        from databases.falkordb.benchmark import FalkorDBBenchmark
        return FalkorDBBenchmark(self).execute_aggregation(min_degree)

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        from databases.falkordb.benchmark import FalkorDBBenchmark
        return FalkorDBBenchmark(self).execute_write(node_id, rel_target_id, rel_type)
