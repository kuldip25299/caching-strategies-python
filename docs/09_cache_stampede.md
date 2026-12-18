# Cache Stampede

## 1. The Problem: When Cache Expiration Creates a Traffic Spike

Caching reduces database load by serving frequently requested data from memory.

But what happens when a popular cache entry expires and hundreds or thousands of requests arrive at almost the same time?

Consider an e-commerce application with a popular product.

```text
Product ID: 101
Cache Key: product:101
TTL: 60 seconds
```

For the last 60 seconds, requests have been served directly from the cache.

Then the cache entry expires.

Suddenly, 1,000 users request the same product.

All 1,000 requests check the cache and receive a miss.

Each request then tries to fetch the same product from the database.

```text
              1,000 Requests
                    |
                    v
               Cache Check
                    |
                    v
              Cache Miss
                    |
          ---------------------
          |         |         |
          v         v         v
        DB Query  DB Query  DB Query
          |         |         |
          ---------------------
                    |
                    v
             Database Overload
```

Instead of one database query to repopulate the cache, the application may execute hundreds or thousands of identical queries.

This defeats the purpose of caching and can overload the database.

This problem is called a **cache stampede**.

It is also commonly referred to as a thundering herd problem.

## 2. What Is Cache Stampede?

A cache stampede occurs when many concurrent requests attempt to regenerate the same missing or expired cache entry.

It commonly happens when:

- A popular cache key expires.
- A frequently accessed entry is evicted.
- A cache server restarts and loses its contents.
- A large number of cache entries expire simultaneously.
- A frequently requested key is temporarily unavailable.

The problem is particularly dangerous when the underlying database query is expensive.

For example, generating a dashboard response might require:

- Multiple database queries.
- Aggregations across large tables.
- External API requests.
- Complex calculations.

If hundreds of requests execute this work simultaneously, database connections and application resources can become exhausted.

## 3. How Cache Stampede Happens

Let's walk through a realistic sequence.

Assume:

```text
Cache Key: dashboard:123
TTL: 300 seconds

Incoming Requests: 500
Database Query Time: 2 seconds
```

While the cache entry exists, requests are served quickly.

After expiration:

```text
Request 1   → Cache Miss → Database Query
Request 2   → Cache Miss → Database Query
Request 3   → Cache Miss → Database Query
Request 4   → Cache Miss → Database Query
...
Request 500 → Cache Miss → Database Query
```

The application may now have 500 identical database queries running concurrently.

This creates several problems:

**Database connection pressure**

Each request may need a database connection. The connection pool can become exhausted.

**Higher response latency**

Queries compete for database CPU, memory, disk I/O, and connections.

**Request timeouts**

Some requests may take longer than their configured timeout.

**Retry amplification**

If clients retry failed requests, additional traffic can make the situation worse.

**Cascading failures**

A database slowdown can affect unrelated application endpoints that depend on the same database.

The original cache miss can therefore turn into an application-wide performance problem.

## 4. Solution 1: Cache Locking (Single-Flight Request)

One of the most common ways to prevent cache stampede is to ensure that only one request regenerates a particular cache entry at a time.

This is sometimes called request coalescing or single-flight.

The flow becomes:

```text
             1,000 Requests
                    |
                    v
               Cache Check
                    |
                    v
               Cache Miss
                    |
                    v
             Acquire Lock
                    |
          ---------------------
          |                   |
          v                   v
      Lock Acquired       Lock Exists
          |                   |
          v                   v
      Query Database      Wait Briefly
          |                   |
          v                   |
      Update Cache            |
          |                   |
          v                   |
      Release Lock             |
          |                   |
          -----------+---------
                     |
                     v
               Return Result
```

Only one request performs the expensive database query.

Other requests wait for the result to become available, then read the populated cache.

### Example

Assume 1,000 requests arrive for the same expired key.

Without locking:

```text
1,000 cache misses
1,000 database queries
```

With locking:

```text
1,000 cache misses
1 request acquires the lock
1 database query
999 requests wait and reuse the cached result
```

The database work is reduced substantially.

### Important Detail: Recheck the Cache After Acquiring the Lock

This is an easy mistake to make.

A request may observe a cache miss, wait for the lock, and acquire it only after another request has already populated the cache.

Therefore, the request must check the cache again after acquiring the lock.

Correct flow:

