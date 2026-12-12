# 05. Write-Behind Caching

## 1. What Is Write-Behind Caching?

Write-Behind is a caching strategy where write operations are initially performed against the cache, while database updates are delayed and executed asynchronously.

Unlike Write-Through, the application does not wait for the database update to finish before completing the write operation.

Instead:

1. The application receives a write request.
2. The updated value is written to the cache.
3. The application acknowledges the write according to its durability contract.
4. A background worker processes pending changes.
5. The worker persists those changes to the database.

The main goal is to reduce write latency and combine multiple database writes when appropriate.

## 2. Why Do We Need Write-Behind?

Consider an application that receives frequent updates to product view counts.

Every time a user opens a product page, the application increments the view count.

If 10,000 users access the same product, updating the database for every individual request creates unnecessary write traffic.

With a traditional write approach:

```text id="p9ak4q"
10,000 Requests
       |
       ▼
10,000 Database Updates
```

With Write-Behind, the application can accumulate updates in the cache and periodically persist the latest value.

```text id="f2q9as"
10,000 Requests
       |
       ▼
      Cache
       |
       ▼
  Aggregate Updates
       |
       ▼
 Background Worker
       |
       ▼
    Database
```

Instead of performing a database write for every request, the system may persist aggregated changes less frequently.

This is useful for workloads where immediate database persistence is not required.

## 3. How Write-Behind Works

A typical Write-Behind workflow has two separate paths.

### Write Path

The application updates the cache and records the pending database change.

### Persistence Path

A background worker reads pending changes and writes them to the database.

The overall flow:

```text id="6zt5jc"
             Write Request
                   |
                   ▼
              Application
                   |
                   ▼
               Update Cache
                   |
                   ▼
            Record Pending Write
                   |
                   ▼
             Return Response


             Background Worker
                   |
                   ▼
            Read Pending Writes
                   |
                   ▼
             Update Database
                   |
                   ▼
             Mark Write Complete
```

The application can respond without waiting for the database operation.

However, this introduces an important requirement: pending writes must be stored reliably enough to survive failures.

## 4. Practical Example

Consider a product with the following initial view count:

```text id="39czhs"
Product ID: 101

Database:
views = 100
```

Now, 100 users access the product.

The application increments the cached view count:

```text id="c7jks5"
Cache:
views = 200

Database:
views = 100
```

The database is temporarily behind the cache.

A background worker later persists the updated value:

```text id="p4sk7a"
Cache:
views = 200

Database:
views = 200
```

The database eventually catches up with the cache.

This period between accepting the update and persisting it is an example of eventual consistency.

## 5. Write-Through vs Write-Behind

Both strategies update the cache and database, but the timing is different.

| Behavior | Write-Through | Write-Behind |
|---|---|---|
| First write target | Database, then cache | Cache and pending-write mechanism |
| Database update | During the request | Asynchronously |
| Response latency | Includes database write latency | Can avoid waiting for database persistence |
| Database consistency | Updated before successful response | Database may temporarily lag |
| Data loss risk | Partial synchronization failures | Pending writes may be lost without durable handling |
| Implementation complexity | Moderate | Higher |
| Suitable workload | Read and write workloads needing updated cache values | High-volume writes that tolerate delayed persistence |

Write-Behind can improve write throughput, but the system must handle pending writes correctly.

## 6. Advantages of Write-Behind

### 6.1 Lower Write Latency

The application does not need to wait for every database write to complete.

This can reduce the time spent handling write requests.

### 6.2 Reduced Database Write Traffic

Multiple updates can be combined before being persisted.

For example, instead of executing 100 individual database updates to increment a counter, the system may persist one aggregated value.

### 6.3 Better Handling of Write-Heavy Workloads

Write-Behind can be useful when an application receives a large number of updates and the database cannot efficiently process every individual operation immediately.

### 6.4 Asynchronous Processing

The application request path is separated from database persistence.

Background workers can process pending writes independently.

## 7. Disadvantages and Trade-offs

Write-Behind is not suitable for every workload.

### 7.1 Risk of Data Loss

This is the biggest concern.

Consider this sequence:

1. The application updates the cache.
2. The application returns success.
3. The database has not yet received the update.
4. The cache process crashes.
5. Pending changes are lost.

The user received a successful response, but the database never received the update.

If the cache is only an in-memory dictionary, pending writes disappear when the process stops.

Production systems need durable write queues, persistence mechanisms, or another recovery strategy.

