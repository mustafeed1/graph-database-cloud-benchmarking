"""
Setup & Environment Inspector Script.
Usage: python scripts/setup.py
"""

import os
import sys
from dotenv import load_dotenv

# Ensure root directory is on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dataset.generate_dataset import generate_benchmark_dataset, ensure_dataset_exists
from databases.cognodb import CognoDBClient
from databases.neo4j import Neo4jClient
from databases.memgraph import MemgraphClient
from databases.falkordb import FalkorDBClient
from databases.arangodb import ArangoDBClient


def main():
    print("=====================================================================")
    print("   GRAPH DATABASE CLOUD BENCHMARKING FRAMEWORK - SETUP & INIT")
    print("=====================================================================")

    # 1. Load Environment Variables
    env_path = ".env"
    if not os.path.exists(env_path) and os.path.exists(".env.example"):
        print("[*] Creating .env from template .env.example...")
        with open(".env.example", "r") as src, open(".env", "w") as dst:
            dst.write(src.read())
    
    load_dotenv()
    print("[+] Loaded environment variables.")

    # 2. Ensure Directories
    os.makedirs("dataset", exist_ok=True)
    os.makedirs("results/raw", exist_ok=True)
    os.makedirs("results/summary", exist_ok=True)

    # 3. Generate Synthetic Dataset
    num_nodes = int(os.getenv("DATASET_NUM_NODES", "20000"))
    num_rels = int(os.getenv("DATASET_NUM_RELATIONSHIPS", "250000"))
    
    print(f"\n[*] Ensuring Dataset Availability ({num_nodes:,} nodes, {num_rels:,} relationships)...")
    nodes_csv, rels_csv = ensure_dataset_exists("dataset", num_nodes=num_nodes, num_relationships=num_rels)
    print(f"[+] Dataset Ready:\n    - Nodes: {nodes_csv}\n    - Relationships: {rels_csv}")

    # 4. Inspect Database Connectivity
    print("\n[*] Inspecting Graph Database Connections:")
    db_clients = [
        ("CognoDB Cloud", CognoDBClient()),
        ("Neo4j", Neo4jClient()),
        ("Memgraph", MemgraphClient()),
        ("FalkorDB", FalkorDBClient()),
        ("ArangoDB", ArangoDBClient())
    ]

    for name, client in db_clients:
        connected = client.connect()
        status_str = "CONNECTED (LIVE)" if (connected and not client.is_mock) else "SIMULATION (FALLBACK)"
        print(f"  - [{name:15s}]: {status_str}")
        client.close()

    print("\n[+] Setup completed successfully! You can now run:")
    print("    python scripts/load_all.py  ->  python scripts/run_all.py")
    print("=====================================================================\n")


if __name__ == "__main__":
    main()
