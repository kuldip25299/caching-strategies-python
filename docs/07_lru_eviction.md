# LRU Cache Eviction

## 1. The Problem: Cache Memory Is Limited

Caching improves performance by keeping frequently accessed data in memory. But memory is not unlimited.

Imagine an application caching product information:

```text
Product 101
Product 102
Product 103
Product 104
Product 105
...
```

If the application keeps adding entries without removing old ones, the cache continues growing.

Eventually, this creates problems:

- Memory consumption increases.
- The application may run out of available memory.
- Garbage collection and memory management become more expensive.
- Cache performance can become unpredictable.
- The application may crash under sustained load.

A cache needs a policy that decides which entries should be removed when it reaches its capacity.

This is where **cache eviction policies** come in.

## 2. What Is Cache Eviction?

Cache eviction is the process of removing existing entries from a cache to make room for new entries.

For example, assume a cache can store only three entries:

```text
Cache Capacity = 3

Current Cache:
Product 101
Product 102
Product 103
```

Now the application needs to cache Product 104.

Since the cache is full, one existing entry must be removed before Product 104 can be inserted.

The important question is:

**Which entry should be removed?**

Different eviction policies answer this question differently.

Common policies include:

- LRU — Least Recently Used
- FIFO — First In, First Out
- LFU — Least Frequently Used
- Random Replacement

In this document, we will focus on LRU.

## 3. What Is LRU?

LRU stands for **Least Recently Used**.

The policy removes the cache entry that has not been accessed for the longest period of time.

The underlying assumption is straightforward:

> Data accessed recently is more likely to be accessed again than data that has not been used for a long time.

Consider a cache with capacity 3.

Initially:

```text
Cache:
[101, 102, 103]
```

Assume the order is from least recently used to most recently used.

Now the application accesses Product 101.

Since Product 101 was just accessed, it becomes the most recently used entry.

```text
Before Access:
[101, 102, 103]

After Accessing 101:
[102, 103, 101]
```

Next, the application accesses Product 102.

```text
[103, 101, 102]
```

Now Product 103 is the least recently used entry.

When Product 104 needs to be inserted, Product 103 will be removed.

```text
Before Insertion:
[103, 101, 102]

Insert Product 104:

Evicted: 103

After Insertion:
[101, 102, 104]
```

Product 103 was removed because it had gone the longest without being accessed.

## 4. How LRU Works Internally

An LRU cache needs to track two things:

1. The actual cached values.
2. The order in which entries were recently accessed.

A common implementation uses two data structures:

### A. Hash Map

A hash map provides fast access to cache entries by key.

```python
cache = {
    101: "Product A",
    102: "Product B",
    103: "Product C"
}
```

Average lookup, insertion, and deletion time is O(1).

### B. Doubly Linked List

A doubly linked list tracks the access order.

Each node contains:

```text
Previous Pointer
Key
Value
Next Pointer
```

The list maintains two important positions:

- Head: least recently used entry.
- Tail: most recently used entry.

When an entry is accessed, its node moves to the tail.

When a new entry is inserted into a full cache, the node at the head is removed.

### Combined Structure

```text
Hash Map
   |
   |---- 101 → Node A
   |---- 102 → Node B
   |---- 103 → Node C


Doubly Linked List

HEAD                              TAIL
  |                                 |
  v                                 v
[101] <----> [102] <----> [103]
 LRU                              MRU
```

The hash map gives direct access to a node, while the linked list maintains recency order.

This combination allows the cache to perform its main operations in constant time.

## 5. LRU Operations and Time Complexity

A typical LRU cache supports four operations.

| Operation | Description | Average Time |
|---|---|---:|
| Get | Retrieve an entry and update its recency | O(1) |
| Put | Insert or update an entry | O(1) |
| Move to recent | Move an accessed node to the tail | O(1) |
| Evict | Remove the least recently used node | O(1) |

The O(1) complexity depends on using a hash map and a doubly linked list together.

If we use a Python list and search for entries to update their order, operations can become O(n).

For a small educational example, a list may be acceptable. For a general-purpose LRU implementation, the combined structure is the standard approach.

## 6. LRU vs Other Eviction Policies

LRU is useful, but it is not the right choice for every workload.

### LRU — Least Recently Used

Removes the entry that has not been accessed for the longest time.

Example:

```text
Access Order:
101 → 102 → 103 → 101

Least Recently Used:
102
```

Useful when recently accessed data is likely to be requested again.

### FIFO — First In, First Out

Removes the entry that was inserted first, regardless of how frequently or recently it was accessed.

Example:

```text
Insertion Order:
101 → 102 → 103

Next insertion:
104

Evicted:
101
```

Even if Product 101 was accessed recently, FIFO still removes it.

