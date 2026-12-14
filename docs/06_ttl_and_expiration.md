# 06. TTL and Cache Expiration

## 1. What Is TTL?

TTL stands for Time To Live.

It defines how long a cached entry should remain valid before it expires.

When an application stores data in a cache, it can assign an expiration duration to that entry.

For example:

```text
Key: product:101
Value: Laptop details
TTL: 60 seconds
```

The entry remains valid for 60 seconds after it is stored.

After expiration, the cache should no longer return that entry as valid data.

The application can then fetch the latest value from the database and populate the cache again.

## 2. Why Do We Need TTL?

Consider an e-commerce application that caches product prices.

Initially:

```text
Database:
product:101 = ₹1,000

Cache:
product:101 = ₹1,000
```

An administrator updates the product price:

```text
Database:
product:101 = ₹1,200

Cache:
product:101 = ₹1,000
```

If the cache never expires and the application does not invalidate it, users may continue receiving the old price indefinitely.

TTL provides a mechanism to limit how long an entry remains available.

For example, with a TTL of 60 seconds, the old cached value will no longer be served after its expiration.

TTL does not guarantee immediate consistency. It only limits the lifetime of an entry under normal expiration behavior.

## 3. How TTL Works

When a value is inserted into the cache, the application records its expiration time.

A simple approach is:

\[
\text{Expiration Time} =
\text{Current Time} + \text{TTL}
\]

For example:

```text
Insertion Time: 10:00:00
TTL:            60 seconds
Expiration:     10:01:00
```

When the application requests the cached value, it checks whether the current time has passed the expiration time.

```text
             Cache Request
                   |
                   ▼
              Check Entry
                   |
                   ▼
           Has Entry Expired?
                   |
              ┌────┴────┐
              │         │
             No        Yes
              │         │
              ▼         ▼
         Return Data  Remove Entry
                          |
                          ▼
                      Cache Miss
                          |
                          ▼
                    Fetch Database
```

An expired entry should be treated as a cache miss.

## 4. Common TTL Expiration Strategies

There are different ways to remove expired entries from a cache.

### 4.1 Lazy Expiration

Lazy expiration removes an entry only when an application attempts to access it.

The cache checks the expiration timestamp during a read operation.

If the entry has expired, it removes the entry and returns a cache miss.

Example:

```text
10:00:00 - Entry inserted
10:00:30 - Entry still valid
10:01:00 - Entry expires
10:02:00 - Application requests entry
10:02:00 - Cache detects expiration and deletes it
```

The expired entry remains physically stored between expiration and the next access.

Advantages:

- Simple implementation.
- No background cleanup process required.
- Expiration checks happen only when data is requested.

Disadvantages:

- Expired entries can remain in memory if nobody accesses them again.
- Memory usage may increase when many unused entries expire.

Lazy expiration is easy to implement and works well for simple cache implementations.

### 4.2 Periodic Expiration

Periodic expiration uses a background process to periodically inspect cached entries and remove expired ones.

For example:

```text
Every 10 seconds:

1. Inspect cache entries.
2. Compare current time with expiration time.
3. Remove expired entries.
4. Continue processing.
```

Advantages:

- Expired entries can be removed even when nobody requests them.
- Helps control memory usage.
- Keeps the cache cleaner over time.

Disadvantages:

- Requires background cleanup logic.
- Cleanup consumes CPU resources.
- Entries may remain in memory until the next cleanup cycle.

### 4.3 Combined Expiration

Many cache implementations combine lazy expiration with periodic cleanup.

- Lazy expiration prevents expired values from being returned.
- Periodic cleanup removes expired entries that are no longer accessed.

This provides better control over both correctness and memory usage.

For our Python implementation, we will use lazy expiration first because it keeps the example simple.

## 5. Fixed TTL vs Sliding TTL

TTL can also behave differently depending on whether expiration is measured from insertion time or extended after access.

### Fixed TTL

With fixed TTL, the expiration time is calculated when the entry is inserted.

Reading the entry does not change its expiration time.

Example:

```text
TTL: 60 seconds

10:00:00 - Insert entry
10:00:30 - Read entry
10:00:45 - Read entry
10:01:00 - Entry expires
```

Even though the entry was accessed multiple times, it expires at the original expiration time.

This is useful when data should not remain cached beyond a defined period.

### Sliding TTL

With sliding TTL, every successful access extends the expiration time.

Example:

