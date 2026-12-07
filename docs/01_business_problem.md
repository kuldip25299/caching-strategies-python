# 01. The Business Problem: Why Applications Need Caching

## 1. The Problem

As an application grows, the number of requests it receives increases.

Consider an e-commerce application where users frequently browse product pages.

Every time a user opens a product page, the application may need to:

1. Fetch product details from the database.
2. Fetch product pricing.
3. Fetch inventory information.
4. Fetch product ratings and reviews.

Now imagine the same popular product is accessed by 5,000 users within a short period.

If every request independently queries the database, the application executes thousands of repeated queries for information that may not have changed.

The database is doing the same work again and again.

This is one of the common reasons database load increases as application traffic grows.

## 2. Understanding the Problem With an Example

Assume an application has the following request pattern:

- 5,000 users request the same product.
- Each request executes one database query.
- The product information changes only occasionally.

Without caching:

```text
User 1 ──────┐
User 2 ──────┤
User 3 ──────┤
User 4 ──────┤
             │
             ▼
       Application
             │
             ▼
          Database
             │
       5,000 Queries
```

Even though all users request the same product, the database handles every request independently.

The problem is not necessarily that the database is slow. The problem is that the application repeatedly asks it for the same information.

## 3. Why This Becomes a Production Problem

Repeated database queries create several problems.

### 3.1 Increased Database Load

Every query consumes database resources, including CPU, memory, connections, and disk or buffer-cache activity.

As traffic increases, repeated queries compete for those resources.

Eventually, the database may become the bottleneck.

### 3.2 Higher Response Time

When the database is under heavy load, queries may take longer to execute.

Requests that were previously fast can become slow because they are waiting for database resources.

### 3.3 Connection Pool Exhaustion

Applications generally maintain a limited number of database connections.

If many requests execute database operations simultaneously, connections can become occupied.

New requests may have to wait until a connection becomes available.

### 3.4 Infrastructure Costs

Handling unnecessary database traffic may require larger database instances, additional read replicas, or more infrastructure capacity.

Some of that cost could be avoided if frequently requested data were served from a faster storage layer.

## 4. Introducing Caching

Caching solves this problem by temporarily storing frequently accessed data in a faster storage layer.

Instead of querying the database for every request, the application first checks whether the requested data is already available in the cache.

If it is available, the application returns the cached value.

If it is not available, the application fetches the data from the database and stores a copy in the cache.

This is the basic idea behind a cache-aside strategy.

With caching:

```text
User Requests
      |
      ▼
  Application
      |
      ▼
   Check Cache
      |
      ├──── Cache Hit ────► Return Cached Data
      |
      └──── Cache Miss
                |
                ▼
             Database
                |
                ▼
          Store in Cache
                |
                ▼
          Return Data
```

The database is no longer required to serve every repeated request.

## 5. Comparing Both Approaches

Consider the same example:

- 5,000 users request the same product.
- The product information remains unchanged during these requests.
- The first request populates the cache.
- The remaining requests access the cached value.

| Metric | Without Cache | With Cache |
|---|---:|---:|
| Total requests | 5,000 | 5,000 |
| Database queries | 5,000 | 1 |
| Cache lookups | 0 | 5,000 |
| Repeated database reads | Yes | Mostly avoided |

This is an illustrative scenario, not a performance benchmark. Actual results depend on cache hit ratio, expiration, concurrent requests, and the application's access pattern.

The important point is that repeated reads can be served without repeatedly querying the database.

## 6. Where Caching Is Useful

Caching is particularly useful when data is read frequently but does not change on every request.

Some common production use cases include:

### E-commerce Applications

- Product details
- Product categories
- Pricing information
- Product reviews and ratings

### Financial Applications

- Stock instrument details
- Historical market data
- Company fundamentals
- Frequently requested market summaries

### Social Applications

- User profile information
- Public posts
- Feed metadata
- Frequently accessed content

### API Platforms

- Configuration data
- Reference data
- Expensive API responses
- Frequently requested resources

Not every piece of data should be cached. Frequently changing information, strongly consistent operations, and data with expensive invalidation requirements need more careful treatment.

## 7. Caching Introduces New Problems

Caching reduces database reads, but it also introduces another layer of state that the application must manage.

For example, consider this situation:

1. A product price is ₹1,000 in the database.
2. The application caches the product price.
3. An administrator changes the price to ₹1,200.
4. The cache still contains ₹1,000.
5. Users continue receiving the old price.

The database is correct, but the application returns outdated information.

This is called a **stale cache** problem.

Other challenges include:

- Cache expiration: When should cached data be removed?
- Cache invalidation: How should outdated entries be refreshed or deleted?
- Cache eviction: What happens when cache memory is full?
- Cache stampede: What happens when many requests encounter the same expired key?
- Cache failure: How should the application behave when the cache is unavailable?

These problems are just as important as implementing the cache itself.

## 8. What We Will Build

In this repository, we will use Python to understand and implement caching strategies step by step.

We will start with a simple in-memory cache and gradually introduce more realistic scenarios.

The implementation will cover:

1. Basic in-memory caching.
2. Cache-aside strategy.
3. Write-through caching.
4. Write-behind caching.
5. TTL-based expiration.
6. LRU eviction.
7. Cache invalidation.
8. Cache stampede prevention.

We will use a simulated database so that the examples remain easy to run without requiring Redis or an external database.

## 9. Engineering Takeaway

Caching is one of the simplest ways to reduce repeated database reads, but introducing it without considering data freshness can create correctness problems.

In production, the decision to cache something should consider:

- How frequently the data is accessed.
- How frequently the data changes.
- How much latency the database query adds.
- How stale the application can afford the data to be.
- How the application will refresh or invalidate cached values.

A good caching strategy starts with understanding the data access pattern, not simply adding Redis or another caching system.

**Next:** We will look at caching fundamentals, including cache hits, cache misses, hit ratios, cache storage, and how an application interacts with a cache.