### 7.2 Eventual Consistency

The database may temporarily contain an older value than the cache.

A component that reads directly from the database may observe stale data.

This matters when multiple services access the same records.

### 7.3 More Complex Failure Handling

Background workers can fail while processing pending writes.

The system needs to handle:

- Failed database operations.
- Retry attempts.
- Duplicate processing.
- Worker restarts.
- Pending-write recovery.
- Ordering of updates.

### 7.4 Write Ordering Problems

Suppose two updates arrive:

```text id="8vz7md"
Update 1: Price = ₹1,200
Update 2: Price = ₹1,500
```

If the background worker processes the second update first and then processes the first update, the database may end up with the older price.

The system must preserve ordering where the business operation requires it.

Version numbers, sequence numbers, or per-key processing can help prevent older updates from overwriting newer ones.

## 8. Important Production Concern: Durable Pending Writes

A production Write-Behind implementation should not rely only on an in-memory dictionary.

Consider this design:

```text id="v3u1bn"
              Application
                   |
                   ▼
              Update Cache
                   |
                   ▼
           Durable Write Queue
                   |
                   ▼
            Background Worker
                   |
                   ▼
                Database
```

A durable queue stores pending operations so they can be recovered after a process or worker failure.

Examples of technologies that can support this design include:

- Redis Streams with appropriate persistence and acknowledgment handling.
- Apache Kafka.
- RabbitMQ.
- Database-backed transactional outbox tables.

Choosing a durable queue does not automatically guarantee exactly-once database effects. Workers still need retry-safe processing and idempotent updates.

## 9. Handling Background Write Failures

Imagine a worker attempts to persist a cached update, but the database is temporarily unavailable.

A practical workflow could be:

```text id="0jv9gp"
          Pending Write
                |
                ▼
         Attempt DB Write
                |
           ┌────┴────┐
           │         │
        Success    Failure
           │         │
           ▼         ▼
       Acknowledge  Retry Later
                     |
                     ▼
                Retry Limit?
                     |
                ┌────┴────┐
                │         │
               No        Yes
                │         │
                ▼         ▼
             Retry    Dead Letter /
                      Manual Recovery
```

The worker should not remove a pending operation before the database confirms successful processing.

A failed operation should remain recoverable.

Retries should also use backoff to avoid continuously overwhelming an unavailable database.

## 10. When Should You Use Write-Behind?

Write-Behind is useful when:

- The application receives frequent write operations.
- Database persistence can be delayed.
- Updates can safely be aggregated or processed asynchronously.
- The application can tolerate temporary differences between cache and database.
- The system has reliable pending-write recovery.

Typical use cases include:

| Application | Example |
|---|---|
| E-commerce | Product view counters |
| Analytics platforms | Event aggregation |
| Gaming systems | Non-critical activity statistics |
| Content platforms | Engagement counters |
| Telemetry systems | Batched metric persistence |

It is generally unsuitable for operations that require durable database confirmation before success is returned, such as payment transactions, account balance changes, or critical financial records.

## 11. Write-Behind vs Write-Through vs Cache-Aside

| Feature | Cache-Aside | Write-Through | Write-Behind |
|---|---|---|---|
| Primary purpose | Reduce repeated reads | Keep cache updated during writes | Delay database writes |
| Read behavior | Cache first | Cache first | Cache first |
| Write behavior | Update DB and invalidate cache | Update DB and cache | Update cache and queue persistence |
| Database write timing | During request | During request | Background |
| Write latency | Depends on database | Includes database and cache operations | Can be lower |
| Data freshness | Depends on invalidation and TTL | Cache updated on successful write | Database may lag |
| Data loss concern | Cache can be rebuilt from DB | Partial cache synchronization | Pending writes need durable recovery |

There is no universally best caching strategy.

The choice depends on read patterns, write volume, data freshness requirements, and the consequences of losing an update.

## 12. Engineering Takeaways

Write-Behind can reduce write latency and database pressure by moving persistence work outside the application request path.

But it changes an important system guarantee: a successful application response no longer necessarily means the database has persisted the update.

That difference must be explicit in the application's durability contract.

Before using Write-Behind, make sure the system has:

- Durable pending-write storage.
- Retry-safe database operations.
- Duplicate-processing protection.
- Correct update ordering.
- Recovery for failed writes.
- A clear policy for reporting persistence failures.

**Next:** We will implement TTL-based cache expiration in Python and understand how to prevent cached values from remaining available indefinitely.
