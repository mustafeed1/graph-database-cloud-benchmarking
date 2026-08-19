"""
Master Benchmark Suite Runner & Orchestrator.
"""

import os
import json
import random
import time
import yaml
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Type
from databases.base import BaseGraphDatabase
from benchmark.metrics import QueryResult, get_current_system_metrics
from benchmark.statistics import StatisticalAggregator


class BenchmarkRunner:
    """
    Executes benchmark workloads across target databases with warm-up, iteration sweeps, and statistical reporting.
    """

    def __init__(self, config_path: str = "benchmark/config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)

        self.warmup_iterations = self.config["benchmark"]["warmup_iterations"]
        self.benchmark_iterations = self.config["benchmark"]["benchmark_iterations"]
        self.concurrency_threads = self.config["benchmark"]["concurrency_threads"]
        self.mixed_read_ratio = self.config["benchmark"]["mixed_ratio"]["read"]
        self.results_dir = self.config["output"]["results_dir"]
        self.raw_dir = self.config["output"]["raw_dir"]
        self.summary_dir = self.config["output"]["summary_dir"]

        os.makedirs(self.raw_dir, exist_ok=True)
        os.makedirs(self.summary_dir, exist_ok=True)

    def run_workload_suite(self, db_client: BaseGraphDatabase, node_ids: List[str]) -> Dict[str, Any]:
        """Runs single-threaded lookup, traversal (1, 2, 3 hop), and aggregation workloads."""
        db_name = db_client.name
        print(f"\n=======================================================")
        print(f"[*] Running Workload Suite for: {db_name.upper()} (Mock Mode: {db_client.is_mock})")
        print(f"=======================================================")

        suite_summary = {
            "database": db_name,
            "is_mock": db_client.is_mock,
            "workloads": {}
        }
        all_raw_results: List[Dict[str, Any]] = []

        # 1. Point Lookup Workload
        lookup_stats, lookup_raw = self.run_single_workload(
            db_client=db_client,
            workload_name="point_lookup",
            func=lambda start_id: db_client.execute_lookup(start_id),
            node_ids=node_ids
        )
        suite_summary["workloads"]["point_lookup"] = lookup_stats
        all_raw_results.extend(lookup_raw)

        # 2. 1-Hop Traversal Workload
        trav1_stats, trav1_raw = self.run_single_workload(
            db_client=db_client,
            workload_name="traversal_1hop",
            func=lambda start_id: db_client.execute_traversal(start_id, hops=1),
            node_ids=node_ids
        )
        suite_summary["workloads"]["traversal_1hop"] = trav1_stats
        all_raw_results.extend(trav1_raw)

        # 3. 2-Hop Traversal Workload
        trav2_stats, trav2_raw = self.run_single_workload(
            db_client=db_client,
            workload_name="traversal_2hop",
            func=lambda start_id: db_client.execute_traversal(start_id, hops=2),
            node_ids=node_ids
        )
        suite_summary["workloads"]["traversal_2hop"] = trav2_stats
        all_raw_results.extend(trav2_raw)

        # 4. 3-Hop Traversal Workload
        trav3_stats, trav3_raw = self.run_single_workload(
            db_client=db_client,
            workload_name="traversal_3hop",
            func=lambda start_id: db_client.execute_traversal(start_id, hops=3),
            node_ids=node_ids
        )
        suite_summary["workloads"]["traversal_3hop"] = trav3_stats
        all_raw_results.extend(trav3_raw)

        # 5. Aggregation Workload
        agg_stats, agg_raw = self.run_single_workload(
            db_client=db_client,
            workload_name="aggregation_degree",
            func=lambda _: db_client.execute_aggregation(min_degree=5),
            node_ids=node_ids
        )
        suite_summary["workloads"]["aggregation_degree"] = agg_stats
        all_raw_results.extend(agg_raw)

        # 6. Concurrency Sweeps (1, 10, 40 threads @ 70% read / 30% write)
        for num_threads in self.concurrency_threads:
            sweep_name = f"mixed_concurrency_{num_threads}threads"
            sweep_stats, sweep_raw = self.run_concurrency_sweep(
                db_client=db_client,
                sweep_name=sweep_name,
                num_threads=num_threads,
                node_ids=node_ids
            )
            suite_summary["workloads"][sweep_name] = sweep_stats
            all_raw_results.extend(sweep_raw)

        # Save Raw JSON Results
        raw_json_path = os.path.join(self.raw_dir, f"{db_name}_raw_results.json")
        with open(raw_json_path, "w", encoding="utf-8") as f:
            json.dump(all_raw_results, f, indent=2)

        return suite_summary

    def run_single_workload(self, db_client: BaseGraphDatabase, workload_name: str, func, node_ids: List[str]):
        """Executes warm-up and timed iterations for a single query workload."""
        print(f"  -> Executing {workload_name} ({self.warmup_iterations} warmup, {self.benchmark_iterations} benchmark)...")
        
        # Warmup Phase (discarded)
        for _ in range(self.warmup_iterations):
            start_id = random.choice(node_ids)
            func(start_id)

        # Measurement Phase
        query_results: List[QueryResult] = []
        raw_export: List[Dict[str, Any]] = []

        start_time = time.perf_counter()
        for i in range(1, self.benchmark_iterations + 1):
            start_id = random.choice(node_ids)
            res = func(start_id)
            
            qr = QueryResult(
                database=db_client.name,
                workload=workload_name,
                iteration=i,
                success=res.get("success", False),
                latency_ns=res.get("latency_ns", 0),
                records_found=res.get("records_found", 0),
                error=res.get("error")
            )
            query_results.append(qr)
            raw_export.append({
                "database": qr.database,
                "workload": qr.workload,
                "iteration": qr.iteration,
                "success": qr.success,
                "latency_ms": qr.latency_ms,
                "records_found": qr.records_found,
                "error": qr.error
            })

        total_duration = time.perf_counter() - start_time
        stats = StatisticalAggregator.aggregate(query_results, total_duration)
        print(f"     [Done] p50: {stats['p50_ms']} ms | p95: {stats['p95_ms']} ms | {stats['throughput_ops_sec']} ops/sec")
        return stats, raw_export

    def run_concurrency_sweep(self, db_client: BaseGraphDatabase, sweep_name: str, num_threads: int, node_ids: List[str]):
        """Executes multi-threaded read/write workload sweep across N client threads."""
        print(f"  -> Executing {sweep_name} ({num_threads} threads, {self.benchmark_iterations} total ops)...")

        query_results: List[QueryResult] = []
        raw_export: List[Dict[str, Any]] = []

        def worker_task(thread_id: int, iter_idx: int):
            start_node_id = random.choice(node_ids)
            target_node_id = random.choice(node_ids)
            
            # 70% Read / 30% Write
            if random.random() < self.mixed_read_ratio:
                # Read operation (2-hop traversal)
                res = db_client.execute_traversal(start_node_id, hops=2)
            else:
                # Write operation (dynamic insert)
                dynamic_id = f"dyn_{thread_id}_{iter_idx}"
                res = db_client.execute_write(dynamic_id, target_node_id)
                
            return QueryResult(
                database=db_client.name,
                workload=sweep_name,
                iteration=iter_idx,
                success=res.get("success", False),
                latency_ns=res.get("latency_ns", 0),
                records_found=res.get("records_found", res.get("records_written", 0)),
                error=res.get("error"),
                thread_id=thread_id
            )

        start_time = time.perf_counter()
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [
                executor.submit(worker_task, i % num_threads, i)
                for i in range(1, self.benchmark_iterations + 1)
            ]
            for future in as_completed(futures):
                qr = future.result()
                query_results.append(qr)
                raw_export.append({
                    "database": qr.database,
                    "workload": qr.workload,
                    "iteration": qr.iteration,
                    "thread_id": qr.thread_id,
                    "success": qr.success,
                    "latency_ms": qr.latency_ms,
                    "error": qr.error
                })

        total_duration = time.perf_counter() - start_time
        stats = StatisticalAggregator.aggregate(query_results, total_duration)
        print(f"     [Done] p50: {stats['p50_ms']} ms | p95: {stats['p95_ms']} ms | {stats['throughput_ops_sec']} ops/sec")
        return stats, raw_export
