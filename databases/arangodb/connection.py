"""
ArangoDB Connection & Client Manager.
"""

import os
from typing import Dict, Any, Optional
from databases.base import BaseGraphDatabase

ARANGO_AVAILABLE = False
try:
    from arango import ArangoClient
    ARANGO_AVAILABLE = True
except ImportError:
    pass


class ArangoDBClient(BaseGraphDatabase):
    """
    ArangoDB multi-model graph connection client with simulation fallback.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.host = self.config.get("host") or os.getenv("ARANGODB_HOST", "http://localhost:8529")
        self.user = self.config.get("user") or os.getenv("ARANGODB_USER", "root")
        self.password = self.config.get("password") or os.getenv("ARANGODB_PASSWORD", "")
        self.db_name = self.config.get("database") or os.getenv("ARANGODB_DATABASE", "benchmark_db")
        self.graph_name = self.config.get("graph_name") or os.getenv("ARANGODB_GRAPH_NAME", "social_graph")

        self.client = None
        self.db = None
        self.graph = None
        self.persons_col = None
        self.knows_col = None
        self._connected = False
        self.mock_nodes = {}
        self.mock_adj = {}

    @property
    def name(self) -> str:
        return "arangodb"

    def connect(self) -> bool:
        if not ARANGO_AVAILABLE:
            print("[ArangoDB] 'python-arango' package unavailable -> Operating in Simulation Fallback Mode.")
            self._is_mock = True
            self._connected = True
            return True

        try:
            self.client = ArangoClient(hosts=self.host)
            sys_db = self.client.db("_system", username=self.user, password=self.password)
            if not sys_db.has_database(self.db_name):
                sys_db.create_database(self.db_name)

            self.db = self.client.db(self.db_name, username=self.user, password=self.password)
            
            # Setup Collections
            if not self.db.has_collection("persons"):
                self.persons_col = self.db.create_collection("persons")
            else:
                self.persons_col = self.db.collection("persons")

            if not self.db.has_collection("knows"):
                self.knows_col = self.db.create_collection("knows", edge=True)
            else:
                self.knows_col = self.db.collection("knows")

            if not self.db.has_graph(self.graph_name):
                self.graph = self.db.create_graph(self.graph_name)
                self.graph.create_edge_definition(
                    edge_collection="knows",
                    from_vertex_collections=["persons"],
                    to_vertex_collections=["persons"]
                )
            else:
                self.graph = self.db.graph(self.graph_name)

            self._connected = True
            self._is_mock = False
            print("[ArangoDB] Connection established successfully.")
            return True
        except Exception as e:
            print(f"[ArangoDB] Connection failed ({e}) -> Switching to Simulation Fallback Mode.")
            self._is_mock = True
            self._connected = True
            return True

    def close(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.arangodb.loader import ArangoDBLoader
        return ArangoDBLoader(self).load_nodes(csv_path, batch_size)

    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        from databases.arangodb.loader import ArangoDBLoader
        return ArangoDBLoader(self).load_relationships(csv_path, batch_size)

    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        from databases.arangodb.benchmark import ArangoDBBenchmark
        return ArangoDBBenchmark(self).execute_lookup(node_id)

    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        from databases.arangodb.benchmark import ArangoDBBenchmark
        return ArangoDBBenchmark(self).execute_traversal(start_node_id, hops)

    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        from databases.arangodb.benchmark import ArangoDBBenchmark
        return ArangoDBBenchmark(self).execute_aggregation(min_degree)

    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        from databases.arangodb.benchmark import ArangoDBBenchmark
        return ArangoDBBenchmark(self).execute_write(node_id, rel_target_id, rel_type)
