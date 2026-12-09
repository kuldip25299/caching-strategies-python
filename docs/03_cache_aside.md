# 03. Cache-Aside Pattern

## 1. What Is Cache-Aside?

Cache-Aside is a caching strategy where the application manages the interaction between the cache and the database.

The application first checks whether the requested data exists in the cache.

- If the data exists, it returns the cached value.
- If the data does not exist, it fetches the data from the database.
- After fetching the data, it stores a copy in the cache.
- Future requests can retrieve the same data directly from the cache.

The application is responsible for loading data into the cache when needed.

This pattern is also known as *Lazy Loading* because data is loaded into the cache only when an application requests it.

## 2. Why Use Cache-Aside?

Consider an application that displays product details.

A product may be requested thousands of times, but its information might change only a few times throughout the day.

Without caching, every request executes a database query.

With Cache-Aside, the application fetches the product from the database once when the cache is empty. Subsequent requests can reuse the cached result.

This reduces repeated database reads without requiring every database record to be loaded into the cache in advance.

## 3. How Cache-Aside Works

The read flow contains three main steps.

### Step 1: Check the Cache

When a request arrives, the application checks the cache using the requested key.

For example:

```text
Key: product:101
```

If the key exists, the application returns the cached value.

This is a cache hit.

### Step 2: Fetch From the Database

If the requested key does not exist, the application queries the database.

This is a cache miss.

The database returns the requested product information.

### Step 3: Populate the Cache

After receiving the database response, the application stores the result in the cache.

The application then returns the result to the user.

The next request for the same product can be served from the cache.

## 4. Request Flow

```text
             User Request
                   |
                   ▼
              Application
                   |
                   ▼
               Check Cache
                   |
             ┌─────┴─────┐
             │           │
          Cache Hit   Cache Miss
             │           │
             ▼           ▼
        Return Data   Query Database
                         |
                         ▼
                    Store in Cache
                         |
                         ▼
                     Return Data
```

The database is queried only when the requested data is missing from the cache, assuming the cache lookup and population succeed.

## 5. Practical Example

Consider a product with the following information:

```python
product = {
    "id": 101,
    "name": "Laptop",
    "price": 65000
}
```

Assume the application receives three requests for the same product.

### First Request

The application checks:

```text
Cache: product:101
```

The key does not exist.

The application queries the database, receives the product details, and stores them in the cache.

```text
Cache Miss
    |
    ▼
Database Query
    |
    ▼
Cache Population
    |
    ▼
Return Product
```

### Second Request

The application checks the same key.

The product is already available in the cache.

```text
Cache Hit
    |
    ▼
Return Cached Product
```

No database query is required.

### Third Request

The same process happens again.

The application returns the cached product.

### Overall Result

| Request | Cache Result | Database Query |
|---|---|---|
| Request 1 | Miss | Yes |
| Request 2 | Hit | No |
| Request 3 | Hit | No |

Three requests resulted in only one database query.

This is the primary benefit of Cache-Aside.

## 6. Cache-Aside Read Implementation

The following pseudocode demonstrates the basic logic:

```python
def get_product(product_id):

    key = f"product:{product_id}"

    # Step 1: Check cache
    product = cache.get(key)

    if product is not None:
        return product

    # Step 2: Fetch from database
    product = database.get_product(product_id)

    if product is None:
        return None

    # Step 3: Store in cache
    cache.set(key, product)

    return product
```

The application controls all three operations:

- Cache lookup.
- Database query.
- Cache population.

The cache does not independently know when it should load data from the database.

## 7. What Happens When Data Changes?

Reading data is only part of the problem.

Consider the following scenario:

Initial database value:

```text
product:101 = ₹1,000
```

Initial cache value:

```text
product:101 = ₹1,000
```

An administrator updates the product price in the database:

```text
Database:
product:101 = ₹1,200
```

But the cache still contains:

```text
Cache:
product:101 = ₹1,000
```

If the application reads from the cache, users may continue receiving the old price.

This is called stale cache data.

A common Cache-Aside write strategy is to update the database first and then invalidate the corresponding cache entry.

### Cache Invalidation Flow

```text
          Update Request
                |
                ▼
          Update Database
                |
                ▼
       Delete Cache Entry
                |
                ▼
          Return Success
```

When the next read request arrives:

1. The application checks the cache.
2. The entry is missing.
3. The application fetches the latest database value.
4. The application stores the new value in the cache.

Example:

```python
def update_product(product_id, updated_data):

    database.update_product(product_id, updated_data)

    cache.delete(f"product:{product_id}")
```

