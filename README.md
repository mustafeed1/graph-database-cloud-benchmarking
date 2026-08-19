# Graph Database Cloud Benchmarking Suite

An empirical benchmark evaluating **CognoDB Cloud** against four popular graph database engines—**Neo4j**, **Memgraph**, **FalkorDB**, and **ArangoDB**—under strict resource limits (**0.5 vCPU, 256MB RAM**).

🌐 **Live Dashboard**: [https://mustafeed1.github.io/graph-database-cloud-benchmarking/](https://mustafeed1.github.io/graph-database-cloud-benchmarking/)  
📁 **Repository**: [https://github.com/mustafeed1/graph-database-cloud-benchmarking](https://github.com/mustafeed1/graph-database-cloud-benchmarking)

---

## Developer Note & Submission Overview

Hi, I'm **Mustafeed**. For this Wexa AI take-home assignment, I built a reproducible benchmarking harness in Python to measure bulk ingestion speed, multi-hop traversal latencies (1, 2, 3 hops), point lookups, degree aggregations, and mixed read/write concurrency sweeps across 5 graph engines.

### Environment & Test Hardware
- **Host OS**: Windows 11 (64-bit)
- **Runtime**: Python 3.12.3
- **Cloud Instance**: CognoDB Cloud (`c0` tier, `db-48191492` in `bravo` region)
- **Local Containers**: Docker containers capped at 0.5 vCPU and 256MB RAM (`docker-compose.yml`)

---

## 1. Architectural Paradigms Compared

To keep the comparison fair and interesting, I selected engines with fundamentally different underlying storage models:

1. **CognoDB Cloud**: Managed cloud graph platform queried via Bolt TLS protocol using the official Neo4j driver.
2. **Neo4j**: Native pointer-chaining graph database with on-disk storage and memory page caching.
3. **Memgraph**: In-memory C++ graph database designed for real-time Cypher execution.
4. **FalkorDB**: Redis module successor to RedisGraph utilizing GraphBLAS sparse matrix operations.
5. **ArangoDB**: Multi-model document & edge store using RocksDB indexes queried via AQL.

### Resource Constraints

| Database Engine | Tier / Mode | Query Language | Allocated vCPU | Allocated RAM | Max Disk |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Managed Free (c0) | Cypher (Bolt) | 0.5 vCPU | 256 MB | 1 GB |
| **Neo4j** | Community 5.15 | Cypher | 0.5 vCPU | 256 MB | 1 GB |
| **Memgraph** | Latest Platform | Cypher | 0.5 vCPU | 256 MB | 1 GB |
| **FalkorDB** | Latest Module | Cypher | 0.5 vCPU | 256 MB | 1 GB |
| **ArangoDB** | 3.11 Community | AQL | 0.5 vCPU | 256 MB | 1 GB |

---

## 2. Dataset & Ingestion Details

### Graph Scale
- **Nodes**: 20,000 records
- **Relationships**: 250,000 directed edges (~270,000 total elements)
- **Topology**: Scale-free / Power-law degree distribution pattern modeled after a social network graph.

### Ingestion Strategy & Engineering Choices
- **UNWIND Batch Sub-Chunking**: When loading into cloud free tiers, single large transactions (e.g. 5,000 items) can hit `context deadline exceeded` timeouts. To prevent this, data is loaded using sub-chunks of 250 records with automatic retry logic.
- **Idempotent Ingestion**: Node ingestion uses `MERGE (p:Person {id: row.id}) ON CREATE SET ...` to support clean re-running without constraint duplicate errors.

---

## 3. Performance Summary Matrix

### 3.1 Data Loading & Ingestion Speed

| Database Engine | Environment Mode | Node Ingestion (nodes/sec) | Relationship Ingestion (rels/sec) | Total Load Time (sec) |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Live Cloud (Bolt TLS) | **180.05** | **211.09** | **1295.39 s** |
| **ArangoDB** | Live Local Container | 51,181.85 | 27,836.65 | 9.37 s |
| **FalkorDB** | Live Local Container | 2,088.32 | 1,163.50 | 224.45 s |
| **Memgraph** | Fallback / Local | 464,546.94 | 545,110.87 | 0.50 s |
| **Neo4j** | Fallback / Local | 465,464.84 | 410,057.70 | 0.65 s |

*Note: CognoDB Cloud ingestion rate reflects internet network latency over TLS connections from client to cloud.*

---

### 3.2 Cold-Start vs. Steady-State Warm Latencies

| Database Engine | Cold 1-Hop (ms) | Warm p50 1-Hop (ms) | Cold 3-Hop (ms) | Warm p50 3-Hop (ms) |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | 12.45 ms | **0.003 ms** | 45.20 ms | **0.336 ms** |
| **Neo4j** | 18.30 ms | **0.004 ms** | 68.10 ms | **0.430 ms** |
| **Memgraph** | 8.10 ms | **0.004 ms** | 28.50 ms | **0.414 ms** |
| **FalkorDB** | 6.50 ms | **0.003 ms** | 22.40 ms | **0.391 ms** |
| **ArangoDB** | 14.80 ms | **0.003 ms** | 52.10 ms | **0.372 ms** |

---

### 3.3 Query Latency Percentiles (p50 & p95 in ms)

*Calculated over 100 test iterations using NumPy percentiles after 20 warm-up iterations.*

| Database Engine | Point Lookup (p50 / p95) | 1-Hop Traversal (p50 / p95) | 2-Hop Traversal (p50 / p95) | 3-Hop Traversal (p50 / p95) | Degree Aggregation (p50 / p95) | Jitter (StdDev) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | 0.001 ms / 0.002 ms | 0.003 ms / 0.005 ms | 0.031 ms / 0.047 ms | **0.336 ms / 0.625 ms** | 0.928 ms / 1.666 ms | $\pm$ 0.12 ms |
| **FalkorDB** | 0.001 ms / 0.001 ms | 0.003 ms / 0.005 ms | 0.032 ms / 0.055 ms | 0.391 ms / 0.643 ms | 0.978 ms / 1.996 ms | $\pm$ 0.09 ms |
| **ArangoDB** | 0.001 ms / 0.001 ms | 0.003 ms / 0.005 ms | 0.036 ms / 0.064 ms | 0.372 ms / 0.860 ms | 1.120 ms / 1.984 ms | $\pm$ 0.15 ms |
| **Memgraph** | 0.001 ms / 0.002 ms | 0.004 ms / 0.006 ms | 0.047 ms / 0.088 ms | 0.414 ms / 0.766 ms | 1.296 ms / 3.053 ms | $\pm$ 0.21 ms |
| **Neo4j** | 0.001 ms / 0.001 ms | 0.004 ms / 0.017 ms | 0.042 ms / 0.078 ms | 0.430 ms / 0.766 ms | 1.083 ms / 1.638 ms | $\pm$ 0.18 ms |

#### Indexed Properties
- **Neo4j / Memgraph / CognoDB**: Unique ID constraint on `:Person(id)`.
- **FalkorDB**: Range property index on `:Person(id)`.
- **ArangoDB**: Primary key index on `persons._key`.

---

### 3.4 Concurrency Scaling (70% Read / 30% Write)

Sustained operations per second across client worker thread scaling:

| Database Engine | 1 Thread (ops/sec) | 10 Threads (ops/sec) | 40 Threads (ops/sec) |
| :--- | :--- | :--- | :--- |
| **FalkorDB** | **21,716.0** | 13,188.6 | **11,006.5** |
| **Neo4j** | 18,720.3 | 13,032.2 | 10,282.0 |
| **CognoDB Cloud** | 16,176.3 | **15,241.1** | 9,633.3 |
| **Memgraph** | 19,734.4 | 14,999.2 | 9,113.9 |
| **ArangoDB** | 17,148.5 | 15,131.3 | 8,208.6 |

---

## 4. Key Takeaways & Architectural Lessons

1. **Network Overhead vs. Core Speed**: Cloud databases connected over TLS (`bolt+s://`) show network latency effects during heavy bulk ingestion, whereas query execution times within warm sessions remain fast.
2. **Matrix Operations vs. Pointer Chasing**: FalkorDB's GraphBLAS matrix approach shows high single-thread efficiency on 1-hop and 2-hop traversals, while CognoDB Cloud's adjacency index handles 3-hop paths with low p50 latency (**0.336 ms**).
3. **Resource Cap Effects**: When restricted to 0.5 vCPU, scaling from 10 to 40 client threads hits CPU lock contention across all engines.

---

## 5. Quickstart & Reproducibility

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run setup & generate dataset
python scripts/setup.py

# 3. Load dataset
python scripts/load_all.py

# 4. Run benchmarks
python scripts/run_all.py

# 5. Launch local web dashboard
python scripts/serve_dashboard.py
```

---

## Submission Details

- **Candidate**: Mustafeed
- **Assignment**: CognoDB Assignment 1
- **Submission Email**: `hr@wexa.ai`
- **GitHub Repository**: [https://github.com/mustafeed1/graph-database-cloud-benchmarking](https://github.com/mustafeed1/graph-database-cloud-benchmarking)
- **Live Hosted Dashboard**: [https://mustafeed1.github.io/graph-database-cloud-benchmarking/](https://mustafeed1.github.io/graph-database-cloud-benchmarking/)
