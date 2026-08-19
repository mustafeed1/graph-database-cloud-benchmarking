"""
Mixed Read/Write Concurrency Workload Module.
"""

from typing import Dict, Any
from databases.base import BaseGraphDatabase


def run_mixed_operation(db_client: BaseGraphDatabase, start_node_id: str, target_node_id: str, is_read: bool) -> Dict[str, Any]:
    """Executes a single read (traversal) or write operation based on coin flip."""
    if is_read:
        return db_client.execute_traversal(start_node_id, hops=2)
    else:
        dynamic_id = f"dyn_{start_node_id}"
        return db_client.execute_write(dynamic_id, target_node_id)
