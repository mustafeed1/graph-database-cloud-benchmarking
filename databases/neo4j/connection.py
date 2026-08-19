"""
Neo4j Driver Connection Manager.
"""

import os
from typing import Dict, Any, Optional
from databases.base import BaseGraphDatabase

try:
    from neo4j import GraphDatabase, AuthTokens
    NEO4J_DRIVER_AVAILABLE = True
except ImportError:
    NEO4J_DRIVER_AVAILABLE = False


class Neo4jClient(BaseGraphDatabase):
    """
    Neo4j connection manager using official Bolt driver with simulation fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.uri = self.config.get("uri") or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = self.config.get("user") or os.getenv("NEO4J_USER", "neo4j")
        self.password = self.config.get("password") or os.getenv("NEO4J_PASSWORD", "password")
        self.database = self.config.get("database") or os.getenv("NEO4J_DATABASE", "neo4j")
        
        self.driver = None
        self._connected = False
        self.mock_nodes = {}
        self.mock_adj = {}

    @property
    def name(self) -> str:
        return "neo4j"

    def connect(self) -> bool:
        if not NEO4J_DRIVER_AVAILABLE:
            print("[Neo4j] 'neo4j' driver package not available -> Operating in Simulation Fallback Mode.")
            self._is_mock = True
            self._connected = True
            return True

        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=50
            )
            self.driver.verify_connectivity()
            self._connected = True
            self._is_mock = False
            print("[Neo4j] Bolt connection established successfully.")
            return True
        except Exception as e:
            print(f"[Neo4j] Live connection failed ({e}) -> Switching to Simulation Fallback Mode.")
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
        from databases.neo4j.loader import Neo4jLoader
        return Neo4jLoader(self).load_nodes(csv_path, batch_size)

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.neo4j.loader import Neo4jLoader
        return Neo4jLoader(self).load_relationships(csv_path, batch_size)

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        from databases.neo4j.benchmark import Neo4jBenchmark
        return Neo4jBenchmark(self).execute_lookup(node_id)

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        from databases.neo4j.benchmark import Neo4jBenchmark
        return Neo4jBenchmark(self).execute_traversal(start_node_id, hops)

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        from databases.neo4j.benchmark import Neo4jBenchmark
        return Neo4jBenchmark(self).execute_aggregation(min_degree)

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        from databases.neo4j.benchmark import Neo4jBenchmark
        return Neo4jBenchmark(self).execute_write(node_id, rel_target_id, rel_type)
