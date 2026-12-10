"""
01_basic_cache.py

Demonstrates:
1. Basic in-memory caching.
2. Cache hits and cache misses.
3. Fetching data from a simulated database.
4. Storing database results in cache.
5. Comparing database queries with and without caching.

No external dependencies required.
"""

import time


# ---------------------------------------------------------
# Simulated Database
# ---------------------------------------------------------

class Database:
    def __init__(self):
        self.products = {
            101: {
                "id": 101,
                "name": "Laptop",
                "price": 65000
            },
            102: {
                "id": 102,
                "name": "Smartphone",
                "price": 30000
            },
            103: {
                "id": 103,
                "name": "Headphones",
                "price": 2500
            }
        }

        self.query_count = 0

    def get_product(self, product_id):
        """
        Simulates a database query.

        The sleep represents database/network latency.
        It is only for demonstration and is not a real
        database performance measurement.
        """

        self.query_count += 1

        print(f"[DATABASE] Fetching product {product_id}")

        time.sleep(0.5)

        return self.products.get(product_id)

    def reset_query_count(self):
        self.query_count = 0


# ---------------------------------------------------------
# Basic In-Memory Cache
# ---------------------------------------------------------

class Cache:
    def __init__(self):
        self.store = {}
        self.hits = 0
        self.misses = 0

    def get(self, key):
        """
        Returns cached data if available.

        Returns None when the key does not exist.
        """

        if key in self.store:
            self.hits += 1
            print(f"[CACHE HIT] {key}")

            return self.store[key]

        self.misses += 1
        print(f"[CACHE MISS] {key}")

        return None

    def set(self, key, value):
        """
        Stores a value in the cache.
        """

        self.store[key] = value

        print(f"[CACHE SET] {key}")

    def clear(self):
        """
        Removes all cached entries and resets statistics.
        """

        self.store.clear()
        self.hits = 0
        self.misses = 0

    def print_stats(self):
        total_requests = self.hits + self.misses

        hit_ratio = (
            (self.hits / total_requests) * 100
            if total_requests > 0
            else 0
        )

        print("\n---------- CACHE STATISTICS ----------")
        print(f"Cache Hits:   {self.hits}")
        print(f"Cache Misses: {self.misses}")
        print(f"Hit Ratio:    {hit_ratio:.2f}%")
        print("--------------------------------------")


# ---------------------------------------------------------
# Application Without Caching
# ---------------------------------------------------------

def get_product_without_cache(database, product_id):
    """
    Every request goes directly to the database.
    """

    return database.get_product(product_id)


# ---------------------------------------------------------
# Application With Cache-Aside
# ---------------------------------------------------------

def get_product_with_cache(database, cache, product_id):
    """
    Cache-Aside flow:

    1. Check cache.
    2. If found, return cached value.
    3. Otherwise, query database.
    4. Store the result in cache.
    5. Return the result.
    """

    cache_key = f"product:{product_id}"

    # Step 1: Check cache
    product = cache.get(cache_key)

    if product is not None:
        return product

    # Step 2: Fetch from database
    product = database.get_product(product_id)

    # Step 3: Populate cache
    if product is not None:
        cache.set(cache_key, product)

    return product


# ---------------------------------------------------------
# Demo 1: Without Caching
# ---------------------------------------------------------

def demo_without_cache():
    print("\n======================================")
    print(" DEMO 1: WITHOUT CACHING")
    print("======================================")

    database = Database()

    product_id = 101

    for request_number in range(1, 4):
        print(f"\nRequest #{request_number}")

        product = get_product_without_cache(
            database,
            product_id
        )

        print(f"Response: {product}")

    print("\nDatabase Queries:", database.query_count)


# ---------------------------------------------------------
# Demo 2: With Cache-Aside
# ---------------------------------------------------------

def demo_with_cache():
    print("\n======================================")
    print(" DEMO 2: WITH CACHE-ASIDE")
    print("======================================")

    database = Database()
    cache = Cache()

    product_id = 101

    for request_number in range(1, 4):
        print(f"\nRequest #{request_number}")

        product = get_product_with_cache(
            database,
            cache,
            product_id
        )

        print(f"Response: {product}")

    print("\nDatabase Queries:", database.query_count)

    cache.print_stats()


# ---------------------------------------------------------
# Demo 3: Multiple Products
# ---------------------------------------------------------

def demo_multiple_products():
    print("\n======================================")
    print(" DEMO 3: MULTIPLE PRODUCTS")
    print("======================================")

    database = Database()
    cache = Cache()

    requested_products = [
        101,
        102,
        101,
        103,
        102,
        101
    ]

    for request_number, product_id in enumerate(
        requested_products,
        start=1
    ):
        print(
            f"\nRequest #{request_number}: "
            f"Product {product_id}"
        )

        product = get_product_with_cache(
            database,
            cache,
            product_id
        )

        print(f"Response: {product}")

    print("\nTotal Database Queries:", database.query_count)

    cache.print_stats()


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

if __name__ == "__main__":

    demo_without_cache()

    demo_with_cache()

    demo_multiple_products()
