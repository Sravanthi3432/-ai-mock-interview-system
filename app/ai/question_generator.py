"""AI question generation using Google Gemini with a rich deterministic dev fallback."""

import logging
from typing import Any

from app.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)

# Curated fallback bank (10 distinct questions per role) used when GEMINI_API_KEY is absent or AI_MOCK_MODE=true
_MOCK_QUESTION_BANK: dict[str, list[dict[str, Any]]] = {
    "Python Developer": [
        {
            "question_text": "Explain the difference between a list, a tuple, and a set in Python, including mutability and lookup time complexity.",
            "topic": "Python Data Structures",
            "question_type": "Technical",
            "expected_answer": "Lists are mutable ordered sequences with O(n) lookup; tuples are immutable ordered sequences usable as dict keys if elements are hashable; sets are mutable unordered collections of unique hashable items with O(1) average lookup.",
            "evaluation_criteria": ["Mutability differences", "Ordering and uniqueness", "Hashability", "Time complexity O(1) vs O(n)"],
        },
        {
            "question_text": "How do Python decorators work under the hood, and when would you use functools.wraps?",
            "topic": "Functions & Decorators",
            "question_type": "Technical",
            "expected_answer": "A decorator is a callable that takes a function and returns a wrapped function. functools.wraps copies metadata like __name__ and __doc__ from the original function to the wrapper.",
            "evaluation_criteria": ["Higher-order function concept", "Wrapper closure", "Preserving metadata with functools.wraps"],
        },
        {
            "question_text": "Write a Python function that takes a list of integers and returns the two indices whose values sum to a target, in O(n) time.",
            "topic": "Algorithms & Hash Maps",
            "question_type": "Coding",
            "expected_answer": "Use a dictionary mapping seen numbers to their indices; for each index i and num, check if (target - num) exists in seen and return [seen[target - num], i].",
            "evaluation_criteria": ["Hash map / dict usage", "O(n) time complexity", "Correct index return order", "Edge-case handling"],
        },
        {
            "question_text": "What is the Python Global Interpreter Lock (GIL), and how do you handle CPU-bound vs. I/O-bound concurrency?",
            "topic": "Concurrency & GIL",
            "question_type": "Technical",
            "expected_answer": "The GIL allows only one thread to execute Python bytecode at a time per process. Use threading or asyncio for I/O-bound tasks, and multiprocessing for CPU-bound tasks.",
            "evaluation_criteria": ["GIL definition", "I/O-bound (asyncio/threading)", "CPU-bound (multiprocessing)"],
        },
        {
            "question_text": "Write a Python generator function to stream large log files line-by-line and yield lines containing 'ERROR' without loading the whole file into memory.",
            "topic": "Generators & Memory Efficiency",
            "question_type": "Coding",
            "expected_answer": "Open the file with a context manager (with open(...)), iterate line by line, and yield line.strip() if 'ERROR' in line.",
            "evaluation_criteria": ["Use of yield keyword", "Context manager with open", "Lazy O(1) memory iteration"],
        },
        {
            "question_text": "Explain Python's memory management, reference counting, and cyclic garbage collection.",
            "topic": "Python Internals",
            "question_type": "Technical",
            "expected_answer": "CPython tracks object references via reference counting and frees objects when count reaches zero, while a generational garbage collector detects and collects reference cycles.",
            "evaluation_criteria": ["Reference counting", "Generational GC for cycles", "Memory reclamation"],
        },
        {
            "question_text": "What is the difference between shallow copy and deep copy in Python, and when can mutable default arguments cause bugs?",
            "topic": "Object References & Mutability",
            "question_type": "Technical",
            "expected_answer": "copy.copy duplicates only top-level references whereas copy.deepcopy recursively copies nested objects. Mutable defaults like def f(x=[]) are evaluated once at function definition, sharing state across calls.",
            "evaluation_criteria": ["Shallow vs deep copy", "Shared nested references", "Mutable default argument pitfall"],
        },
        {
            "question_text": "How do Python context managers work, and how can you implement one using both a class and contextlib?",
            "topic": "Context Managers",
            "question_type": "Technical",
            "expected_answer": "Context managers implement __enter__ and __exit__ to guarantee resource cleanup even on exceptions, or use @contextlib.contextmanager with a try/finally around yield.",
            "evaluation_criteria": ["__enter__ and __exit__ protocol", "Exception-safe cleanup", "@contextlib.contextmanager"],
        },
        {
            "question_text": "Write a Python function to group a list of strings into anagrams without sorting each string.",
            "topic": "Python Algorithms",
            "question_type": "Coding",
            "expected_answer": "Use a 26-element character frequency tuple as dictionary key in defaultdict(list) to group words in O(n * k) time.",
            "evaluation_criteria": ["Frequency tuple key", "defaultdict(list)", "O(n * k) time complexity"],
        },
        {
            "question_text": "Compare asyncio coroutines with multiprocessing in FastAPI services when calling external APIs vs. running heavy data transformations.",
            "topic": "Async Python",
            "question_type": "Technical",
            "expected_answer": "Asyncio awaits non-blocking I/O in a single event loop; blocking CPU work stalls the event loop and should be offloaded to a process pool.",
            "evaluation_criteria": ["Non-blocking event loop", "Avoiding blocking calls in async", "ProcessPoolExecutor for CPU work"],
        },
    ],
    "Java Developer": [
        {
            "question_text": "Explain the difference between HashMap and ConcurrentHashMap in Java and how thread safety is achieved.",
            "topic": "Java Collections & Concurrency",
            "question_type": "Technical",
            "expected_answer": "HashMap is not thread-safe and allows one null key; ConcurrentHashMap is thread-safe using CAS and per-bucket synchronized locks in Java 8+ and forbids null keys/values.",
            "evaluation_criteria": ["Thread safety", "Locking / CAS granularity", "Null handling"],
        },
        {
            "question_text": "What is the contract between equals() and hashCode() in Java, and what breaks if you override only one?",
            "topic": "Core Java & OOP",
            "question_type": "Technical",
            "expected_answer": "Equal objects must produce identical hash codes. Overriding only equals() causes HashMap/HashSet lookups to fail because objects land in different hash buckets.",
            "evaluation_criteria": ["Contract definition", "Impact on HashMap/HashSet", "Consistency requirement"],
        },
        {
            "question_text": "Write a Java method using Streams or a loop to find the first non-repeating character in a string.",
            "topic": "Java Coding & Strings",
            "question_type": "Coding",
            "expected_answer": "Use a LinkedHashMap<Character, Integer> to preserve insertion order while counting frequencies, then return the first key with count 1.",
            "evaluation_criteria": ["Frequency counting", "Preserving order", "Handling no unique character"],
        },
        {
            "question_text": "How does JVM garbage collection work, and what are the roles of Young Generation and Old Generation?",
            "topic": "JVM Internals",
            "question_type": "Technical",
            "expected_answer": "JVM heap is divided into Young (Eden, Survivor S0/S1) for short-lived objects collected via Minor GC, and Old/Tenured generation for long-lived objects collected via Major/Mixed GC.",
            "evaluation_criteria": ["Heap regions", "Minor vs Major GC", "Object promotion"],
        },
        {
            "question_text": "Compare ArrayList and LinkedList in Java in terms of memory layout, random access, and insertion performance.",
            "topic": "Java Collections",
            "question_type": "Technical",
            "expected_answer": "ArrayList uses a contiguous dynamic array offering O(1) random access and better cache locality; LinkedList uses doubly-linked nodes with extra pointer overhead and O(n) traversal.",
            "evaluation_criteria": ["Contiguous array vs nodes", "O(1) vs O(n) get", "Memory overhead"],
        },
        {
            "question_text": "Explain Java's volatile keyword and how it differs from synchronized blocks.",
            "topic": "Java Multithreading",
            "question_type": "Technical",
            "expected_answer": "volatile guarantees visibility and happens-before ordering across threads without locking, whereas synchronized provides both mutual exclusion (atomicity) and visibility.",
            "evaluation_criteria": ["Visibility guarantee", "Atomicity limitation of volatile", "Mutual exclusion of synchronized"],
        },
        {
            "question_text": "How does Dependency Injection work in Spring Boot, and why is constructor injection preferred over field injection?",
            "topic": "Spring Framework",
            "question_type": "Technical",
            "expected_answer": "Spring IoC wires bean dependencies automatically. Constructor injection supports immutable final fields, guarantees required dependencies at instantiation, and simplifies unit testing.",
            "evaluation_criteria": ["IoC container", "Immutability & testability", "Required dependency safety"],
        },
        {
            "question_text": "Write a Java method to detect whether a singly linked list has a cycle in O(1) extra space.",
            "topic": "Java Algorithms",
            "question_type": "Coding",
            "expected_answer": "Use Floyd's tortoise and hare pointers: advance slow by 1 and fast by 2; if slow == fast there is a cycle.",
            "evaluation_criteria": ["Two-pointer fast/slow", "O(1) space complexity", "Null boundary check"],
        },
        {
            "question_text": "What is the difference between checked and unchecked exceptions in Java, and when should you create custom exceptions?",
            "topic": "Exception Handling",
            "question_type": "Technical",
            "expected_answer": "Checked exceptions extend Exception and are enforced at compile time for recoverable conditions; unchecked exceptions extend RuntimeException for programming or domain errors.",
            "evaluation_criteria": ["Compile-time enforcement", "RuntimeException vs Exception", "Domain clarity"],
        },
        {
            "question_text": "Explain Java Streams intermediate vs. terminal operations and lazy evaluation.",
            "topic": "Java 8+ Streams",
            "question_type": "Technical",
            "expected_answer": "Intermediate operations like filter and map are lazy and build a pipeline; execution only starts when a terminal operation like collect, count, or forEach is invoked.",
            "evaluation_criteria": ["Lazy evaluation", "Pipeline fusion", "Terminal vs intermediate examples"],
        },
    ],
    "SQL Developer": [
        {
            "question_text": "What is the difference between WHERE and HAVING clauses in SQL, and in what order are they evaluated?",
            "topic": "SQL Query Execution",
            "question_type": "Technical",
            "expected_answer": "WHERE filters individual rows before grouping (GROUP BY), whereas HAVING filters aggregated groups after GROUP BY.",
            "evaluation_criteria": ["Row-level vs group-level filtering", "Execution order with GROUP BY", "Aggregate function usage"],
        },
        {
            "question_text": "Write an SQL query to find the second highest distinct salary from an Employees(id, name, salary) table without using LIMIT/TOP.",
            "topic": "SQL Subqueries & Window Functions",
            "question_type": "Coding",
            "expected_answer": "Use SELECT MAX(salary) FROM Employees WHERE salary < (SELECT MAX(salary) FROM Employees); or DENSE_RANK() OVER (ORDER BY salary DESC).",
            "evaluation_criteria": ["Handling duplicates (distinct)", "Subquery or DENSE_RANK", "Handling fewer than 2 rows"],
        },
        {
            "question_text": "Explain database normalization (1NF, 2NF, 3NF) and when denormalization might be justified.",
            "topic": "Database Design",
            "question_type": "Technical",
            "expected_answer": "1NF ensures atomic values; 2NF removes partial dependencies on composite keys; 3NF removes transitive dependencies. Denormalization improves read performance in analytics/reporting.",
            "evaluation_criteria": ["1NF, 2NF, 3NF definitions", "Reducing redundancy", "Read-heavy denormalization trade-off"],
        },
        {
            "question_text": "How do B-Tree indexes speed up SELECT queries, and why can excessive indexing hurt INSERT/UPDATE performance?",
            "topic": "Indexing & Performance",
            "question_type": "Technical",
            "expected_answer": "B-Tree indexes keep sorted pointers allowing O(log n) lookups instead of full table scans, but every write must update each affected index structure.",
            "evaluation_criteria": ["Logarithmic lookup vs table scan", "Write amplification on INSERT/UPDATE", "Selectivity"],
        },
        {
            "question_text": "Compare INNER JOIN, LEFT JOIN, and FULL OUTER JOIN, and explain how NULLs behave in join conditions.",
            "topic": "SQL Joins",
            "question_type": "Technical",
            "expected_answer": "INNER JOIN returns matching rows in both tables; LEFT JOIN keeps all left rows with NULLs for unmatched right columns; NULL never equals NULL with '=' so IS NULL is needed.",
            "evaluation_criteria": ["Join semantics", "Preserving unmatched rows", "NULL comparison behavior"],
        },
        {
            "question_text": "Write an SQL query using a window function to compute a running total of daily order amounts per customer.",
            "topic": "Window Functions",
            "question_type": "Coding",
            "expected_answer": "SELECT customer_id, order_date, amount, SUM(amount) OVER (PARTITION BY customer_id ORDER BY order_date) AS running_total FROM Orders;",
            "evaluation_criteria": ["PARTITION BY customer_id", "ORDER BY order_date", "SUM() OVER syntax"],
        },
        {
            "question_text": "Explain ACID properties in relational databases and how transaction isolation levels prevent dirty or phantom reads.",
            "topic": "Transactions & Isolation",
            "question_type": "Technical",
            "expected_answer": "Atomicity, Consistency, Isolation, Durability ensure reliable transactions. Read Committed prevents dirty reads; Repeatable Read prevents non-repeatable reads; Serializable prevents phantoms.",
            "evaluation_criteria": ["ACID definitions", "Dirty/non-repeatable/phantom reads", "Isolation trade-offs"],
        },
        {
            "question_text": "What is a Common Table Expression (CTE), and how does it compare to a derived subquery or temporary table?",
            "topic": "CTEs & Query Structure",
            "question_type": "Technical",
            "expected_answer": "A CTE (WITH clause) improves readability and enables recursive queries for hierarchical data within a single statement, whereas temp tables persist across statements in a session.",
            "evaluation_criteria": ["WITH syntax & readability", "Recursive CTEs", "Temp table lifecycle difference"],
        },
        {
            "question_text": "Write an SQL query to detect duplicate email addresses in a Users table and list each duplicate with its occurrence count.",
            "topic": "Data Integrity Queries",
            "question_type": "Coding",
            "expected_answer": "SELECT email, COUNT(*) AS cnt FROM Users GROUP BY email HAVING COUNT(*) > 1;",
            "evaluation_criteria": ["GROUP BY email", "HAVING COUNT(*) > 1", "Accurate projection"],
        },
        {
            "question_text": "How do you read an EXPLAIN execution plan to diagnose a slow SQL query?",
            "topic": "Query Optimization",
            "question_type": "Technical",
            "expected_answer": "Inspect scan types (full table scan vs index range/ref), estimated rows examined, temporary tables/filesort flags, and join order.",
            "evaluation_criteria": ["Scan type analysis", "Rows examined", "Using filesort / temporary"],
        },
    ],
    "Frontend Developer": [
        {
            "question_text": "Explain event bubbling and event delegation in JavaScript, and why delegation improves performance.",
            "topic": "DOM & Events",
            "question_type": "Technical",
            "expected_answer": "Events propagate from target element up to ancestors (bubbling). Event delegation attaches one listener on a parent to handle dynamic child events using event.target.",
            "evaluation_criteria": ["Bubbling phase", "Single parent listener", "event.target / closest()", "Memory & dynamic elements"],
        },
        {
            "question_text": "Write a JavaScript debounce(fn, delay) function that delays invoking fn until delay milliseconds have elapsed since the last call.",
            "topic": "JavaScript Closures & Async",
            "question_type": "Coding",
            "expected_answer": "Return a wrapper function storing timerId in a closure; clearTimeout(timerId) on each call and schedule setTimeout(() => fn.apply(this, args), delay).",
            "evaluation_criteria": ["Closure for timerId", "clearTimeout on repeat calls", "Preserving arguments/context"],
        },
        {
            "question_text": "How does the JavaScript Event Loop prioritize microtasks (Promises) versus macrotasks (setTimeout)?",
            "topic": "JS Runtime & Async",
            "question_type": "Technical",
            "expected_answer": "After the call stack clears, the event loop drains the entire microtask queue (Promise callbacks) before executing the next macrotask from the task queue.",
            "evaluation_criteria": ["Call stack", "Microtask queue priority", "Macrotask queue ordering"],
        },
        {
            "question_text": "What are the key differences between Flexbox and CSS Grid, and when would you choose each?",
            "topic": "CSS Layout",
            "question_type": "Technical",
            "expected_answer": "Flexbox is 1-dimensional (row or column) ideal for navbars/toolbars; CSS Grid is 2-dimensional (rows and columns simultaneously) ideal for full page or dashboard layouts.",
            "evaluation_criteria": ["1D vs 2D layout", "Practical UI use cases", "Responsiveness"],
        },
        {
            "question_text": "Explain how closures work in JavaScript and give a practical use case along with a potential memory pitfall.",
            "topic": "JavaScript Scope & Closures",
            "question_type": "Technical",
            "expected_answer": "A closure lets an inner function retain access to its outer lexical scope even after the outer function returns—useful for private state or memoization, though retaining large objects can prevent GC.",
            "evaluation_criteria": ["Lexical scope retention", "Practical example", "Memory leak awareness"],
        },
        {
            "question_text": "Compare localStorage, sessionStorage, and HttpOnly cookies for storing authentication tokens in a browser.",
            "topic": "Frontend Security",
            "question_type": "Technical",
            "expected_answer": "localStorage/sessionStorage are accessible to JavaScript (vulnerable to XSS), whereas HttpOnly cookies cannot be read by JS but require CSRF protection like SameSite tokens.",
            "evaluation_criteria": ["XSS exposure in Web Storage", "HttpOnly protection", "CSRF & SameSite mitigation"],
        },
        {
            "question_text": "Write an async JavaScript function fetchWithRetry(url, retries) that retries failed fetch calls cleanly.",
            "topic": "Fetch API & Error Handling",
            "question_type": "Coding",
            "expected_answer": "Loop up to retries attempts, await fetch(url), check response.ok, catch network errors, and throw the last error if all attempts fail.",
            "evaluation_criteria": ["response.ok check", "Retry loop & error propagation", "Async/await handling"],
        },
        {
            "question_text": "What causes Cross-Site Scripting (XSS) in DOM rendering, and why is textContent safer than innerHTML?",
            "topic": "DOM Security",
            "question_type": "Technical",
            "expected_answer": "Inserting unsanitized user input into innerHTML executes injected script tags/event handlers. textContent treats input strictly as plain text, or HTML must be escaped.",
            "evaluation_criteria": ["Script injection mechanism", "textContent vs innerHTML", "Escaping/sanitization"],
        },
        {
            "question_text": "Explain semantic HTML5 landmarks and ARIA attributes for improving web accessibility (a11y).",
            "topic": "Accessibility & HTML5",
            "question_type": "Technical",
            "expected_answer": "Semantic tags (<main>, <nav>, <header>, <button>) provide built-in screen reader navigation and keyboard focus, while ARIA attributes fill gaps for dynamic widgets.",
            "evaluation_criteria": ["Semantic tags", "Keyboard navigation", "ARIA roles/labels"],
        },
        {
            "question_text": "How do you optimize frontend page load performance (Critical Rendering Path, defer/async scripts, and asset caching)?",
            "topic": "Web Performance",
            "question_type": "Technical",
            "expected_answer": "Minimize render-blocking CSS/JS, use defer or ES modules, compress images, lazy-load below-the-fold media, and leverage Cache-Control headers.",
            "evaluation_criteria": ["Render-blocking mitigation", "defer vs async", "Caching & lazy loading"],
        },
    ],
    "Backend Developer": [
        {
            "question_text": "Explain the core principles of RESTful API design and idempotency across HTTP methods (GET, POST, PUT, DELETE).",
            "topic": "REST API Architecture",
            "question_type": "Technical",
            "expected_answer": "REST uses stateless resource-oriented URLs and standard HTTP verbs/status codes. GET, PUT, and DELETE are idempotent (repeating yields same state), whereas POST is generally non-idempotent.",
            "evaluation_criteria": ["Statelessness", "Proper HTTP methods & status codes", "Idempotency explanation"],
        },
        {
            "question_text": "How do you prevent SQL Injection and Broken Object Level Authorization (BOLA/IDOR) in a backend API?",
            "topic": "API Security",
            "question_type": "Technical",
            "expected_answer": "Use parameterized queries/ORM bindings to prevent SQLi, and verify resource ownership (e.g., record.user_id == current_user.id) on every protected endpoint to prevent IDOR.",
            "evaluation_criteria": ["Parameterized queries / ORM", "Server-side ownership verification", "Never trusting client IDs alone"],
        },
        {
            "question_text": "Design an in-memory rate limiter function in Python (sliding window or token bucket) that allows at most N requests per user per 60 seconds.",
            "topic": "Backend System Design & Coding",
            "question_type": "Coding",
            "expected_answer": "Store a deque of timestamps per user_id; evict timestamps older than now - 60, check if len(deque) < N, and either append now and allow or reject.",
            "evaluation_criteria": ["Timestamp eviction", "Per-user tracking", "O(1) amortized check"],
        },
        {
            "question_text": "Compare JWT stateless authentication with server-side session cookies, including pros, cons, and revocation strategies.",
            "topic": "Authentication & Security",
            "question_type": "Technical",
            "expected_answer": "Sessions store state server-side enabling instant revocation; JWTs are self-contained and horizontally scalable but require short TTLs + refresh tokens or a blocklist for revocation.",
            "evaluation_criteria": ["Stateful vs stateless", "Scalability trade-off", "Revocation strategies"],
        },
        {
            "question_text": "Explain database connection pooling and why opening a fresh DB connection per HTTP request hurts scalability.",
            "topic": "Database Connectivity",
            "question_type": "Technical",
            "expected_answer": "TCP/TLS handshakes and DB auth add high latency per request. Connection pools reuse pre-opened connections bounded by pool_size and handle stale sockets via pool_pre_ping.",
            "evaluation_criteria": ["Handshake overhead", "Bounded pool reuse", "Stale connection handling"],
        },
        {
            "question_text": "How do you structure password hashing securely in a backend service, and why should you never use SHA-256 directly?",
            "topic": "Cryptography & Auth",
            "question_type": "Technical",
            "expected_answer": "SHA-256 is fast and vulnerable to GPU brute-forcing. Use slow adaptive algorithms like bcrypt or Argon2 with per-password random salts.",
            "evaluation_criteria": ["Work factor / slowness", "Per-user salt", "bcrypt / Argon2"],
        },
        {
            "question_text": "Write a FastAPI or Python validation helper that rejects invalid file uploads by checking extension, byte limit, and magic header bytes.",
            "topic": "Backend Security Coding",
            "question_type": "Coding",
            "expected_answer": "Check extension allowlist, verify len(content) <= max_bytes, inspect magic bytes (e.g., %PDF-), and use a generated UUID filename.",
            "evaluation_criteria": ["Extension & size check", "Magic bytes verification", "Safe filename"],
        },
        {
            "question_text": "When would you introduce asynchronous background jobs or message queues (e.g., Celery/Redis) in an API backend?",
            "topic": "Distributed Systems",
            "question_type": "Technical",
            "expected_answer": "Offload slow or retryable tasks—like email sending, PDF processing, or heavy AI inference—so HTTP endpoints respond quickly without timing out.",
            "evaluation_criteria": ["Decoupling slow work", "Retry & resilience", "HTTP timeout avoidance"],
        },
        {
            "question_text": "Explain pagination strategies (offset/limit vs. cursor-based) and when cursor pagination is superior.",
            "topic": "API Scalability",
            "question_type": "Technical",
            "expected_answer": "Offset pagination degrades at high offsets (DB scans skipped rows) and drifts on concurrent inserts; cursor pagination uses an indexed key (e.g., id < last_id) for consistent O(log n) reads.",
            "evaluation_criteria": ["Offset performance degradation", "Insert drift", "Indexed cursor efficiency"],
        },
        {
            "question_text": "How should a backend API handle structured error responses without leaking sensitive internal stack traces?",
            "topic": "Observability & Error Handling",
            "question_type": "Technical",
            "expected_answer": "Log full stack traces and correlation IDs server-side, while returning generic safe messages and accurate HTTP status codes (4xx for client errors, 500 for unexpected failures) to clients.",
            "evaluation_criteria": ["Server-side logging", "Sanitized client messages", "Proper 4xx vs 5xx codes"],
        },
    ],
    "Full Stack Developer": [
        {
            "question_text": "Trace what happens end-to-end when a user submits a login form in a modern web app from browser to database and back.",
            "topic": "Full Stack Request Lifecycle",
            "question_type": "Technical",
            "expected_answer": "Client validates and sends HTTPS POST JSON; backend validates schema, queries DB by email, verifies password hash (bcrypt), signs JWT/session, and returns response stored by client.",
            "evaluation_criteria": ["Client validation & fetch", "API routing & Pydantic validation", "Password hash verification", "Token/session response"],
        },
        {
            "question_text": "What is CORS (Cross-Origin Resource Sharing), why do browsers enforce it, and how should a backend configure it securely?",
            "topic": "Web Security & Networking",
            "question_type": "Technical",
            "expected_answer": "CORS relaxes Same-Origin Policy using Access-Control-Allow-* headers after preflight OPTIONS checks. Secure backends whitelist explicit trusted origins rather than '*' with credentials.",
            "evaluation_criteria": ["Same-Origin Policy", "Preflight OPTIONS", "Explicit origin allowlist"],
        },
        {
            "question_text": "Write an API endpoint or service function in Python that validates an uploaded file's extension, size limit, and safely saves it without path traversal.",
            "topic": "Full Stack File Handling",
            "question_type": "Coding",
            "expected_answer": "Check extension allowlist, verify byte length <= limit, sanitize/replace filename using uuid4 + Path(name).name, and resolve within base directory.",
            "evaluation_criteria": ["Extension & size validation", "Path traversal prevention", "Safe filename generation"],
        },
        {
            "question_text": "How do you diagnose and fix N+1 query performance issues in an ORM-backed API?",
            "topic": "Database & ORM Optimization",
            "question_type": "Technical",
            "expected_answer": "N+1 happens when lazy loading triggers 1 query for parents plus N queries for children. Fix with eager loading (joinedload/selectinload), pagination, and SQL logging.",
            "evaluation_criteria": ["Definition of N+1", "Eager loading (joinedload/selectinload)", "Measuring query count"],
        },
        {
            "question_text": "Explain how environment configuration (.env) and secrets management should differ between local development and production deployment.",
            "topic": "DevOps & Configuration",
            "question_type": "Technical",
            "expected_answer": "Keep secrets out of Git via .gitignore/.env.example, inject production secrets via platform env vars, and enforce strict startup checks so insecure dev defaults cannot run in production.",
            "evaluation_criteria": ["Never commit .env", "Platform env injection", "Fail-fast production checks"],
        },
        {
            "question_text": "Describe how Retrieval-Augmented Generation (RAG) works end-to-end in a web application using a vector database.",
            "topic": "GenAI Full Stack Architecture",
            "question_type": "Technical",
            "expected_answer": "Documents are extracted, split into chunks, embedded into vectors, and stored in ChromaDB; user queries are embedded to retrieve top-k relevant chunks passed as grounded context to the LLM.",
            "evaluation_criteria": ["Chunking & embeddings", "Vector similarity search", "Grounded prompt & fallback"],
        },
        {
            "question_text": "Write a JavaScript helper function that wraps fetch() to attach a Bearer token, parse JSON errors, and redirect to login on HTTP 401.",
            "topic": "Frontend API Integration",
            "question_type": "Coding",
            "expected_answer": "Build Headers with Authorization Bearer token, await fetch, clear token and redirect to /login.html on 401, and throw parsed error detail when !response.ok.",
            "evaluation_criteria": ["Authorization header", "401 session cleanup & redirect", "Error detail extraction"],
        },
        {
            "question_text": "How do you design database schemas with cascade rules when users can delete interviews or resumes without breaking historical reports?",
            "topic": "Data Modeling",
            "question_type": "Technical",
            "expected_answer": "Use ON DELETE CASCADE for strictly owned child records (questions/answers/reports) and ON DELETE SET NULL for optional links like interview.resume_id so past interviews survive resume deletion.",
            "evaluation_criteria": ["CASCADE for owned children", "SET NULL for optional references", "Referential integrity"],
        },
        {
            "question_text": "What is optimistic vs. pessimistic UI state handling during slow AI API requests, and how should errors be surfaced?",
            "topic": "UX & Frontend Resilience",
            "question_type": "Technical",
            "expected_answer": "Disable duplicate submits with loading indicators during slow AI calls, preserve user input on failure, and display clear actionable toast/alert notifications.",
            "evaluation_criteria": ["Loading state / double-submit guard", "Preserving user input", "Clear error feedback"],
        },
        {
            "question_text": "Explain how automated integration tests (pytest + TestClient) isolate database state and mock external AI APIs cleanly.",
            "topic": "Full Stack Testing",
            "question_type": "Technical",
            "expected_answer": "Override DB dependencies per test using a temporary SQLite/test DB, and toggle a deterministic mock AI mode or monkeypatch so tests are fast, repeatable, and offline-safe.",
            "evaluation_criteria": ["Dependency override for DB", "Per-test isolation", "Deterministic AI mocking"],
        },
    ],
}