This approach reduces the chance of serving outdated cached values.

However, database updates and cache deletion are separate operations. If the database update succeeds but cache invalidation fails, stale data may remain available.

Production systems need to account for this failure scenario.

## 8. Handling Cache Misses for Non-Existent Data

Another important scenario occurs when the requested record does not exist in the database.

For example:

```text
Request: product:999

Cache: Missing
Database: Missing
```

If the application does not cache this result, every repeated request will query the database again.

This can become a problem when clients repeatedly request invalid IDs.

One solution is **negative caching**.

Negative caching stores a marker indicating that a record does not exist.

For example:

```text
Key: product:999
Value: NOT_FOUND
TTL: 30 seconds
```

The application can return a not-found response without querying the database again during that period.

Negative cache entries should generally have shorter expiration times because a previously missing record may be created later.

The implementation must also distinguish between a missing cache key and a cached negative result.

## 9. Advantages of Cache-Aside

### 9.1 Simple to Implement

The application explicitly controls cache lookups, database reads, and cache population.

This makes the pattern easy to understand and implement.

### 9.2 Loads Only Requested Data

The application does not need to preload every database record.

Only requested records are added to the cache.

This is useful when an application has a large dataset but only a subset of records receives frequent traffic.

### 9.3 Reduces Database Read Traffic

Repeated requests for the same cached data can be served without additional database queries.

This helps reduce database pressure during read-heavy workloads.

### 9.4 Cache Failure Does Not Have to Stop Reads

If the cache becomes unavailable, the application can fall back to the database.

This allows the application to continue serving requests, provided the database can handle the additional traffic.

## 10. Disadvantages and Trade-offs

### 10.1 Cache Miss Adds Latency

The first request for an uncached key must access both the cache and the database.

It may be slower than a direct database read because of the additional cache lookup.

### 10.2 Stale Data Is Possible

If the database changes but the cache entry is not invalidated or refreshed, the application may return outdated information.

### 10.3 Cache Stampede

If a popular cache entry expires, many requests may encounter a cache miss simultaneously.

All of them may query the database at the same time.

This can create a sudden spike in database traffic.

We will examine this problem separately later in the repository.

### 10.4 Cache and Database Are Not Updated Atomically

The database and cache are separate systems.

A database update may succeed while cache invalidation fails.

Applications need a recovery strategy for this situation.

### 10.5 Cache Capacity Is Limited

Caching every requested record indefinitely can consume too much memory.

TTL and eviction policies are needed to control cache growth.

## 11. When Should You Use Cache-Aside?

Cache-Aside is a good choice when:

- The application has frequent read operations.
- The same records are requested repeatedly.
- Data does not change on every request.
- The application can tolerate a defined amount of staleness.
- The application should control when data enters the cache.

Typical use cases include:

| Application | Data to Cache |
|---|---|
| E-commerce | Product details and categories |
| Financial platforms | Company information and historical data |
| Social platforms | User profiles and public content |
| SaaS applications | Configuration and reference data |
| API platforms | Frequently requested API responses |

It is less suitable for data that requires strict read-after-write consistency unless the application explicitly handles cache invalidation or bypasses the cache for sensitive reads.

## 12. Engineering Considerations

Before using Cache-Aside in production, consider the following:

1. **Choose meaningful cache keys:** Use a predictable key format to make entries easier to manage.
2. **Set an appropriate TTL:** Avoid keeping data in the cache indefinitely unless there is a clear reason.
3. **Invalidate after updates:** Remove or refresh cached entries when the underlying data changes.
4. **Handle cache failures:** Decide whether to fall back to the database and protect the database from sudden traffic spikes.
5. **Avoid caching everything:** Cache data based on actual access patterns and query cost.
6. **Handle concurrent cache misses:** Prevent multiple requests from performing the same expensive database operation unnecessarily.
7. **Monitor hit and miss ratios:** Use actual workload data to evaluate whether caching is helping.

## 13. Key Takeaways

Cache-Aside is a straightforward strategy where the application checks the cache first and loads missing data from the database.

Its biggest advantage is that it reduces repeated database reads without requiring the entire dataset to be cached in advance.

However, the application must handle stale data, cache invalidation, cache failures, and concurrent misses correctly.

**The important production decision is not just when to cache data, but also how to keep that data useful after the underlying database changes.**

**Next:** We will implement the basic in-memory cache in Python and observe how cache hits, cache misses, and repeated requests affect database query counts.
