# Python Technical Interview Preparation Guide

## Core Data Structures
- **List vs Tuple**: Lists are mutable ordered sequences (`O(1)` append, `O(n)` membership check). Tuples are immutable ordered sequences, consume slightly less memory, and can be used as dictionary keys if all elements are hashable.
- **Set vs Dict**: Both use hash tables internally, providing `O(1)` average-case lookup, insertion, and deletion. Sets store unique hashable keys; dicts map hashable keys to values.

## Functions, Decorators, and Generators
- **Decorators**: Higher-order functions that wrap another function to extend behavior without modifying source code. Always use `functools.wraps(func)` on the wrapper to preserve `__name__` and `__doc__`.
- **Generators**: Functions using `yield` return an iterator that produces values lazily one at a time, using `O(1)` memory for streaming large files or datasets.

## Concurrency & GIL
- **Global Interpreter Lock (GIL)**: A mutex in CPython ensuring only one thread executes Python bytecode at a time per process.
- Use `asyncio` or `threading` for I/O-bound workloads (HTTP calls, DB queries).
- Use `multiprocessing` or C-extensions releasing the GIL for CPU-bound workloads.