1. Check the cache.
2. If there is a hit, return the value.
3. If there is a miss, attempt to acquire the lock.
4. If the lock is acquired, check the cache again.
5. If the value now exists, return it.
6. Otherwise, query the database and populate the cache.
7. Release the lock.

Without the second cache check, requests can still execute unnecessary database queries sequentially.

## 5. Solution 2: Lock Expiration and Failure Handling

Locks introduce their own problems.

Suppose a request acquires a lock and then crashes before releasing it.

Other requests may wait indefinitely if the lock never expires.

A practical locking strategy should include:

**Lock TTL**

Give the lock a limited lifetime so a crashed process does not leave a permanent lock.

**Unique lock ownership**

Use a unique token for each lock owner. Only the owner should be able to release the lock.

**Atomic lock acquisition**

In Redis, a common approach is:

```text
SET cache-lock:product:101 <unique-token> NX EX 10
```

Here:

- `NX` means create the key only if it does not already exist.
- `EX 10` gives the lock a 10-second expiration.
- The unique token identifies the owner.

**Safe lock release**

Do not blindly delete the lock.

If the original lock expires and another request acquires a new lock, the original request must not delete the new owner's lock.

Use an atomic compare-and-delete operation that deletes the key only when its stored token matches the owner's token.

**Wait timeout**

Requests waiting for another request should have a maximum wait duration.

If the wait expires, the application should return a controlled error, serve an allowed stale value, or use another fallback strategy.

### Lock TTL Is Not a Guarantee Against Duplicate Work

If the database query takes longer than the lock TTL, another request may acquire the expired lock and start the same work.

Choose lock duration carefully, and consider renewal or stronger coordination for long-running regeneration tasks.

## 6. Solution 3: TTL Jitter

Another useful technique is TTL jitter.

TTL jitter adds a small random amount of time to cache expiration values.

Without jitter, an application might cache thousands of entries with exactly the same expiration time.

For example:

```text
Product 101 → TTL 300 seconds
Product 102 → TTL 300 seconds
Product 103 → TTL 300 seconds
Product 104 → TTL 300 seconds
```

If they are created around the same time, they may expire together.

With jitter:

```text
Product 101 → TTL 287 seconds
Product 102 → TTL 314 seconds
Product 103 → TTL 296 seconds
Product 104 → TTL 321 seconds
```

Expiration becomes spread across a wider time window.

A simple implementation:

```python
import random

base_ttl = 300
jitter = random.randint(0, 30)

final_ttl = base_ttl + jitter
```

Now the entries expire between 300 and 330 seconds.

### Advantages

- Reduces synchronized expiration.
- Simple to implement.
- Helps distribute cache regeneration work over time.

### Limitation

TTL jitter does not prevent a stampede on one extremely popular key.

If `product:101` expires and 1,000 requests arrive simultaneously, all 1,000 can still observe a miss.

Use jitter to reduce synchronized expiration across many keys, not as a replacement for per-key request coordination.

## 7. Solution 4: Stale-While-Revalidate

Sometimes returning slightly outdated data is better than making every request wait for a database query.

This is the idea behind stale-while-revalidate.

Instead of deleting an entry immediately when its normal TTL expires, the application keeps it available for a longer period.

For example:

```text
Fresh TTL: 60 seconds
Stale Retention: 300 seconds
```

The application can now distinguish between:

- Fresh data: safe to return normally.
- Stale data: still available, but should be refreshed.
- Missing data: no usable cached value exists.

### Request Flow

```text
             Incoming Request
                    |
                    v
                Check Cache
                    |
          ---------------------
          |         |         |
          v         v         v
        Fresh     Stale     Missing
          |         |         |
          v         v         v
       Return    Return    Regenerate
       Value     Stale     Value
                 Value
                   |
                   v
             Refresh Cache
             in Background
```

Only one request should normally trigger the background refresh for a particular key.

Other requests can continue receiving the stale value while regeneration is in progress.

### Example

A product listing page is cached.

```text
Cached Data:
Product Price = ₹75,000

Fresh TTL:
60 seconds

Stale Retention:
300 seconds
```

After the fresh TTL expires, the application can return the cached response while refreshing it from the database.

Once the refresh completes:

```text
Updated Cache:
Product Price = ₹80,000
```

Subsequent requests receive the refreshed value.

### Where It Is Useful

