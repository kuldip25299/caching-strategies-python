# Cache Invalidation

## 1. The Problem: Cached Data Becomes Outdated

Caching improves read performance by storing frequently requested data closer to the application.

But there is a problem.

What happens when the original data changes?

Imagine an e-commerce application where product information is stored in a database and cached for faster access.

Initially, the database contains:

```text
Product ID: 101
Name: Laptop
Price: ₹75,000
```

The application reads this product and stores it in the cache.

```text
Database:
Product 101 → ₹75,000

Cache:
Product 101 → ₹75,000
```

Now an administrator updates the product price:

```text
Database:
Product 101 → ₹80,000
```

But the cache still contains:

```text
Cache:
Product 101 → ₹75,000
```

The next user request may receive the old price even though the database has already been updated.

This is called **stale cache data**.

The application needs a way to remove or refresh outdated cache entries when the underlying data changes.

That process is known as cache invalidation.

## 2. What Is Cache Invalidation?

Cache invalidation is the process of removing or updating cached data when the original data changes.

The goal is to prevent the application from continuing to serve data that is no longer valid.

There are three common approaches:

1. Delete the cached entry after a database update.
2. Update the cached entry with the new value.
3. Allow the entry to expire using a TTL.

Each approach has different consistency and operational trade-offs.

## 3. Strategy 1: Delete the Cache After a Database Update

This is one of the most common approaches, particularly with the Cache-Aside pattern.

The application updates the database first and then removes the corresponding cache entry.

### Request Flow

```text
        Update Product
              |
              v
       Update Database
              |
              v
       Delete Cache Key
              |
              v
        Return Response
```

Example:

Before the update:

```text
Database:
Product 101 → ₹75,000

Cache:
Product 101 → ₹75,000
```

Application updates the database:

```text
Database:
Product 101 → ₹80,000
```

Then deletes the cached entry:

```text
Database:
Product 101 → ₹80,000

Cache:
Product 101 → Not Found
```

When the next request arrives:

1. The application checks the cache.
2. The cache returns a miss.
3. The application reads the updated value from the database.
4. The application stores the new value in the cache.
5. The application returns the updated product.

### Why Delete Instead of Update?

Deleting the cache entry is often simpler than trying to update every possible cached representation.

For example, a product may appear in:

- Product detail cache.
- Product listing cache.
- Category listing cache.
- Search result cache.

Updating every affected cached object can become complicated.

Deleting the relevant entries allows the application to rebuild them from the database when needed.

However, the application must know which cache keys are affected.

## 4. Strategy 2: Update the Cache After a Database Update

Another approach is to update the cached value directly after successfully updating the database.

### Request Flow

```text
        Update Product
              |
              v
       Update Database
              |
              v
        Update Cache
              |
              v
        Return Response
```

Example:

Before:

```text
Database:
Product 101 → ₹75,000

Cache:
Product 101 → ₹75,000
```

After the update:

```text
Database:
Product 101 → ₹80,000

Cache:
Product 101 → ₹80,000
```

The next read can return the updated value directly from the cache.

### Advantages

- Avoids an additional cache miss after an update.
- Keeps the cache warm.
- Can work well when the application knows exactly which cached representation changed.

### Disadvantages

- The application must correctly construct the updated cached value.
- Multiple cache keys may represent the same underlying record.
- Partial failures can leave the database and cache inconsistent.
- Concurrent updates can cause an older value to overwrite a newer one.

Updating the cache directly is useful when cache structures are simple and the application has reliable control over all affected keys.

## 5. Strategy 3: TTL-Based Expiration

TTL stands for Time To Live.

Instead of explicitly deleting or updating a cached entry after every database change, the application allows the entry to expire after a configured duration.

Example:

```text
Product 101:
Cached Price = ₹75,000
TTL = 60 seconds
```

If the database price changes during that period, the cache may continue returning the old value until expiration.

After the TTL expires:

1. The cache entry is removed or treated as expired.
2. The next request fetches the latest database value.
3. The cache is populated again.

### Advantages

- Simple to configure.
- Automatically limits how long an entry can remain stale.
- Reduces the need for explicit invalidation in some workloads.

### Disadvantages

- Data can remain stale until expiration.
- Short TTLs increase database traffic.
- Long TTLs increase the potential stale-data window.
- Expiration alone does not guarantee immediate consistency.

TTL is useful when a small amount of staleness is acceptable.

For example, a product description may tolerate a short delay before an update appears. A payment balance generally needs much stricter handling.

## 6. The Cache-Aside Invalidation Pattern

For many backend applications, a practical default is:

**Update the database first, then delete the corresponding cache entry.**

Example:

```python
def update_product(product_id, new_price):
    # 1. Update the database
    database.update_product_price(product_id, new_price)

    # 2. Invalidate the cached product
    cache.delete(f"product:{product_id}")

    return True
```

The next read repopulates the cache from the database.

This approach is straightforward, but it has an important failure scenario.

### What If the Database Update Succeeds but Cache Deletion Fails?

Consider this sequence:

```text
1. Database update succeeds.
2. Cache deletion fails.
3. Old cached value remains.
4. Future reads return stale data.
```

The database is correct, but the cache is not.

This is one of the main reliability problems with cache invalidation.

A database transaction cannot automatically make an independent Redis operation atomic.

The application needs a strategy for handling failed invalidation.

Possible approaches include:

- Retry cache deletion.
- Use a durable event or message to process invalidation.
- Use an outbox pattern to record the invalidation event as part of the database transaction.
- Use TTL as an additional upper bound on stale data.

For critical systems, simply logging the failed deletion is not enough.

## 7. The Race Condition: A More Difficult Invalidation Problem

Even if database updates and cache deletion usually work, concurrent requests can still produce stale data.

