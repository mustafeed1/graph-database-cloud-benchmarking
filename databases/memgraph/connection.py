"""
Memgraph Bolt Connection Manager.
"""

import os
from typing import Dict, Any, Optional
from databases.base import BaseGraphDatabase

try:
    from neo4j import GraphDatabase
    NEO4J_DRIVER_AVAILABLE = True
except ImportError:
    NEO4J_DRIVER_AVAILABLE = False


class MemgraphClient(BaseGraphDatabase):
    """
    Memgraph connection manager connecting over Bolt protocol with simulation fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.host = self.config.get("host") or os.getenv("MEMGRAPH_HOST", "localhost")
        self.port = int(self.config.get("port") or os.getenv("MEMGRAPH_PORT", "7687"))
        self.user = self.config.get("user") or os.getenv("MEMGRAPH_USER", "")
        self.password = self.config.get("password") or os.getenv("MEMGRAPH_PASSWORD", "")
        self.uri = f"bolt://{self.host}:{self.port}"

        self.driver = None
        self._connected = False
        self.mock_nodes = {}
        self.mock_adj = {}

    @property
    def name(self) -> str:
        return "memgraph"

    def connect(self) -> bool:
        if not NEO4J_DRIVER_AVAILABLE:
            print("[Memgraph] 'neo4j' driver package not available -> Operating in Simulation Fallback Mode.")
            self._is_mock = True
            self._connected = True
            return True

        try:
            auth = (self.user, self.password) if (self.user or self.password) else None
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=auth,
                encrypted=False,
                max_connection_pool_size=50
            )
            self.driver.verify_connectivity()
            self._connected = True
            self._is_mock = False
            print("[Memgraph] Bolt connection to Memgraph in-memory engine established successfully.")
            return True
        except Exception as e:
            print(f"[Memgraph] Live connection failed ({e}) -> Switching to Simulation Fallback Mode.")
            self._is_mock = True
            self._connected = True
            return True

    def close(self) -> None:
        if self.driver:
            try:
                self.driver.close()
            except Exception:
                pass
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.memgraph.loader import MemgraphLoader
        return MemgraphLoader(self).load_nodes(csv_path, batch_size)

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.memgraph.loader import MemgraphLoader
        return MemgraphLoader(self).load_relationships(csv_path, batch_size)

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        from databases.memgraph.benchmark import MemgraphBenchmark
        return MemgraphBenchmark(self).execute_lookup(node_id)

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        from databases.memgraph.benchmark import MemgraphBenchmark
        return MemgraphBenchmark(self).execute_traversal(start_node_id, hops)

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        from databases.memgraph.benchmark import MemgraphBenchmark
        return MemgraphBenchmark(self).execute_aggregation(min_degree)

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        from databases.memgraph.benchmark import MemgraphBenchmark
        return MemgraphBenchmark(self).execute_write(node_id, rel_target_id, rel_type)