```text
TTL: 60 seconds

10:00:00 - Insert entry
10:00:30 - Read entry
           Expiration extended to 10:01:30

10:01:10 - Read entry
           Expiration extended to 10:02:10
```

As long as the entry continues to be accessed within the TTL window, it remains valid.

This is useful for data that should remain cached while actively being used.

However, frequently accessed entries may remain in the cache indefinitely unless another eviction or maximum-lifetime policy exists.

## 6. Choosing the Right TTL

There is no universal TTL that works for every type of data.

The expiration duration should depend on how frequently the underlying data changes and how much staleness the application can tolerate.

Consider these examples:

| Data | Example TTL | Reason |
|---|---:|---|
| Product categories | 30 minutes | Changes infrequently |
| User profile | 5 minutes | May change occasionally |
| Product details | 2 minutes | Pricing and availability can change |
| Stock market quotes | 2 seconds | Changes frequently |
| Application configuration | 10 minutes | Depends on configuration update frequency |

These are illustrative starting values, not production recommendations.

A financial application may require much stricter freshness rules for market prices than a product catalog requires for descriptive information.

For critical data, TTL should not replace explicit consistency controls.

## 7. TTL and Cache Invalidation

TTL and cache invalidation solve related but different problems.

**TTL** removes an entry after a defined duration.

**Cache invalidation** removes or refreshes an entry when the underlying data changes.

Consider this situation:

```text
10:00:00 - Product cached at ₹1,000
10:00:10 - Database price updated to ₹1,200
10:00:30 - User requests product
```

If the TTL is 60 seconds, the cache entry may still be valid according to its expiration timestamp.

The user can receive ₹1,000 even though the database already contains ₹1,200.

This is why TTL alone does not guarantee that cached data is current.

A common approach is to combine:

- TTL as a safety limit.
- Cache invalidation after updates.
- Cache refresh when necessary.

## 8. TTL and Memory Management

TTL also helps manage cache memory.

Without expiration, cached entries may accumulate as new keys are requested.

For example:

```text
Day 1:  10,000 cache entries
Day 2:  30,000 cache entries
Day 3:  80,000 cache entries
Day 4:  150,000 cache entries
```

If entries are never removed, memory consumption can continue increasing.

TTL limits how long individual entries remain eligible for use.

However, remember that lazy expiration does not immediately reclaim memory for every expired entry. Periodic cleanup or an eviction policy may still be necessary.

## 9. Important Production Considerations

### 9.1 Avoid Very Long TTLs for Frequently Changing Data

Long expiration periods can result in users receiving outdated values.

Choose TTL based on actual data freshness requirements.

### 9.2 Avoid Extremely Short TTLs

Very short TTLs can cause frequent cache misses.

This increases database traffic and reduces the benefit of caching.

### 9.3 Use Different TTLs for Different Data

Not all cached information changes at the same rate.

A product category and a live stock quote should not automatically use the same expiration duration.

### 9.4 Consider TTL Jitter

Suppose thousands of cache entries are populated at exactly the same time with the same TTL.

They may expire together, causing a sudden spike in database requests.

TTL jitter adds a small random variation to expiration times.

For example:

```text
Base TTL: 300 seconds

Entry A: 285 seconds
Entry B: 310 seconds
Entry C: 297 seconds
Entry D: 322 seconds
```

This spreads expiration across time and can reduce synchronized cache misses.

### 9.5 Use Monotonic Time for In-Process Expiration

When implementing TTL in a local Python cache, use a monotonic clock rather than relying on wall-clock time.

A wall clock can change due to system clock adjustments.

A monotonic clock is designed to measure elapsed time and is therefore better suited to calculating expiration deadlines.

Python provides:

```python
import time

current_time = time.monotonic()
```

For distributed caches, expiration is generally managed by the cache service itself.

## 10. Engineering Takeaways

TTL provides a simple way to control how long cached values remain valid.

It helps prevent entries from remaining available indefinitely and can reduce stale-data exposure.

However, TTL is not a replacement for cache invalidation, and it does not automatically solve memory management or consistency problems.

Before choosing a TTL, understand:

- How frequently the underlying data changes.
- How much stale data the application can tolerate.
- How often the cached data is accessed.
- Whether expiration could create a burst of database requests.
- Whether expired entries need background cleanup.

**Next:** We will implement a TTL-based in-memory cache in Python, including expiration checks and automatic removal of expired entries during reads.