_HR_QUESTION_BANK: list[dict[str, Any]] = [
    {
        "question_text": "Tell me about a challenging technical bug or project obstacle you faced, how you diagnosed it, and what you learned.",
        "topic": "Problem Solving & Ownership",
        "question_type": "HR",
        "expected_answer": "Use the STAR method (Situation, Task, Action, Result): explain the specific bug, systematic debugging steps, measurable outcome, and preventive takeaway.",
        "evaluation_criteria": ["STAR structure", "Clear root-cause analysis", "Personal ownership", "Concrete outcome"],
    },
    {
        "question_text": "Describe a time you received critical feedback on your code or work. How did you respond?",
        "topic": "Collaboration & Growth Mindset",
        "question_type": "HR",
        "expected_answer": "Demonstrate openness to feedback, active listening without defensiveness, specific improvements made, and positive impact on team quality.",
        "evaluation_criteria": ["Constructive attitude", "Specific action taken", "Team collaboration"],
    },
    {
        "question_text": "How do you prioritize tasks when multiple deadlines or bugs compete for your attention?",
        "topic": "Time Management & Prioritization",
        "question_type": "HR",
        "expected_answer": "Assess business impact and urgency, communicate trade-offs transparently with stakeholders, break work into milestones, and tackle blockers first.",
        "evaluation_criteria": ["Impact vs urgency triage", "Stakeholder communication", "Structured execution"],
    },
    {
        "question_text": "Why are you interested in this developer role, and how have your projects prepared you for it?",
        "topic": "Motivation & Role Fit",
        "question_type": "HR",
        "expected_answer": "Connect specific technical skills and hands-on projects to the responsibilities of the target role, showing genuine enthusiasm and readiness to learn.",
        "evaluation_criteria": ["Alignment with role", "Concrete project examples", "Clarity and enthusiasm"],
    },
    {
        "question_text": "Tell me about a time you had to learn an unfamiliar technology or framework quickly to deliver a project.",
        "topic": "Adaptability & Learning",
        "question_type": "HR",
        "expected_answer": "Explain how you broke down official documentation, built small prototypes, validated edge cases, and delivered the feature on schedule.",
        "evaluation_criteria": ["Structured learning approach", "Hands-on application", "Delivery outcome"],
    },
    {
        "question_text": "Describe a disagreement you had with a teammate on a technical approach and how you resolved it.",
        "topic": "Teamwork & Communication",
        "question_type": "HR",
        "expected_answer": "Focus on objective trade-offs, active listening, prototyping or benchmarking options, and aligning around the best outcome for the team.",
        "evaluation_criteria": ["Respectful communication", "Data-driven resolution", "Shared ownership"],
    },
    {
        "question_text": "How do you ensure code quality and prevent regressions when working under tight project timelines?",
        "topic": "Engineering Discipline",
        "question_type": "HR",
        "expected_answer": "Write focused unit/integration tests for critical paths, perform self-reviews, keep commits modular, and communicate scope trade-offs early.",
        "evaluation_criteria": ["Testing critical paths", "Self-review habits", "Realistic scope communication"],
    },
    {
        "question_text": "Tell me about a project you are most proud of. What would you improve if you rebuilt it today?",
        "topic": "Self-Reflection & Architecture",
        "question_type": "HR",
        "expected_answer": "Highlight key architecture and impact, then candidly identify concrete improvements such as better test coverage, caching, or observability.",
        "evaluation_criteria": ["Clear impact summary", "Honest retrospective", "Actionable technical improvements"],
    },
    {
        "question_text": "What steps do you take when you feel stuck on a complex problem for several hours?",
        "topic": "Debugging & Resilience",
        "question_type": "HR",
        "expected_answer": "Reproduce minimally, check logs/assumptions systematically, step back to summarize what was tried, and ask targeted questions to peers or mentors.",
        "evaluation_criteria": ["Systematic isolation", "Avoiding thrashing", "Effective help-seeking"],
    },
    {
        "question_text": "Where do you want to grow technically over the next year, and what habits help you stay consistent?",
        "topic": "Career Growth",
        "question_type": "HR",
        "expected_answer": "Share specific technical goals aligned with the role, concrete building/reading habits, and measurable milestones.",
        "evaluation_criteria": ["Specificity of goals", "Consistency habits", "Role alignment"],
    },
]