FIFO is simpler to implement, but it ignores access patterns.

### LFU — Least Frequently Used

Removes the entry with the lowest access count.

Example:

```text
Product 101 → 10 accesses
Product 102 → 2 accesses
Product 103 → 7 accesses

Evicted:
Product 102
```

LFU is useful when frequently accessed data should remain cached for longer.

However, it needs frequency tracking and a strategy for handling ties and old access counts.

A product that was popular earlier may remain in the cache even after demand has moved elsewhere.

### TTL-Based Expiration

TTL removes entries after a configured amount of time.

Example:

```text
Product 101 → TTL: 60 seconds
Product 102 → TTL: 300 seconds
Product 103 → TTL: 120 seconds
```

An entry expires when its TTL deadline is reached, regardless of how recently it was accessed.

TTL and LRU solve different problems:

- TTL controls how long data remains valid.
- LRU controls which entries are removed when capacity is constrained.

They can be used together.

## 7. Where LRU Is Useful

LRU is a good fit for workloads where recent access is a reasonable predictor of future access.

### API Response Caching

An API may cache frequently requested responses.

If memory reaches its configured limit, older, less recently requested responses can be removed.

### Product Catalogs

E-commerce applications often receive repeated requests for a subset of products.

LRU can retain recently viewed product details while removing less recently accessed entries.

### Database Query Results

Applications can cache expensive query results.

When the cache reaches capacity, LRU can remove results that have not been requested recently.

### Configuration and Metadata Caching

Applications may cache metadata, lookup values, or configuration records that are repeatedly accessed.

LRU can help control memory usage without requiring every entry to remain cached indefinitely.

## 8. Limitations of LRU

LRU is practical, but it has some important limitations.

### A. Recent Access Does Not Always Mean Future Demand

Suppose an application receives a one-time batch request for thousands of records.

Those records may enter the cache and push out frequently used entries.

This is sometimes called cache pollution.

LRU cannot distinguish between a temporary access burst and a genuine change in demand.

### B. LRU Does Not Understand Data Importance

LRU treats every entry equally.

A frequently accessed critical configuration value and an ordinary product record are both managed according to recency.

If some entries must never be evicted, the application needs additional rules.

### C. Additional Memory Overhead

A hash map plus a doubly linked list requires extra pointers and node objects.

For small cache entries, this bookkeeping can become a meaningful portion of total memory usage.

### D. Concurrency Requires Care

In a multithreaded application, multiple requests may access or modify the cache simultaneously.

The cache must protect operations that update both the hash map and linked list.

Without synchronization, the two structures can become inconsistent.

A lock can provide correctness, but a single global lock may become a bottleneck under high concurrency.

Distributed caches introduce additional concerns around eviction behavior, shared access, and coordination.

## 9. Production Considerations

Before using LRU in a production system, consider the following.

**Cache capacity**

Define a maximum number of entries or a memory budget. A maximum entry count does not necessarily guarantee a maximum memory footprint because values can have different sizes.

**TTL and eviction together**

Use TTL when data has a freshness requirement. Use LRU to manage capacity. Neither replaces the other.

**Cache hit ratio**

Measure whether the cache is actually reducing database or downstream service requests. A cache with frequent evictions may have a poor hit ratio.

**Large values**

One large cached object can consume more memory than hundreds of small entries. Consider maximum value sizes or memory-aware eviction.

**Concurrency**

Protect data structure updates. Test simultaneous reads, writes, and evictions rather than assuming a single-threaded implementation will behave correctly under load.

**Cache misses**

Eviction means some requests will need to fetch data again. The underlying database or service must still handle those misses.

## 10. When Should You Choose LRU?

LRU is a reasonable starting point when:

- Recent access is a useful indicator of future demand.
- The cache has a defined capacity.
- The application has repeated read patterns.
- A simple and predictable eviction policy is preferred.

Consider alternatives when:

- Historical access frequency matters more than recency: evaluate LFU.
- Entries must expire after a fixed duration: use TTL.
- The workload has large sequential scans: consider scan-resistant policies.
- Certain entries must be protected: introduce admission or eviction rules for those entries.

There is no universally best eviction policy. The right choice depends on the access pattern and the cost of a cache miss.

## 11. What We Will Implement

In the next implementation, we will build an LRU cache in Python.

The implementation will include:

- A configurable maximum cache capacity.
- A hash map for O(1) average lookup.
- A doubly linked list for tracking access order.
- `get()` to retrieve and update recency.
- `put()` to insert or update entries.
- Automatic eviction when capacity is reached.
- A demonstration showing which entry gets evicted.

We will keep the implementation dependency-free and use Python's standard library.

The goal is to understand how LRU works internally rather than simply calling an existing caching library.

---

**Next file:** `docs/08_cache_invalidation.md`
