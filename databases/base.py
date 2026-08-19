"""
Unified Abstract Base Class for Graph Database Connectors.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import time


class BaseGraphDatabase(ABC):
    """
    Abstract Base Class enforcing a uniform benchmarking contract across all target graph databases.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._is_mock = False

    @property
    @abstractmethod
    def name(self) -> str:
        """Returns the canonical database name identifier."""
        pass

    @property
    def is_mock(self) -> bool:
        """Indicates if client is operating in simulation fallback mode."""
        return self._is_mock

    @abstractmethod
    def connect(self) -> bool:
        """
        Establishes connection to the target database and verifies connectivity.
        Returns True on success, False otherwise.
        """
        pass

    @abstractmethod
    def close(self) -> None:
        """Closes active connections, sessions, and client pools."""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Checks if the connection is active and healthy."""
        pass

    @abstractmethod
    def load_nodes(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        """
        Loads normalized nodes CSV dataset.
        Returns summary metrics: {"count": int, "elapsed_sec": float, "ops_per_sec": float}
        """
        pass

    @abstractmethod
    def load_relationships(self, csv_path: str, batch_size: int = 5000) -> Dict[str, Any]:
        """
        Loads normalized relationships CSV dataset.
        Returns summary metrics: {"count": int, "elapsed_sec": float, "ops_per_sec": float}
        """
        pass

    @abstractmethod
    def execute_lookup(self, node_id: str) -> Dict[str, Any]:
        """
        Executes point node lookup query by ID.
        Returns: {"success": bool, "records_found": int, "latency_ns": int, "error": str}
        """
        pass

    @abstractmethod
    def execute_traversal(self, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
        """
        Executes N-hop traversal from start node.
        Returns: {"success": bool, "records_found": int, "latency_ns": int, "error": str}
        """
        pass

    @abstractmethod
    def execute_aggregation(self, min_degree: int = 5) -> Dict[str, Any]:
        """
        Executes subgraph aggregation query (e.g., node count or degree distribution).
        Returns: {"success": bool, "records_found": int, "latency_ns": int, "error": str}
        """
        pass

    @abstractmethod
    def execute_write(self, node_id: str, rel_target_id: str, rel_type: str = "KNOWS") -> Dict[str, Any]:
        """
        Executes dynamic single-node and relationship write operation.
        Returns: {"success": bool, "records_written": int, "latency_ns": int, "error": str}
        """
        pass
