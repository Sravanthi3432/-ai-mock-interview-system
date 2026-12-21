# SQL & Relational Database Interview Guide

## Query Execution & Clauses
- **WHERE vs HAVING**: `WHERE` filters individual rows before `GROUP BY` aggregation. `HAVING` filters grouped rows after `GROUP BY` and can reference aggregate functions such as `COUNT()`, `SUM()`, and `AVG()`.
- **Logical Execution Order**: `FROM / JOIN` -> `WHERE` -> `GROUP BY` -> `HAVING` -> `SELECT` -> `ORDER BY` -> `LIMIT`.

## Indexing & Performance
- **B-Tree Indexes**: Store sorted keys allowing `O(log n)` range and equality lookups instead of full table scans. However, every `INSERT`, `UPDATE`, and `DELETE` must maintain the index, adding write overhead.
- **N+1 Query Problem**: Occurs in ORMs when fetching N parent rows executes 1 query followed by N lazy queries for child rows. Fix using eager loading (`joinedload` or `selectinload`).

## Normalization
- **1NF**: Atomic column values, no repeating groups.
- **2NF**: 1NF + no partial dependency on a composite primary key.
- **3NF**: 2NF + no transitive dependencies between non-key columns.
