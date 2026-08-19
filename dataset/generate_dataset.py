"""
Synthetic Graph Dataset Generator.
Generates reproducible, normalized nodes.csv and relationships.csv datasets.
"""

import os
import csv
import random
import time
from typing import Tuple
from dataset.schema import NODE_HEADER, RELATIONSHIP_HEADER

CITIES = ["New York", "San Francisco", "London", "Tokyo", "Berlin", "Sydney", "Singapore", "Toronto", "Paris", "Seattle"]
RELATIONSHIP_TYPES = ["KNOWS", "FOLLOWS", "WORKS_WITH", "INTERACTS_WITH"]
FIRST_NAMES = ["Alex", "Jordan", "Taylor", "Morgan", "Sam", "Chris", "Pat", "Riley", "Casey", "Dakota", "Avery", "Reese"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]


def generate_benchmark_dataset(
    output_dir: str,
    num_nodes: int = 20000,
    num_relationships: int = 250000,
    seed: int = 42
) -> Tuple[str, str, int, int]:
    """
    Generates deterministic normalized nodes.csv and relationships.csv datasets.
    """
    random.seed(seed)
    os.makedirs(output_dir, exist_ok=True)
    
    nodes_csv_path = os.path.join(output_dir, "nodes.csv")
    rels_csv_path = os.path.join(output_dir, "relationships.csv")

    print(f"[*] Generating {num_nodes:,} nodes -> {nodes_csv_path}")
    start_time = time.time()
    
    # 1. Generate Nodes
    with open(nodes_csv_path, mode="w", newline="", encoding="utf-8") as f_nodes:
        writer = csv.writer(f_nodes)
        writer.writerow(NODE_HEADER)
        
        base_timestamp = 1609459200 # 2021-01-01 00:00:00
        for i in range(1, num_nodes + 1):
            node_id = f"p_{i}"
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            age = random.randint(18, 75)
            city = random.choice(CITIES)
            score = round(random.uniform(1.0, 100.0), 2)
            created_at = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(base_timestamp + (i * 30)))
            
            writer.writerow([node_id, name, age, city, score, created_at])
            
    print(f"[+] Nodes generated in {time.time() - start_time:.2f}s")
    
    # 2. Generate Relationships (Power-law / Scale-free distribution pattern for realistic graph connectivity)
    print(f"[*] Generating {num_relationships:,} relationships -> {rels_csv_path}")
    rel_start_time = time.time()
    
    written_rels = 0
    existing_pairs = set()
    
    with open(rels_csv_path, mode="w", newline="", encoding="utf-8") as f_rels:
        writer = csv.writer(f_rels)
        writer.writerow(RELATIONSHIP_HEADER)
        
        while written_rels < num_relationships:
            # Scale-free bias towards hub nodes
            if random.random() < 0.7:
                # Target hub node (first 10% of nodes)
                src_idx = random.randint(1, num_nodes)
                tgt_idx = random.randint(1, max(2, int(num_nodes * 0.10)))
            else:
                src_idx = random.randint(1, num_nodes)
                tgt_idx = random.randint(1, num_nodes)
                
            if src_idx == tgt_idx:
                continue
                
            pair = (src_idx, tgt_idx)
            if pair in existing_pairs:
                continue
            existing_pairs.add(pair)
            
            source_id = f"p_{src_idx}"
            target_id = f"p_{tgt_idx}"
            rel_type = random.choice(RELATIONSHIP_TYPES)
            weight = round(random.uniform(0.1, 1.0), 3)
            created_at = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(base_timestamp + (written_rels * 5)))
            
            writer.writerow([source_id, target_id, rel_type, weight, created_at])
            written_rels += 1

    print(f"[+] Relationships generated in {time.time() - rel_start_time:.2f}s")
    return nodes_csv_path, rels_csv_path, num_nodes, num_relationships


def ensure_dataset_exists(
    dataset_dir: str,
    num_nodes: int = 20000,
    num_relationships: int = 250000
) -> Tuple[str, str]:
    nodes_csv = os.path.join(dataset_dir, "nodes.csv")
    rels_csv = os.path.join(dataset_dir, "relationships.csv")
    
    if not (os.path.exists(nodes_csv) and os.path.exists(rels_csv)):
        generate_benchmark_dataset(
            output_dir=dataset_dir,
            num_nodes=num_nodes,
            num_relationships=num_relationships
        )
    return nodes_csv, rels_csv


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    generate_benchmark_dataset(current_dir, num_nodes=20000, num_relationships=250000)
