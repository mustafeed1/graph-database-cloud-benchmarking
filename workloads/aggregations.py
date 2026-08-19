"""
Graph Aggregation Workload Runner Module.
"""

from typing import Dict, Any
from databases.base import BaseGraphDatabase


def run_aggregation(db_client: BaseGraphDatabase, min_degree: int = 5) -> Dict[str, Any]:
    """Executes subgraph degree aggregation query."""
    return db_client.execute_aggregation(min_degree=min_degree)
