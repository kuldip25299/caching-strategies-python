# 02. Caching Fundamentals

## 1. What Is Caching?

Caching is a technique used to store frequently accessed data in a faster storage layer so that future requests can retrieve it without repeating the original expensive operation.

In backend applications, the original operation is often a database query, an external API call, or an expensive computation.

Instead of performing that operation every time, the application stores its result in a cache and reuses it when possible.

A typical caching flow looks like this:

```text
             User Request
                   |
                   ▼
              Application
                   |
                   ▼
                Cache
                   |
             ┌─────┴─────┐
             │           │
          Hit           Miss
             │           │
             ▼           ▼
        Return Data   Fetch from DB
                         |
                         ▼
                    Store in Cache
                         |
                         ▼
                     Return Data
```

The cache sits between the application and the original data source.

Its purpose is to reduce repeated work.

## 2. Cache Hit

A cache hit happens when the requested data is already available in the cache.

For example:

```text
Application requests: product:101

Cache:
{
    "product:101": {
        "name": "Laptop",
        "price": 65000
    }
}

Result: Cache Hit
```

The application can return the cached data directly without querying the database.

Cache hits are generally faster than fetching the same information from a database or remote service.

## 3. Cache Miss

A cache miss happens when the requested key is not available in the cache.

For example:

```text
Application requests: product:202

Cache:
{
    "product:101": {
        "name": "Laptop",
        "price": 65000
    }
}

Result: Cache Miss
```

The application must fetch the requested data from its original source.

A typical flow:

1. Check the cache for the requested key.
2. If the key does not exist, query the database.
3. Store the returned value in the cache.
4. Return the value to the user.

The next request for the same key may become a cache hit.

## 4. Cache Hit Ratio

Cache hit ratio measures how many cache requests are successfully served from the cache.

It helps us understand how effectively the cache is being used.

Formula:

\[
\text{Hit Ratio} =
\frac{\text{Cache Hits}}{\text{Total Cache Requests}} \times 100
\]

Example:

Assume an application receives 10,000 cache requests.

- Cache hits: 8,000
- Cache misses: 2,000

\[
\text{Hit Ratio} =
\frac{8000}{10000} \times 100 = 80\%
\]

The cache hit ratio is 80%.

This means 8 out of every 10 cache requests were served without fetching the data from the original source.

### Cache Miss Ratio

The cache miss ratio represents the percentage of requests that were not served from the cache.

\[
\text{Miss Ratio} =
\frac{\text{Cache Misses}}{\text{Total Cache Requests}} \times 100
\]

For the same example:

\[
\text{Miss Ratio} =
\frac{2000}{10000} \times 100 = 20\%
\]

A high hit ratio is generally desirable for workloads where repeated reads are common.

However, a high hit ratio does not automatically mean the caching strategy is good. Data freshness, memory usage, and the cost of cache lookups also matter.

## 5. Cache Latency

Latency is the time required to retrieve data from a storage layer.

Consider this illustrative comparison:

| Operation | Example Latency |
|---|---:|
| In-memory cache lookup | 1 ms |
| Database query | 20 ms |
| External API request | 150 ms |

These are example values, not fixed performance guarantees.

Actual latency depends on hardware, network distance, workload, database indexes, cache implementation, and many other factors.

The reason caching helps is that a cache lookup can often avoid a more expensive operation.

One important detail: a cache hit does not make the entire request take only 1 ms. Application processing, network communication, serialization, and other operations still contribute to total response time.

## 6. Cache Key and Cache Value

A cache stores information using a key-value structure.

**Cache key:** A unique identifier used to locate an entry.

**Cache value:** The data associated with that key.

Example:

```python
cache = {
    "product:101": {
        "id": 101,
        "name": "Laptop",
        "price": 65000
    },
    "user:501": {
        "id": 501,
        "name": "John"
    }
}
```

Here:

- `product:101` is a cache key.
- The product dictionary is its value.
- `user:501` is another cache key.
- The user dictionary is its value.

A good key structure makes cache entries easier to identify, organize, and invalidate.

For example:

```text
product:101
user:501
stock:INFY
company:INFOSYS
```

In production, keys should also account for relevant dimensions such as tenant, locale, permissions, or data version when those dimensions affect the returned value.

## 7. Cache Storage

A cache can be implemented using different storage mechanisms depending on the application's requirements.

### 7.1 In-Memory Cache

An in-memory cache stores data inside the application's process memory.

Python example:

```python
cache = {}

cache["product:101"] = {
    "name": "Laptop",
    "price": 65000
}

product = cache.get("product:101")

print(product)
```

Advantages:

- Very fast access.
- Simple implementation.
- No external service required.
- Useful for local application-level caching.

Limitations:

- Data is lost when the process restarts.
- Each application instance has its own cache.
- Memory is limited by the application process.
- Cache updates are not automatically shared across instances.

### 7.2 Distributed Cache

A distributed cache runs separately from the application and can be accessed by multiple application instances.

Common examples include Redis and Memcached.

```text
              Application 1
                    |
                    |
              Application 2
                    |
                    ▼
              Distributed Cache
                    |
                    ▼
                 Database
```

Advantages:

- Multiple application instances can share cached data.
- Cache storage is independent of application process memory.
- Can support larger cache workloads.

Limitations:

- Requires network communication.
- Introduces another service to operate.
- Cache availability becomes an infrastructure concern.
- Serialization and network latency add overhead.

A distributed cache is useful when multiple application instances need access to the same cached data.

## 8. Time To Live (TTL)

Time To Live (TTL) defines how long a cache entry should remain valid.

For example, suppose product details are cached for 60 seconds.

```text
Key: product:101
Value: Laptop details
TTL: 60 seconds
```

After the entry expires, the cache should no longer serve it as a valid entry.

The application can then fetch fresh data from the original source and populate the cache again.

TTL is useful when data changes occasionally and the application can tolerate a limited period of staleness.

However, TTL alone does not guarantee that the cache is always fresh. Data can change immediately after an entry is cached.

We will implement TTL-based expiration in a later example.

## 9. Cache Eviction

Cache eviction is the process of removing entries from a cache.

It becomes important when cache storage has limited capacity.

For example, an application may have memory available for only 10,000 cache entries but receives requests for 100,000 different keys.

The cache needs a strategy to decide which entries should be removed.

Common eviction policies include:

| Policy | How It Works |
|---|---|
| LRU | Removes the least recently used entry |
| LFU | Removes the least frequently used entry |
| FIFO | Removes the oldest inserted entry |
| TTL-based | Removes entries after their expiration time |

Different workloads benefit from different eviction policies.

For example, LRU can work well when recently accessed data is likely to be requested again.

We will implement LRU eviction later in this repository.

## 10. Cache Consistency

Cache consistency describes how closely cached data reflects the current state of the original data source.

Consider this example:

```text
Database:
product:101 = ₹1,000

Cache:
product:101 = ₹1,000
```

An administrator updates the database:

```text
Database:
product:101 = ₹1,200

Cache:
product:101 = ₹1,000
```

Now the cache contains outdated information.

The application may continue returning ₹1,000 even though the database contains ₹1,200.

This is a cache consistency problem.

Common approaches to managing it include:

- Expiring entries using TTL.
- Invalidating cache entries after database updates.
- Updating the cache when the database changes.
- Using version numbers or event-driven invalidation.

There is no single strategy that works for every application.

The right choice depends on how fresh the data needs to be and how much complexity the application can tolerate.

## 11. Cache-Aside: A Common Request Pattern

Cache-aside is one of the most commonly used caching patterns.

The application is responsible for checking the cache and loading missing data.

The flow:

```text
              Request
                 |
                 ▼
             Check Cache
                 |
          ┌──────┴──────┐
          │             │
       Cache Hit     Cache Miss
          │             │
          ▼             ▼
      Return Data   Query Database
                        |
                        ▼
                   Update Cache
                        |
                        ▼
                    Return Data
```

The application controls when data is loaded into the cache.

This approach is particularly useful when data is read frequently but does not change on every request.

We will implement this pattern in detail in the next documentation file.

## 12. Key Takeaways

Before moving to implementation, understand these concepts:

| Concept | Meaning |
|---|---|
| Cache Hit | Requested data exists in cache |
| Cache Miss | Requested data is not available in cache |
| Hit Ratio | Percentage of requests served from cache |
| Cache Key | Identifier used to locate cached data |
| Cache Value | Data stored against a key |
| TTL | Duration for which an entry remains valid |
| Eviction | Removing entries from cache |
| Cache Consistency | Keeping cached data aligned with the source |
| Distributed Cache | Shared cache accessed by multiple application instances |

Caching can significantly reduce repeated database work, but the design must account for expiration, eviction, consistency, and failure scenarios.

**Next:** We will implement the Cache-Aside pattern in Python and understand how an application handles cache hits, cache misses, database queries, and cache population.
