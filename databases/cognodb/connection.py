"""
CognoDB Cloud Connection & Client Manager.
Supports Bolt protocol (bolt+s:// with official Neo4j driver), HTTP REST API, and Simulation Fallback.
"""

import os
import time
import requests
from typing import Dict, Any, Optional
from databases.base import BaseGraphDatabase

try:
    from neo4j import GraphDatabase
    NEO4J_DRIVER_AVAILABLE = True
except ImportError:
    NEO4J_DRIVER_AVAILABLE = False


class CognoDBClient(BaseGraphDatabase):
    """
    CognoDB Cloud client supporting Bolt (bolt+s://), HTTP REST, and Simulation Fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.uri = self.config.get("uri") or os.getenv("COGNODB_URI", os.getenv("COGNODB_BOLT_URI", ""))
        self.user = self.config.get("user") or os.getenv("COGNODB_USER", "cognodb")
        self.password = self.config.get("password") or os.getenv("COGNODB_PASSWORD", "")
        self.endpoint = self.config.get("endpoint") or os.getenv("COGNODB_ENDPOINT", "https://api.cognodb.cloud")
        self.api_key = self.config.get("api_key") or os.getenv("COGNODB_API_KEY", "")
        self.graph_name = self.config.get("graph_name") or os.getenv("COGNODB_GRAPH_NAME", "benchmark_graph")
        self.timeout = float(self.config.get("timeout") or os.getenv("COGNODB_TIMEOUT_SEC", "5.0"))
        
        self.driver = None
        self.session = requests.Session()
        self._connected = False
        self.mock_nodes = {}
        self.mock_adj = {}

    @property
    def name(self) -> str:
        return "cognodb"

    def connect(self) -> bool:
        # 1. Try Bolt Protocol Connection (bolt+s://)
        if self.uri and NEO4J_DRIVER_AVAILABLE:
            try:
                auth = (self.user, self.password) if self.password else None
                self.driver = GraphDatabase.driver(
                    self.uri,
                    auth=auth,
                    max_connection_pool_size=50
                )
                self.driver.verify_connectivity()
                self._connected = True
                self._is_mock = False
                print(f"[CognoDB] Connected via Bolt protocol ({self.uri}) using official Neo4j driver.")
                return True
            except Exception as e:
                print(f"[CognoDB] Bolt connection ({self.uri}) failed: {e}. Trying HTTP REST...")

        # 2. Try HTTP REST Connection
        if self.api_key:
            try:
                self.session.headers.update({
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "X-Graph-Name": self.graph_name
                })
                resp = self.session.get(f"{self.endpoint}/v1/health", timeout=self.timeout)
                if resp.status_code == 200:
                    self._connected = True
                    self._is_mock = False
                    print("[CognoDB] Connected via HTTP REST endpoint.")
                    return True
            except Exception as e:
                print(f"[CognoDB] HTTP REST connection failed: {e}.")

        # 3. Simulation Fallback Mode
        self._is_mock = True
        self._connected = True
        print("[CognoDB] Unconfigured endpoint / credentials -> Operating in Simulation Fallback Mode.")
        return True

    def close(self) -> None:
        if self.driver:
            try:
                self.driver.close()
            except Exception:
                pass
        self.session.close()
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.cognodb.loader import CognoDBLoader
        return CognoDBLoader(self).load_nodes(csv_path, batch_size)

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.cognodb.loader import CognoDBLoader
        return CognoDBLoader(self).load_relationships(csv_path, batch_size)

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        from databases.cognodb.benchmark import CognoDBBenchmark
        return CognoDBBenchmark(self).execute_lookup(node_id)

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        from databases.cognodb.benchmark import CognoDBBenchmark
        return CognoDBBenchmark(self).execute_traversal(start_node_id, hops)

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        from databases.cognodb.benchmark import CognoDBBenchmark
        return CognoDBBenchmark(self).execute_aggregation(min_degree)

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        from databases.cognodb.benchmark import CognoDBBenchmark
        return CognoDBBenchmark(self).execute_write(node_id, rel_target_id, rel_type)
