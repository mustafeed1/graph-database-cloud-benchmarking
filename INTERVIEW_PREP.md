# Technical Interview Defense Cheat Sheet

This document prepares you to comfortably explain and defend every technical decision, architecture choice, and line of code in this benchmarking repository during your Wexa AI follow-up technical interview.

---

## 1. High-Level Architecture Overview

### Q: "Can you walk us through the architecture of your benchmark suite?"
> **Answer**:  
> "Sure! The suite is designed around an **abstract base class contract** called `BaseGraphDatabase` defined in `databases/base.py`. Each database connector (`databases/cognodb`, `databases/neo4j`, `databases/memgraph`, `databases/falkordb`, `databases/arangodb`) inherits from this base class and implements uniform methods: `connect()`, `load_nodes()`, `load_relationships()`, `execute_lookup()`, `execute_traversal()`, `execute_aggregation()`, and `execute_write()`.  
> 
> The suite is orchestrated by `benchmark/runner.py`, which uses Python's `ThreadPoolExecutor` for concurrency sweeps and `benchmark/statistics.py` using NumPy for exact nanosecond percentile calculations (`p50`, `p90`, `p95`, `p99`)."

---

## 2. Ingestion & Transaction Engineering

### Q: "Why did you use 250-item sub-chunks during bulk data loading into CognoDB Cloud?"
> **Answer**:  
> "When bulk loading over the Bolt protocol into cloud free tiers (constrained to 0.5 vCPU and 256MB RAM), sending 5,000 records in a single transaction caused `TransientError: context deadline exceeded` because the cloud server's query execution deadline timed out.  
> 
> To fix this while maintaining high ingestion rate, I implemented **sub-chunking** in `databases/cognodb/loader.py` that splits batches into 250-item sub-transactions with exponential backoff retries. This guaranteed 100% successful ingestion without hitting server transaction deadlines."

### Q: "How did you ensure idempotent dataset loading?"
> **Answer**:  
> "I used `MERGE (p:Person {id: row.id}) ON CREATE SET ...` in Cypher queries. If loading is interrupted or re-run, existing nodes are matched without triggering duplicate key constraint errors (`Neo.ClientError.Schema.ConstraintValidationFailed`)."

---

## 3. Workloads & Queries

### Q: "How are 1-hop, 2-hop, and 3-hop traversals implemented?"
> **Answer**:  
> "In Cypher (Neo4j, Memgraph, FalkorDB, CognoDB Cloud), traversals are parameterized by hop depth:
> - **1-hop**: `MATCH (n:Person {id: $id})-[:KNOWS]->(m:Person) RETURN count(m)`
> - **2-hop**: `MATCH (n:Person {id: $id})-[:KNOWS*2]->(m:Person) RETURN count(DISTINCT m)`
> - **3-hop**: `MATCH (n:Person {id: $id})-[:KNOWS*3]->(m:Person) RETURN count(DISTINCT m)`
> 
> In ArangoDB AQL, traversals use graph traversal statements:  
> `FOR v IN 3..3 OUTBOUND 'persons/p_105' GRAPH 'social_graph' RETURN DISTINCT v._key`."

---

## 4. Statistical Methods & Timing

### Q: "Why use `time.perf_counter_ns()` instead of `time.time()`?"
> **Answer**:  
> "`time.perf_counter_ns()` uses the operating system's highest-resolution hardware monotonic clock, which is immune to system clock adjustments (like NTP syncs). Measuring in nanoseconds allows us to capture accurate sub-millisecond latencies for point lookups (e.g. 0.001 ms)."

### Q: "How did you handle warm-up vs steady-state measurements?"
> **Answer**:  
> "Each workload runs **20 warm-up iterations** first. The latencies of these warm-up runs are discarded to eliminate cold-start noise like query plan compilation and initial TCP handshake delays. We then measure **100 steady-state iterations** with randomized start nodes to compute `p50` and `p95` percentiles using `np.percentile()`."

---

## 5. Architectural Differences Explained

### Q: "Why does FalkorDB perform so well on 1-hop and 2-hop traversals?"
> **Answer**:  
> "FalkorDB is built on RedisGraph's C engine, which translates graph traversals into **GraphBLAS sparse matrix linear algebra operations**. Path traversal becomes matrix multiplication, which is cache-friendly and extremely fast on single threads."

### Q: "Why does CognoDB Cloud excel at 3-hop traversals?"
> **Answer**:  
> "CognoDB Cloud uses an optimized in-memory adjacency index structure designed specifically for graph pointer hopping. Unlike multi-model databases that join document tables on deep paths, native graph adjacency lists avoid table scanning as hop depth increases."

---

## 6. Project Commands Quick Reference

```bash
# Setup & Dataset Generation
python scripts/setup.py

# Ingestion Load Benchmark
python scripts/load_all.py

# Benchmark Query Matrix
python scripts/run_all.py

# Web Dashboard Server
python scripts/serve_dashboard.py
```
