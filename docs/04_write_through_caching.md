# 04. Write-Through Caching

## 1. What Is Write-Through Caching?

Write-Through is a caching strategy where every write operation updates both the cache and the database.

When an application creates or updates a record, it writes the new value to the database and also updates the corresponding cache entry before considering the operation complete.

Unlike Cache-Aside, where the application typically loads data into the cache only when it is requested, Write-Through keeps the cache updated as part of the write path.

The main objective is to reduce the chance of serving outdated cached data after a successful write.

## 2. Why Do We Need Write-Through?

Consider an e-commerce application that stores product information.

Initially:

```text
Database:
product:101 = ₹1,000

Cache:
product:101 = ₹1,000
```

An administrator updates the product price to ₹1,200.

With a basic Cache-Aside implementation, the application might update the database and delete the cache entry. The next read repopulates the cache.

With Write-Through, the application updates both locations:

```text
Update Request
      |
      ▼
Application
      |
      ├──────────────► Database
      |                 ₹1,200
      |
      └──────────────► Cache
                        ₹1,200
```

After the write completes successfully, both locations contain the updated value.

## 3. How Write-Through Works

The write operation follows these steps:

1. The application receives a create or update request.
2. It writes the new data to the database.
3. If the database write succeeds, it updates the corresponding cache entry.
4. The application returns success after both operations complete.

Request flow:

```text
             Update Request
                    |
                    ▼
                Application
                    |
                    ▼
               Update Database
                    |
              ┌─────┴─────┐
              |           |
           Success       Failure
              |           |
              ▼           ▼
          Update Cache   Return Error
              |
              ▼
         Cache Updated
              |
              ▼
         Return Success
```

The database remains the source of truth. The cache contains a copy of the data used to accelerate reads.

## 4. Practical Example

Assume a product has the following information:

```python
product = {
    "id": 101,
    "name": "Laptop",
    "price": 65000
}
```

The application has already cached this product.

An administrator changes its price to ₹68,000.

The expected state after a successful Write-Through operation:

```text
Database:
{
    "id": 101,
    "name": "Laptop",
    "price": 68000
}

Cache:
{
    "id": 101,
    "name": "Laptop",
    "price": 68000
}
```

The next read can return the updated value from the cache without querying the database.

## 5. Write-Through vs Cache-Aside

These two strategies solve related problems but handle writes differently.

| Aspect | Cache-Aside | Write-Through |
|---|---|---|
| Cache population | On cache miss | During write operations |
| Database reads | On cache miss | On cache miss |
| Database writes | Direct application write | Part of the write-through operation |
| Cache updates | Usually invalidated or refreshed separately | Updated during the write path |
| Read behavior | May initially miss | Updated entries are already cached |
| Write latency | Generally lower | Generally higher |
| Cache consistency | Depends on invalidation and refresh | Better coordination on successful writes |

Neither strategy guarantees perfect consistency across independent systems. The exact failure handling matters.

## 6. Advantages of Write-Through

### 6.1 Updated Data Is Available in Cache

After a successful write-through operation, the cache contains the updated value.

The application does not need to wait for a future cache miss to refresh that entry.

### 6.2 Reduces Stale Reads After Successful Writes

When all writes follow the same write-through path, subsequent cache reads can return the updated value.

This is useful for applications where users expect recently updated information to be reflected quickly.

### 6.3 Simple Read Path

The application can continue using the usual cache-first read logic.

There is no additional cache refresh required when reading a record that was successfully updated through the write-through path.

### 6.4 Useful for Frequently Read Data

If data is frequently read after being updated, keeping the cache populated can avoid unnecessary database reads.

## 7. Disadvantages and Trade-offs

### 7.1 Higher Write Latency

A write operation now needs to update both the database and cache.

The overall operation can take longer than writing only to the database.

### 7.2 Every Write Can Generate Cache Work

Even data that is rarely requested may be written into the cache.

This can consume memory unnecessarily.

For applications with many writes and relatively few reads, this overhead may not be worthwhile.

### 7.3 Cache and Database Are Not Automatically Atomic

This is the most important limitation.

The database and cache are usually separate systems.

Consider this sequence:

1. Database update succeeds.
2. Cache update fails.
3. The database contains the new value.
4. The cache still contains the old value.

The application now has inconsistent state.

Write-Through does not automatically provide a distributed transaction across the database and cache.

### 7.4 Concurrent Updates Can Cause Ordering Problems

Imagine two requests updating the same product:

```text
Request A: Price = ₹1,200
Request B: Price = ₹1,500
```

If database writes and cache updates happen in different orders, an older value could overwrite a newer cache value.

Production implementations need to account for concurrent updates using techniques such as version checks, conditional updates, or serialized processing.

## 8. Handling Cache Update Failure

A production implementation must define what happens when the database succeeds but the cache update fails.

Example:

```text
Application
    |
    ▼
Database Update
    |
    ▼
Success
    |
    ▼
Cache Update
    |
    ▼
Failure
```

The database now contains the correct value, but the cache may contain outdated information.

There are several possible approaches.

### Option 1: Invalidate the Cache

If updating the cache fails, attempt to delete the existing cache entry.

The next read will fetch fresh data from the database.

```python
database.update_product(product_id, updated_data)

try:
    cache.set(cache_key, updated_data)
except Exception:
    cache.delete(cache_key)
```

This is a useful fallback, although deletion can also fail.

### Option 2: Retry Cache Updates

The application can retry the failed cache update.

Retries should be bounded and use backoff to avoid putting additional pressure on an unhealthy cache service.

### Option 3: Use a Reliable Event-Based Update

For systems where cache refresh must eventually happen, the application can publish a reliable event after the database transaction commits.

A background consumer processes the event and updates or invalidates the cache.

A transactional outbox is one way to ensure the database update and event publication are coordinated.

The important detail is that the event should be recorded reliably as part of the database transaction. Publishing an event independently after a commit can itself fail.

## 9. When Should You Use Write-Through?

Write-Through can be useful when:

- Data is read frequently after being updated.
- The application wants to keep recently updated cache entries populated.
- The write overhead is acceptable.
- Cache updates can be coordinated and failure handling is clearly defined.

Typical examples:

| Application | Example |
|---|---|
| E-commerce | Product details and catalog information |
| SaaS | User settings and application configuration |
| Content platforms | Frequently accessed content metadata |
| Internal business applications | Frequently read reference records |

It may be less attractive for workloads with extremely high write volume and low read frequency.

## 10. Important Production Considerations

Before implementing Write-Through, consider these points:

1. **Database remains authoritative:** The cache should not become the only reliable copy of important application data.
2. **Define failure behavior:** Decide what happens when the database succeeds but the cache update fails.
3. **Handle concurrent writes:** Prevent older updates from overwriting newer cache values.
4. **Use consistent key formats:** All application instances should identify the same record using the same cache key.
5. **Avoid unnecessary cache population:** Do not cache every record blindly.
6. **Consider expiration:** Write-Through does not remove the need for TTL and eviction policies.
7. **Account for multiple writers:** If other services or administrative scripts modify the database directly, they can bypass the write-through path and leave stale cache entries.

## 11. Engineering Takeaway

Write-Through keeps cache updates close to database writes, which can make frequently accessed data easier to serve after an update.

However, updating two separate systems does not make the operation atomic.

A database write can succeed while a cache write fails. Concurrent requests can also introduce ordering problems.

For production systems, the write strategy must include a clear recovery mechanism, not just a successful-path implementation.

**Next:** We will examine Write-Behind Caching, where the application updates the cache first and database persistence happens asynchronously.
