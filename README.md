# Caching Strategies in Python

Practical implementations of caching strategies used in backend systems to reduce database load, improve application response times, and handle high read traffic.

This repository explains caching from the ground up, starting with the business problem and moving toward implementation, common failure scenarios, and production trade-offs.

The goal is to understand not just how caching works, but also what can go wrong when it is introduced into a real application.

## Why Caching Matters

As an application grows, the same data may be requested hundreds or thousands of times.

Consider an application where users repeatedly access product details, stock information, user profiles, or dashboard statistics.

Without caching, every request may trigger another database query.

This creates unnecessary database load, increases response times, and limits how much traffic the application can handle.

Caching helps by keeping frequently accessed data in a faster storage layer so that repeated requests can be served without querying the database every time.

However, caching introduces its own challenges:

- Keeping cached data consistent with the database.
- Deciding when cached data should expire.
- Handling frequently accessed keys.
- Preventing cache stampedes when entries expire.
- Managing memory usage and eviction.
- Handling cache failures without affecting the application.

## What This Repository Covers

### Documentation

| # | Topic | Description |
|---|---|---|
| 01 | Business Problem | Why applications need caching |
| 02 | Caching Fundamentals | Core caching concepts and terminology |
| 03 | Cache-Aside | Load data into cache on demand |
| 04 | Write-Through Caching | Update cache and database together |
| 05 | Write-Behind Caching | Write to cache first and persist later |
| 06 | TTL and Expiration | Automatically expire cached data |
| 07 | LRU Eviction | Remove least recently used entries |
| 08 | Cache Invalidation | Keep cached data up to date |
| 09 | Cache Stampede | Prevent simultaneous requests from overwhelming the database |
| 10 | Production Trade-offs | Understand consistency, memory, latency, and failure scenarios |

### Python Examples

The `examples/` directory contains runnable implementations for:

| # | Example | Description |
|---|---|---|
| 01 | Basic Cache | A simple in-memory cache |
| 02 | Cache-Aside | Fetch from cache first, then database |
| 03 | Write-Through | Update cache and database together |
| 04 | Write-Behind | Delay database persistence |
| 05 | TTL Cache | Expire entries after a configured duration |
| 06 | LRU Cache | Evict least recently used entries |
| 07 | Cache Invalidation | Remove or refresh outdated cache entries |
| 08 | Cache Stampede | Simulate and handle concurrent cache misses |

## Repository Structure

```text
caching-strategies-python/
│
├── README.md
├── requirements.txt
│
├── docs/
│   ├── 01_business_problem.md
│   ├── 02_caching_fundamentals.md
│   ├── 03_cache_aside.md
│   ├── 04_write_through_caching.md
│   ├── 05_write_behind_caching.md
│   ├── 06_ttl_and_expiration.md
│   ├── 07_lru_eviction.md
│   ├── 08_cache_invalidation.md
│   ├── 09_cache_stampede.md
│   └── 10_production_tradeoffs.md
│
└── examples/
    ├── 01_basic_cache.py
    ├── 02_cache_aside.py
    ├── 03_write_through.py
    ├── 04_write_behind.py
    ├── 05_ttl_cache.py
    ├── 06_lru_cache.py
    ├── 07_cache_invalidation.py
    ├── 08_cache_stampede.py
    └── test_caching.py
```

## Implementation Approach

This repository uses Python to demonstrate caching concepts through small, runnable examples.

- Python standard library for the initial implementations.
- In-memory storage to simulate cache behavior.
- A simple simulated database to demonstrate read and write operations.
- No Redis or external database dependency required.
- Tests included alongside the examples.

The focus is on understanding the underlying behavior before introducing external infrastructure.

## Running the Examples

**Requirements:**
- Python 3.10+
- No external dependencies for the initial implementations.

Clone the repository:

```bash
git clone https://github.com/kuldip25299/caching-strategies-python.git

cd caching-strategies-python
```

Run an example:

```bash
python examples/01_basic_cache.py
```

Run the tests:

```bash
python examples/test_caching.py
```

## Important Concepts to Understand

Caching is easy to introduce but harder to manage correctly.

A cache hit improves performance, but a stale cache entry can return incorrect information. A poorly designed expiration strategy can cause thousands of requests to hit the database simultaneously.

Throughout this repository, we will focus on these practical engineering questions:

- When should data be cached?
- Which caching strategy should be used?
- How should cache expiration be handled?
- What happens when cached data becomes stale?
- How do we prevent multiple requests from rebuilding the same cache entry?
- What should happen when the cache becomes unavailable?

## Learning Objective

By completing this repository, you should understand how common caching strategies work, how to implement them in Python, and where their trade-offs appear in production backend systems.

**The objective is to make informed caching decisions rather than blindly adding a cache to every database-heavy application.**
