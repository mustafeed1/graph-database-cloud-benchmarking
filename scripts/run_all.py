"""
Full Benchmark Execution Script.
Usage: python scripts/run_all.py
"""

import os
import sys
import csv
import json
from dotenv import load_dotenv

# Ensure root directory on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmark.runner import BenchmarkRunner
from dataset.generate_dataset import ensure_dataset_exists
from databases.cognodb import CognoDBClient
from databases.neo4j import Neo4jClient
from databases.memgraph import MemgraphClient
from databases.falkordb import FalkorDBClient
from databases.arangodb import ArangoDBClient


def main():
    load_dotenv()
    print("=====================================================================")
    print("   GRAPH DATABASE CLOUD BENCHMARKING FRAMEWORK - BENCHMARK RUNNER")
    print("=====================================================================")

    nodes_csv, rels_csv = ensure_dataset_exists("dataset")
    
    # Extract node IDs for sampling
    node_ids = []
    with open(nodes_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            node_ids.append(row["id"])

    print(f"[+] Loaded {len(node_ids):,} candidate start node IDs from dataset.")

    runner = BenchmarkRunner("benchmark/config.yaml")

    db_clients = [
        CognoDBClient(),
        Neo4jClient(),
        MemgraphClient(),
        FalkorDBClient(),
        ArangoDBClient()
    ]

    all_suite_summaries = []
    flat_rows = []

    for client in db_clients:
        if not client.connect():
            print(f"[-] Could not connect to {client.name}. Skipping...")
            continue

        # Load dataset into client graph structure if mock/first-run
        client.load_nodes(nodes_csv, batch_size=5000)
        client.load_relationships(rels_csv, batch_size=5000)

        suite_result = runner.run_workload_suite(client, node_ids)
        all_suite_summaries.append(suite_result)

        db_name = client.name
        is_mock = client.is_mock
        for workload_name, stats in suite_result["workloads"].items():
            flat_rows.append({
                "database": db_name,
                "is_mock": is_mock,
                "workload": workload_name,
                "count": stats["count"],
                "success_rate_pct": stats["success_rate_pct"],
                "p50_ms": stats["p50_ms"],
                "p90_ms": stats["p90_ms"],
                "p95_ms": stats["p95_ms"],
                "p99_ms": stats["p99_ms"],
                "mean_ms": stats["mean_ms"],
                "stddev_ms": stats["stddev_ms"],
                "throughput_ops_sec": stats["throughput_ops_sec"]
            })

        client.close()

    # Save Summary Exports
    summary_dir = "results/summary"
    os.makedirs(summary_dir, exist_ok=True)

    json_path = os.path.join(summary_dir, "benchmark_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_suite_summaries, f, indent=2)

    csv_path = os.path.join(summary_dir, "benchmark_summary.csv")
    if flat_rows:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(flat_rows[0].keys()))
            writer.writeheader()
            writer.writerows(flat_rows)

    # Build Latency & Throughput Matrices
    workloads_list = sorted(list(set(row["workload"] for row in flat_rows))) if flat_rows else []
    dbs_list = sorted(list(set(row["database"] for row in flat_rows))) if flat_rows else []

    _export_matrix(flat_rows, dbs_list, workloads_list, "p50_ms", os.path.join(summary_dir, "p50_latency_matrix.csv"))
    _export_matrix(flat_rows, dbs_list, workloads_list, "p95_ms", os.path.join(summary_dir, "p95_latency_matrix.csv"))
    _export_matrix(flat_rows, dbs_list, workloads_list, "throughput_ops_sec", os.path.join(summary_dir, "throughput_matrix.csv"))

    # Print Executive Summary Tables
    print("\n=========================================================================================================")
    print("   BENCHMARK PERFORMANCE SUMMARY MATRIX (p50 / p95 in ms, Throughput in ops/sec)")
    print("=========================================================================================================")
    header = f"{'Database':<12} | {'Workload':<28} | {'p50 (ms)':<10} | {'p95 (ms)':<10} | {'Ops/sec':<10} | {'Success':<8}"
    print(header)
    print("-" * len(header))
    for row in flat_rows:
        print(f"{row['database']:<12} | {row['workload']:<28} | {row['p50_ms']:<10.3f} | {row['p95_ms']:<10.3f} | {row['throughput_ops_sec']:<10.1f} | {row['success_rate_pct']:<7.1f}%")
    print("=========================================================================================================\n")


def _export_matrix(flat_rows, dbs, workloads, metric_key, file_path):
    matrix_data = {db: {} for db in dbs}
    for row in flat_rows:
        matrix_data[row["database"]][row["workload"]] = row[metric_key]

    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["database"] + workloads)
        for db in dbs:
            r = [db] + [matrix_data[db].get(w, 0.0) for w in workloads]
            writer.writerow(r)


if __name__ == "__main__":
    main()