Consider this sequence:

```text
Request A: Reads Product 101 from database
            Price = ₹75,000

Request B: Updates Product 101 in database
            Price = ₹80,000

Request B: Deletes Product 101 from cache

Request A: Writes its previously read value to cache
            Price = ₹75,000
```

The final state becomes:

```text
Database:
Product 101 → ₹80,000

Cache:
Product 101 → ₹75,000
```

The cache has become stale again even though the invalidation succeeded.

This happens because Request A read an older database value and populated the cache after Request B had already invalidated it.

Deleting the key alone does not eliminate this race condition.

### Possible Solutions

Depending on the consistency requirements and workload, consider:

**1. Versioned cache entries**

Store a version number alongside the cached value.

Before accepting a cache write, compare its version with the current known version. Reject older data.

**2. Write coordination**

Use a lock or another coordination mechanism to control cache population and updates for the same key.

This adds complexity and can create contention.

**3. Delayed invalidation**

In some systems, invalidation is repeated after a short delay to reduce the chance of an earlier in-flight read repopulating stale data.

This is a mitigation, not a strict consistency guarantee.

**4. Short TTL**

A short TTL limits how long stale data can survive, but does not prevent the race itself.

The right solution depends on how expensive stale reads are and how frequently updates happen.

## 8. Cache Invalidation Across Multiple Keys

Invalidating one cache key is relatively simple.

Real applications often cache the same database record in several different forms.

For example, Product 101 might be available through:

```text
product:101
product:101:details
category:laptops
products:featured
search:laptop
```

When Product 101 changes, which keys need to be invalidated?

Deleting only `product:101` may leave outdated product information in category listings or search results.

There are a few ways to handle this.

### A. Explicit Key Tracking

Maintain a clear mapping between database records and cache keys that depend on them.

When a record changes, invalidate all known related keys.

This works well when the cache structure is predictable.

### B. Cache Namespaces or Versioning

Include a version or generation number in cache keys.

For example:

```text
products:v1:category:laptops
products:v2:category:laptops
```

After a relevant update, increment the version.

New requests use the new namespace, leaving old entries unused until expiration or eviction.

This can simplify bulk invalidation, although it requires careful management of versions and memory.

### C. Tag-Based Invalidation

Associate cached entries with tags.

Example:

```text
Cache Entry:
search:laptop:page:1

Tags:
product:101
category:laptops
```

When Product 101 changes, the application invalidates entries associated with `product:101`.

Tag-based invalidation can be useful for complex applications, but it generally requires additional bookkeeping or infrastructure support.

## 9. Cache Invalidation in Distributed Systems

In a single application instance, cache invalidation may be relatively straightforward.

In a distributed application, multiple services or application instances may access cached data.

Consider:

```text
             Load Balancer
                   |
          -------------------
          |        |        |
        App 1    App 2    App 3
          |        |        |
          -------------------
                   |
               Database
```

If each application instance maintains its own local cache, invalidating the cache on App 1 does not automatically invalidate the entries on App 2 and App 3.

The application needs a way to communicate cache changes.

Common approaches include:

- A shared distributed cache such as Redis.
- Pub/Sub notifications.
- Message queues or event streams.
- Database change data capture (CDC).

For example, after a product update:

```text
Database Update
      |
      v
Publish ProductUpdated Event
      |
      v
-----------------------------
|            |              |
App 1        App 2          App 3
|            |              |
Invalidate   Invalidate     Invalidate
Local Cache  Local Cache    Local Cache
```

This allows multiple application instances to react to the same change.

However, event delivery can be delayed or fail. Consumers should be designed to handle duplicate events and retries.

## 10. Practical Comparison

| Strategy | How It Works | Main Trade-off |
|---|---|---|
| Delete Cache | Remove the entry after DB update | Next read causes a cache miss |
| Update Cache | Replace cached value after DB update | Must update every affected representation |
| TTL | Expire after a configured duration | Data can remain stale until expiration |
| Event-Based | Publish changes for consumers to process | Event delivery and processing are asynchronous |

These strategies are not mutually exclusive.

For example, an application can delete a cache key after a database update, publish an invalidation event for other application instances, and still configure TTL as a safety net.

## 11. Production Recommendations

A few practical rules help avoid common cache invalidation problems.

**Update the database before invalidating the cache**

For Cache-Aside systems, this is usually safer than deleting the cache first. Otherwise, a concurrent read may fetch the old database value and repopulate the cache before the database update completes.

**Keep cache keys predictable**

Use a consistent naming convention. It becomes much easier to identify and invalidate related entries.

Example:

```text
product:{product_id}
user:{user_id}
order:{order_id}
```

**Use TTL as a safety net**

Even when explicit invalidation is implemented, TTL can limit how long an overlooked stale entry remains available.

**Make invalidation retryable**

Cache deletion should be safe to repeat. A failed operation should not silently leave stale data indefinitely.

**Think about concurrent reads and writes**

The order of database reads, cache writes, and invalidation matters. Test race conditions rather than assuming sequential request behavior.

**Choose consistency based on the data**

Product descriptions, recommendation results, and public content may tolerate some staleness.

Payment status, account balances, and transaction records need stricter consistency controls. A cache should not become the authoritative source for financial state.

## 12. What We Will Implement

In the next practical implementation, we will build cache invalidation using Python.

The example will include:

- An in-memory database.
- A cache with product records.
- A read operation using Cache-Aside.
- A database update operation.
- Cache deletion after a successful update.
- A demonstration showing how stale data is avoided after invalidation.

We will also demonstrate what happens when the cache is not invalidated.

The implementation will remain dependency-free so the behavior is easy to understand.

---

**Next file:** `docs/09_cache_stampede.md`
