"""
Graph Traversal Workload Runner Module (1-hop, 2-hop, 3-hop).
"""

from typing import Dict, Any
from databases.base import BaseGraphDatabase


def run_traversal(db_client: BaseGraphDatabase, start_node_id: str, hops: int = 1) -> Dict[str, Any]:
    """Executes N-hop traversal from randomized start node."""
    return db_client.execute_traversal(start_node_id, hops=hops)
