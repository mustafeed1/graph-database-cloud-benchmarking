"""
Bulk Data Loading Orchestrator Script.
Usage: python scripts/load_all.py
"""

import os
import sys
import json
import csv
import time
from dotenv import load_dotenv

# Ensure root directory on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dataset.generate_dataset import ensure_dataset_exists
from databases.cognodb import CognoDBClient
from databases.neo4j import Neo4jClient
from databases.memgraph import MemgraphClient
from databases.falkordb import FalkorDBClient
from databases.arangodb import ArangoDBClient


def main():
    load_dotenv()
    print("=====================================================================")
    print("   GRAPH DATABASE CLOUD BENCHMARKING FRAMEWORK - DATA LOADING")
    print("=====================================================================")

    batch_size = int(os.getenv("BATCH_SIZE", "5000"))
    nodes_csv, rels_csv = ensure_dataset_exists("dataset")

    db_clients = [
        CognoDBClient(),
        Neo4jClient(),
        MemgraphClient(),
        FalkorDBClient(),
        ArangoDBClient()
    ]

    loading_results = []

    for client in db_clients:
        db_name = client.name
        print(f"\n[*] Loading Dataset into [{db_name.upper()}] (Batch Size: {batch_size})...")
        if not client.connect():
            print(f"[-] Could not connect to {db_name}. Skipping...")
            continue

        # Load Nodes
        node_stats = client.load_nodes(nodes_csv, batch_size=batch_size)
        print(f"    - Nodes Loaded: {node_stats['count']:,} in {node_stats['elapsed_sec']:.2f}s ({node_stats['ops_per_sec']:.2f} nodes/sec)")

        # Load Relationships
        rel_stats = client.load_relationships(rels_csv, batch_size=batch_size)
        print(f"    - Relationships Loaded: {rel_stats['count']:,} in {rel_stats['elapsed_sec']:.2f}s ({rel_stats['ops_per_sec']:.2f} rels/sec)")

        total_elapsed = round(node_stats['elapsed_sec'] + rel_stats['elapsed_sec'], 4)
        record = {
            "database": db_name,
            "is_mock": client.is_mock,
            "nodes_count": node_stats['count'],
            "nodes_elapsed_sec": node_stats['elapsed_sec'],
            "nodes_per_sec": node_stats['ops_per_sec'],
            "relationships_count": rel_stats['count'],
            "relationships_elapsed_sec": rel_stats['elapsed_sec'],
            "relationships_per_sec": rel_stats['ops_per_sec'],
            "total_wall_clock_sec": total_elapsed
        }
        loading_results.append(record)

    # Save Loading Summaries
    summary_dir = "results/summary"
    os.makedirs(summary_dir, exist_ok=True)

    json_path = os.path.join(summary_dir, "loading_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(loading_results, f, indent=2)

    csv_path = os.path.join(summary_dir, "loading_summary.csv")
    if loading_results:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(loading_results[0].keys()))
            writer.writeheader()
            writer.writerows(loading_results)

    print("\n=====================================================================")
    print("   BULK DATA LOADING PERFORMANCE MATRIX")
    print("=====================================================================")
    print(f"{'Database':<12} | {'Mode':<10} | {'Nodes/sec':<12} | {'Rels/sec':<12} | {'Total Wall Clock':<15}")
    print("-" * 72)
    for row in loading_results:
        mode = "Mock" if row["is_mock"] else "Live"
        print(f"{row['database']:<12} | {mode:<10} | {row['nodes_per_sec']:<12,.2f} | {row['relationships_per_sec']:<12,.2f} | {row['total_wall_clock_sec']:<15.2f} s")
    print("=====================================================================\n")


if __name__ == "__main__":
    main()
