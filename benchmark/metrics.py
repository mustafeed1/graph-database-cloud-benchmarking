"""
Benchmark Latency and System Resource Metrics Collector.
"""

import time
import os
import psutil
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class QueryResult:
    database: str
    workload: str
    iteration: int
    success: bool
    latency_ns: int
    records_found: int = 0
    error: Optional[str] = None
    thread_id: int = 0

    @property
    def latency_ms(self) -> float:
        return self.latency_ns / 1_000_000.0


@dataclass
class SystemMetrics:
    cpu_percent: float
    memory_mb: float
    memory_percent: float


def get_current_system_metrics() -> SystemMetrics:
    """Captures CPU and RAM usage of the current benchmark runner process."""
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info()
    mem_mb = mem_info.rss / (1024 * 1024)
    cpu_pct = process.cpu_percent(interval=None)
    mem_pct = process.memory_percent()
    return SystemMetrics(cpu_percent=round(cpu_pct, 2), memory_mb=round(mem_mb, 2), memory_percent=round(mem_pct, 2))