def generate_interview_questions(
    job_role: str,
    difficulty_level: str,
    interview_type: str,
    total_questions: int,
    avoid_questions: list[str] | None = None,
    resume_context: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate interview questions via Gemini API, or deterministic mock bank if configured."""
    avoid_list = avoid_questions or []

    if not gemini_client.is_mock_mode:
        try:
            return _generate_with_gemini(
                job_role=job_role,
                difficulty_level=difficulty_level,
                interview_type=interview_type,
                total_questions=total_questions,
                avoid_questions=avoid_list,
                resume_context=resume_context,
            )
        except Exception as exc:
            logger.warning("Gemini question generation failed (%s); falling back to local question bank.", exc)

    return _generate_mock_questions(
        job_role=job_role,
        difficulty_level=difficulty_level,
        interview_type=interview_type,
        total_questions=total_questions,
        avoid_questions=avoid_list,
        resume_context=resume_context,
    )


def _generate_with_gemini(
    job_role: str,
    difficulty_level: str,
    interview_type: str,
    total_questions: int,
    avoid_questions: list[str],
    resume_context: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    avoid_block = "\n".join(f"- {q}" for q in avoid_questions[:20]) or "None"
    resume_block = "None"
    if resume_context:
        resume_block = (
            f"Candidate: {resume_context.get('candidate_name') or 'Candidate'}\n"
            f"Skills: {', '.join(resume_context.get('extracted_skills') or [])}\n"
            f"Projects: {resume_context.get('projects') or []}\n"
            f"Experience: {resume_context.get('experience') or []}"
        )

    prompt = f"""You are a senior technical interviewer.
Generate exactly {total_questions} unique, realistic interview questions for:
- Job Role: {job_role}
- Difficulty Level: {difficulty_level}
- Interview Type: {interview_type}

Resume Context (if provided, tailor at least half the questions to the candidate's skills/projects):
{resume_block}

Do NOT repeat or closely paraphrase any of these previously asked questions:
{avoid_block}

Return a JSON array of exactly {total_questions} objects. Each object MUST have:
- "question_text": string (clear, specific interview question)
- "topic": string (short topic label, e.g., "Python Asyncio", "SQL Indexing")
- "question_type": string ("Technical", "HR", or "Coding")
- "expected_answer": string (concise, accurate reference answer)
- "evaluation_criteria": array of 3-5 short key points an ideal answer must cover
"""
    raw_items = gemini_client.generate_json(prompt, temperature=0.5)
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise ValueError("Gemini returned an unexpected question payload.")

    normalized: list[dict[str, Any]] = []
    for item in raw_items[:total_questions]:
        q_text = str(item.get("question_text", "")).strip()
        if not q_text:
            continue
        normalized.append(
            {
                "question_text": q_text,
                "topic": str(item.get("topic", job_role)).strip()[:120],
                "question_type": str(item.get("question_type", "Technical")).strip()[:50],
                "expected_answer": str(item.get("expected_answer", "")).strip(),
                "evaluation_criteria": [str(c) for c in (item.get("evaluation_criteria") or [])][:6],
            }
        )
    if not normalized:
        raise ValueError("Gemini returned empty question text entries.")
    return normalized


def _generate_mock_questions(
    job_role: str,
    difficulty_level: str,
    interview_type: str,
    total_questions: int,
    avoid_questions: list[str],
    resume_context: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    role_pool = list(_MOCK_QUESTION_BANK.get(job_role, _MOCK_QUESTION_BANK["Full Stack Developer"]))
    hr_pool = list(_HR_QUESTION_BANK)

    # Add resume-personalized questions when a resume is attached
    personalized_pool: list[dict[str, Any]] = []
    if resume_context:
        skills = resume_context.get("extracted_skills") or []
        projects = resume_context.get("projects") or []
        if skills:
            skill_str = ", ".join(skills[:3])
            personalized_pool.append(
                {
                    "question_text": f"[{difficulty_level}] On your resume, you listed {skill_str}. Explain a real architectural or debugging decision you made using one of these skills.",
                    "topic": f"Resume Skill: {skills[0]}",
                    "question_type": "Technical",
                    "expected_answer": f"Explain concrete usage of {skill_str}, trade-offs considered, performance/reliability impact, and lessons learned.",
                    "evaluation_criteria": ["Concrete technical depth", "Trade-off reasoning", "Real-world application"],
                }
            )
        if projects:
            proj_name = projects[0] if isinstance(projects[0], str) else str(projects[0])
            personalized_pool.append(
                {
                    "question_text": f"[{difficulty_level}] Walk me through your project '{proj_name}': what was the hardest technical bottleneck and how would you scale it?",
                    "topic": "Resume Project Deep-Dive",
                    "question_type": "Technical",
                    "expected_answer": "Describe system architecture, database/API bottleneck, caching or indexing improvements, and measurable outcomes.",
                    "evaluation_criteria": ["Architecture clarity", "Bottleneck identification", "Scalability plan"],
                }
            )

    if interview_type == "HR Interview":
        candidates = hr_pool + role_pool
    elif interview_type == "Coding Interview":
        coding = [q for q in role_pool if q["question_type"] == "Coding"]
        tech = [q for q in role_pool if q["question_type"] != "Coding"]
        candidates = personalized_pool + coding + tech
    elif interview_type == "Technical Interview":
        tech = [q for q in role_pool if q["question_type"] == "Technical"]
        other = [q for q in role_pool if q["question_type"] != "Technical"]
        candidates = personalized_pool + tech + other
    else:  # Mixed Interview
        candidates = personalized_pool + role_pool + hr_pool

    avoid_set = {q.strip().lower() for q in avoid_questions}
    selected: list[dict[str, Any]] = []

    for item in candidates:
        if item["question_text"].strip().lower() in avoid_set:
            continue
        selected.append(dict(item))
        if len(selected) == total_questions:
            return selected

    # If user exhausted unique pool across multiple prior sessions, synthesize distinct variants
    fallback_idx = 1
    base_pool = candidates or _HR_QUESTION_BANK
    while len(selected) < total_questions:
        base = base_pool[(fallback_idx - 1) % len(base_pool)]
        variant_text = f"[{difficulty_level} Round #{fallback_idx}] {base['question_text']}"
        if variant_text.lower() not in avoid_set:
            copy_item = dict(base)
            copy_item["question_text"] = variant_text
            selected.append(copy_item)
        fallback_idx += 1

    return selected
