"""
Statistical Aggregator using NumPy for high-precision latency percentiles.
"""

from typing import List, Dict, Any
import numpy as np
from benchmark.metrics import QueryResult


class StatisticalAggregator:
    """Computes statistical metrics (p50, p90, p95, p99, mean, ops/sec) from query results."""

    @staticmethod
    def aggregate(results: List[QueryResult], total_duration_sec: float) -> Dict[str, Any]:
        if not results:
            return {
                "count": 0,
                "success_count": 0,
                "error_count": 0,
                "success_rate_pct": 0.0,
                "p50_ms": 0.0,
                "p90_ms": 0.0,
                "p95_ms": 0.0,
                "p99_ms": 0.0,
                "mean_ms": 0.0,
                "stddev_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "throughput_ops_sec": 0.0
            }

        latencies_ms = np.array([r.latency_ms for r in results])
        successful = [r for r in results if r.success]
        success_count = len(successful)
        error_count = len(results) - success_count
        success_rate = (success_count / len(results)) * 100.0

        p50 = float(np.percentile(latencies_ms, 50))
        p90 = float(np.percentile(latencies_ms, 90))
        p95 = float(np.percentile(latencies_ms, 95))
        p99 = float(np.percentile(latencies_ms, 99))
        mean = float(np.mean(latencies_ms))
        stddev = float(np.std(latencies_ms))
        min_val = float(np.min(latencies_ms))
        max_val = float(np.max(latencies_ms))
        
        throughput = len(results) / total_duration_sec if total_duration_sec > 0 else 0.0

        return {
            "count": len(results),
            "success_count": success_count,
            "error_count": error_count,
            "success_rate_pct": round(success_rate, 2),
            "p50_ms": round(p50, 4),
            "p90_ms": round(p90, 4),
            "p95_ms": round(p95, 4),
            "p99_ms": round(p99, 4),
            "mean_ms": round(mean, 4),
            "stddev_ms": round(stddev, 4),
            "min_ms": round(min_val, 4),
            "max_ms": round(max_val, 4),
            "throughput_ops_sec": round(throughput, 2)
        }