- Product catalog pages.
- Recommendation results.
- Analytics dashboards.
- Public content.
- Non-critical API responses.

### Where It Is Not Appropriate

Do not return stale values when correctness is essential.

For example:

- Payment authorization.
- Account balances.
- Transaction status.
- Inventory reservation decisions where overselling is unacceptable.

Stale-while-revalidate is a consistency trade-off, not a universal performance fix.

## 8. Solution 5: Pre-Warming the Cache

Another approach is to populate frequently requested cache entries before they expire or before traffic arrives.

This is called cache warming or pre-warming.

For example, an e-commerce application may know that these products receive the most traffic:

```text
Popular Products:
101
102
103
104
105
```

Instead of waiting for the first user request after expiration, a scheduled job can refresh these entries in advance.

```text
Scheduled Job
      |
      v
Fetch Popular Products
      |
      v
Update Cache
      |
      v
Users Receive Cached Data
```

### Where It Helps

- Product catalogs with predictable traffic.
- Home pages and landing pages.
- Scheduled reports.
- Daily market data snapshots.
- Frequently accessed configuration data.

### Limitations

- Requires knowing which keys are worth warming.
- Can waste database resources if warmed entries are never requested.
- Needs careful scheduling to avoid creating its own database load spike.
- Does not protect against every unexpected cache miss.

Pre-warming works best when combined with other protections.

## 9. Comparing Cache Stampede Prevention Strategies

| Strategy | Main Purpose | Limitation |
|---|---|---|
| Locking / Single-Flight | One request regenerates a key | Lock coordination and failure handling |
| TTL Jitter | Spread expiration across time | Does not protect a single hot key |
| Stale-While-Revalidate | Serve stale data during refresh | Requires tolerance for stale data |
| Cache Pre-Warming | Populate entries before demand | Requires predictable access patterns |
| Request Coalescing | Combine concurrent requests for the same key | Usually needs coordination per key |

These techniques can be combined.

For example, a production application might use TTL jitter for ordinary entries, single-flight regeneration for popular keys, and stale-while-revalidate for data that can tolerate temporary staleness.

## 10. Production Considerations

Cache stampede prevention needs more than simply adding a lock.

Consider the following before deploying it.

### A. Lock Granularity

Use locks per cache key rather than one global lock.

A global lock can block unrelated cache refresh operations.

For example:

```text
cache-lock:product:101
cache-lock:product:102
cache-lock:product:103
```

These keys allow independent products to be refreshed concurrently.

### B. Lock Ownership

Use unique lock tokens and atomic release operations.

A request must never release a lock owned by another request.

### C. Lock Expiration

Choose lock TTL based on expected regeneration time.

If the lock expires too early, duplicate work can happen. If it expires too late, failed requests can block progress longer than necessary.

### D. Waiting Requests

Do not let waiting requests block application workers indefinitely.

Use bounded waits, short polling intervals, or notification mechanisms.

### E. Database Protection

Single-flight protects one cache key, but many different keys can still miss simultaneously.

A large cache restart, for example, can generate misses across thousands of keys.

Consider database connection limits, query concurrency limits, and controlled regeneration rates.

### F. Error Handling

If the database query fails, do not populate the cache with an invalid result.

Release the lock safely and allow a later request to retry.

For stale-while-revalidate, consider retaining a previously valid value when refresh fails and the data is safe to serve.

### G. Observability

Track:

- Cache hit and miss rates.
- Number of concurrent refreshes.
- Lock acquisition failures.
- Lock wait duration.
- Cache regeneration duration.
- Database query volume during cache misses.
- Refresh failures.

These metrics help identify whether the cache is protecting the database or simply moving the bottleneck elsewhere.

## 11. What We Will Implement

In the practical implementation, we will simulate a cache stampede using Python threads.

The example will include:

- A shared in-memory cache.
- A simulated database with query counting.
- Multiple concurrent requests for the same expired key.
- A demonstration of duplicate database queries without coordination.
- A per-key lock to ensure only one request regenerates the value.
- A second cache check after acquiring the lock.

We will use Python's standard library so the behavior can be tested without Redis or an external database.

The implementation will demonstrate the core single-flight idea. A production distributed implementation would need a shared locking mechanism, such as Redis, because Python thread locks only coordinate threads inside the same process.

---

**Next file:** `docs/10_production_tradeoffs.md`
