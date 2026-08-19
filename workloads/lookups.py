"""
Lookup Workload Runner Module.
"""

from typing import Dict, Any
from databases.base import BaseGraphDatabase


def run_point_lookup(db_client: BaseGraphDatabase, node_id: str) -> Dict[str, Any]:
    """Executes a single point node lookup query."""
    return db_client.execute_lookup(node_id)
