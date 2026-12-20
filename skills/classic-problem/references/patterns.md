# Classic patterns, by domain

A catalog for step 2 of classic-problem: find the row whose left column sounds like your problem, then read the systems on the right before designing. Scan the domain headings first; most problems sit in one or two of them. The names in the middle column are the field's own terms, so search with them.

## Distributed control and coordination

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Keeping N sandboxes, pods or agents running and replacing the ones that die | Reconciliation loop: compare desired state with observed state, act on the difference, repeat | Kubernetes controllers and operators; GitOps (Argo CD, Flux) |
| Only one worker may act as the scheduler at a time | Leader election with leases | etcd and ZooKeeper leases; Kubernetes Lease objects; Google Chubby |
| A stale leader still writes after a new one took over | Fencing tokens: every write carries a monotonically increasing token the storage checks | Martin Kleppmann on distributed locks; ZooKeeper zxid |
| Several replicas must agree on one value or one log order | Consensus | Raft (etcd, Consul); Paxos |
| Noticing that a node or worker is gone | Failure detection with heartbeats and timeouts | SWIM and gossip membership (Serf, Consul); phi accrual detector (Cassandra, Akka) |
| Spreading keys or tenants over a changing set of nodes | Consistent hashing, rendezvous hashing | Amazon Dynamo; Cassandra; Envoy ring hash |
| Copies of data on several nodes that must stay readable when some fail | Replication with quorums (N, R, W) | Dynamo; Cassandra; leader-follower in PostgreSQL and MySQL |
| Ordering events from machines whose clocks disagree | Logical clocks | Lamport clocks; vector clocks; hybrid logical clocks (CockroachDB) |
| A business operation spans several services and must undo cleanly if one step fails | Saga with compensating actions | Saga pattern (Garcia-Molina and Salem); Temporal; AWS Step Functions |
| Two databases must commit together | Two-phase commit, and why most systems avoid it | XA transactions; Spanner; the outbox pattern below as the usual alternative |
| A slow consumer gets flooded by a fast producer | Backpressure | Reactive Streams; TCP flow control; bounded queues |

## Messaging and integration

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Save to the database and also publish an event, without losing either | Transactional outbox | Outbox pattern (microservices.io); Debezium outbox router |
| The same message arrives twice | Idempotent consumer, inbox table | Inbox pattern; Kafka exactly-once semantics as a special case |
| "Exactly once" delivery | At-least-once delivery plus idempotent processing | Kafka transactions; Stripe idempotency keys |
| A message keeps failing and blocks the queue | Dead-letter queue, poison message handling | SQS and RabbitMQ dead-letter queues |
| A webhook provider times out waiting for your handler | Acknowledge fast, process asynchronously; verify the signature; dedupe by event id | Stripe and GitHub webhook guidance |
| A request starts work that takes minutes | Asynchronous request-reply: 202 Accepted plus a status resource or callback | Azure async request-reply pattern; Google long-running operations |
| Many services must react to one change | Publish and subscribe; event-carried state transfer | Kafka; NATS; Google Pub/Sub |
| Several workers share one queue | Competing consumers with visibility timeouts | SQS; RabbitMQ work queues |
| Other systems need every change to a table | Change data capture from the write-ahead log | Debezium; PostgreSQL logical replication |
| A message is too large for the broker | Claim check: store the payload, send a reference | Enterprise Integration Patterns (Hohpe and Woolf) |
| Messages for one entity must stay in order | Partitioning by key | Kafka partitions; SQS FIFO message groups |
| Producers and consumers deploy at different times | Schema evolution with compatibility rules | Protocol Buffers and Avro compatibility; Confluent Schema Registry |

## Connections and APIs

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Pushing updates to a browser or client | Choose among polling, long polling, server-sent events and WebSockets by direction and frequency | MDN on SSE and WebSockets; HTTP/2 streams |
| A long-lived connection drops and must resume without losing events | Resumable streams with a cursor or last event id | SSE `Last-Event-ID`; Kafka offsets; Slack and Discord gateway resume |
| Opening a connection per request is slow | Connection pooling and keep-alive; multiplexing | HTTP keep-alive; HTTP/2; PgBouncer |
| Clients retry a POST and create duplicates | Idempotency keys on unsafe methods | Stripe API idempotency; IETF Idempotency-Key header draft |
| Two clients overwrite each other's update through the API | Conditional requests with versions | HTTP ETag with `If-Match`; optimistic concurrency |
| Paging through a large, changing list | Cursor (keyset) pagination instead of offset | Stripe and Slack cursors; "use the index, Luke" on keyset paging |
| Changing an API without breaking old clients | Versioning and additive change; deprecation windows | Stripe API versions; Google API design guide |
| One client needs data from five services | API gateway or backend for frontend | BFF pattern; GraphQL federation |
| Letting a client upload or download a file without passing through your server | Pre-signed URLs | S3 and GCS signed URLs |
| Tracing one request across services | Context propagation | W3C Trace Context; OpenTelemetry |

## Reliability under failure

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| A call fails now and then | Retries with exponential backoff and jitter, only for retryable errors | AWS Architecture Blog on backoff and jitter; gRPC retry policy |
| A call hangs forever | Timeouts and deadlines propagated down the call chain | gRPC deadlines; Go `context` |
| A dependency is down and every call waits on it | Circuit breaker | Hystrix and resilience4j; Envoy outlier detection |
| One slow tenant or feature exhausts all threads | Bulkheads: separate pools per dependency or tenant | resilience4j bulkhead; Kubernetes resource limits |
| More traffic than capacity | Load shedding and admission control | Google SRE book on handling overload; Envoy overload manager |
| Tail latency from one slow replica | Hedged requests | "The Tail at Scale" (Dean and Barroso) |
| A feature's dependency fails but the page must still render | Graceful degradation and fallbacks | Netflix fallbacks; feature flags as kill switches |
| Deploys drop in-flight requests | Graceful shutdown: stop accepting, drain, then exit; readiness versus liveness probes | Kubernetes probes and `preStop`; Envoy draining |
| Many users sharing one quota | Rate limiting | Token bucket and leaky bucket; GCRA; Stripe's rate limiters |
| Sharing capacity fairly between tenants | Fair queuing | Weighted fair queuing; deficit round robin |

## Databases and data

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Two transactions read, then both write, and one update disappears | Lost update and write skew; isolation levels | PostgreSQL isolation docs; "A Critique of ANSI SQL Isolation Levels" |
| Two people edit the same row | Optimistic locking (version column) or pessimistic locking (`SELECT ... FOR UPDATE`) | JPA `@Version`; Rails optimistic locking |
| A table used as a job queue by several workers | `SELECT ... FOR UPDATE SKIP LOCKED` with leases | PostgreSQL docs; Oban; graphile-worker; Que |
| A uniqueness rule must hold under concurrency | Let a unique constraint arbitrate; upsert on conflict | PostgreSQL `ON CONFLICT`; MySQL `ON DUPLICATE KEY` |
| A list endpoint runs one query per row | N+1 queries | ORM eager loading; DataLoader batching |
| Renaming a column without downtime | Expand and contract (parallel change) | Martin Fowler on parallel change; gh-ost and pg-osc for online schema change |
| Reads after a write go to a replica that has not caught up | Read-your-writes consistency | Session stickiness; LSN or GTID waits |
| A cache in front of the database | Cache-aside, write-through, write-behind; invalidation on write | Facebook "Scaling Memcache"; Redis patterns |
| A popular cache key expires and the database melts | Cache stampede protection | Request coalescing (Go singleflight); probabilistic early expiration |
| Keeping history and rebuilding state from it | Event sourcing; snapshots plus replay | Event sourcing (Fowler); Kafka compacted topics |
| Reads and writes want different shapes | CQRS; materialised views | CQRS (Greg Young); PostgreSQL materialized views |
| Money or counts that must always add up | Double-entry, append-only ledger | Double-entry bookkeeping; TigerBeetle; Stripe ledger write-ups |
| Many customers in one database | Multi-tenancy: shared schema with row-level security, schema per tenant, or database per tenant | PostgreSQL row-level security; Citus |
| A table grows without bound | Partitioning, retention, archiving | PostgreSQL declarative partitioning; TimescaleDB |
| Deleting while other systems may still refer to the row | Soft delete and tombstones | Cassandra tombstones; GDPR-erasure designs |

## Scheduling, jobs and workflows

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| A job must run later, survive restarts and not run twice | Durable timers and queues with leases | Temporal timers; SQS delay queues; Sidekiq scheduled jobs |
| Cron runs the same job on every replica | Leader-only scheduling or a distributed scheduler | Kubernetes CronJob; Quartz clustering |
| A multi-step task that waits for humans or external systems | Durable execution, workflow as code | Temporal; Restate; AWS Step Functions |
| Steps that depend on each other's outputs | Directed acyclic graph scheduling | Airflow; Dagster; Make and Bazel |
| Too many small writes or calls | Batching and debouncing | Kafka producer batching; DataLoader; Nagle's algorithm |
| Splitting a large computation over machines | Map and reduce; partitioned processing | MapReduce paper; Spark |
| Matching capacity to load | Autoscaling as a control loop | Kubernetes Horizontal Pod Autoscaler; AWS target tracking |
| Placing work on machines with limited resources | Bin packing and scheduling | Kubernetes scheduler; Borg paper |

## Storage and files

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Never losing a write if the process crashes mid-way | Write-ahead log | PostgreSQL WAL; SQLite WAL mode |
| Storing the same file or chunk many times | Content-addressed storage and deduplication | Git objects; IPFS; restic |
| Cheap snapshots and undo | Copy-on-write | ZFS and Btrfs; Git trees; persistent data structures |
| Uploading large files over unreliable networks | Chunked, resumable upload | tus protocol; S3 multipart upload |
| Detecting what differs between two large copies | Merkle trees and anti-entropy | Dynamo and Cassandra repair; rsync rolling checksums |
| Write-heavy storage that must stay fast to read | Log-structured merge trees and compaction | LevelDB and RocksDB; Cassandra |
| Detecting silent corruption | Checksums end to end | ZFS; HDFS block checksums |

## Caching, memory and search

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Choosing what to keep when space runs out | Eviction policies | LRU, LFU, ARC; Caffeine's W-TinyLFU |
| Choosing what stays in a full context window | Paging in a memory hierarchy | Operating-system virtual memory; MemGPT |
| "Have we seen this before?" over huge sets, cheaply | Probabilistic membership | Bloom and cuckoo filters |
| Counting distinct users at scale | Cardinality estimation | HyperLogLog (Redis, BigQuery) |
| Finding documents by words | Inverted index with BM25 ranking | Lucene, Elasticsearch, Tantivy |
| Finding similar items by meaning | Approximate nearest neighbour search | HNSW; FAISS; pgvector |
| Recomputing only what changed | Incremental computation with memoised dependency graphs | Bazel; Salsa (rust-analyzer); spreadsheets |
| Keeping a local copy in step with a server | Conditional fetch and change feeds | HTTP ETags; stale-while-revalidate; Debezium |

## Concurrency inside one process

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Handing work from fast producers to slow consumers | Bounded producer-consumer queue | Go channels; Java `BlockingQueue` |
| Shared state touched by many threads | Message passing instead of shared memory; actors | Erlang and Akka actors; Go "share memory by communicating" |
| Two locks taken in different orders deadlock | Global lock ordering; lock-free with compare-and-swap | Linux kernel lock ordering; `java.util.concurrent` atomics |
| Many readers, rare writers | Read-copy-update; readers-writer locks | Linux RCU |
| Background tasks that outlive their caller or leak | Structured concurrency and cancellation | Trio nurseries; Kotlin coroutines; Go `context` |
| A burst of identical in-flight requests | Request coalescing | Go singleflight |

## Security and identity

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| "Can this user or agent see that object?" | Relationship-based access control | Google Zanzibar; SpiceDB; OpenFGA |
| Roles that grow into hundreds of special cases | RBAC versus ABAC versus ReBAC | NIST RBAC; AWS IAM policies |
| Logging users in through another provider | OAuth 2.0 and OpenID Connect flows (authorization code with PKCE) | RFC 6749; RFC 7636; OIDC Core |
| Long sessions without long-lived tokens | Short-lived access tokens with rotating refresh tokens and reuse detection | OAuth 2.0 Security Best Current Practice |
| Encrypting data with keys you can rotate | Envelope encryption | AWS KMS and Google Cloud KMS data keys |
| Proving a webhook came from the sender | HMAC signatures with timestamps | Stripe and GitHub webhook signatures |
| A tool or agent that should hold only what it needs | Least privilege; capability tokens | Object-capability model; macaroons |
| Knowing who did what, tamper-evidently | Append-only audit log | Certificate Transparency; hash-chained logs |
| Fetching a URL that a user supplied | Server-side request forgery defences | OWASP SSRF cheat sheet |

## Software design inside a codebase

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| The same feature against several vendors | Adapter behind one interface; registry of implementations | Ports and adapters (hexagonal architecture); database drivers |
| Business logic tangled with frameworks and databases | Hexagonal or clean architecture; dependency inversion | Alistair Cockburn; Robert C. Martin |
| Replacing a legacy system piece by piece | Strangler fig | Martin Fowler; branch by abstraction |
| Protecting a clean model from a messy external one | Anti-corruption layer | Domain-Driven Design (Evans) |
| Behaviour that changes with an object's status | Explicit state machine | Statecharts (Harel); XState |
| Undo, redo, queued or replayed actions | Command pattern | Gang of Four; editors' undo stacks |
| Cross-cutting steps around every request | Middleware chain (chain of responsibility) | Express and Koa middleware; Django middleware |
| Swappable algorithms chosen at runtime | Strategy | Gang of Four |
| Reacting to changes in another object | Observer; publish and subscribe in-process | Gang of Four; reactive streams |
| Extending an app without editing its core | Plugin architecture with a stable extension API | VS Code extensions; webpack plugins |
| A complex object built in many optional steps | Builder | Gang of Four |
| Saving several changes as one unit | Unit of work; repository | Fowler, Patterns of Enterprise Application Architecture; SQLAlchemy session |

## Release and operations

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Shipping without a risky big-bang switch | Canary and blue-green releases | Google SRE book; Argo Rollouts |
| Turning a feature on for some users, or off fast | Feature flags | Unleash; LaunchDarkly; OpenFeature |
| Servers drift from their configuration | Immutable infrastructure; declarative config reconciled from Git | Terraform and OpenTofu; GitOps (Argo CD, Flux) |
| Deciding how much unreliability is acceptable | Service level objectives and error budgets | Google SRE book |
| Knowing what to measure | RED for services, USE for resources | Tom Wilkie (RED); Brendan Gregg (USE) |

## Clients and user interfaces

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| The interface should respond before the server confirms | Optimistic updates with rollback | React Query and SWR mutations; Apollo optimistic response |
| Working offline and syncing later | Offline-first sync with conflict resolution | CRDTs (Yjs, Automerge); CouchDB and PouchDB replication |
| A list of thousands of rows | Virtualised rendering | react-window; TanStack Virtual |
| Text editing with fast inserts in large documents | Rope or piece table | VS Code's piece tree; Xi editor ropes |
| Showing what changed between two texts | Diff algorithms | Myers diff (Git); patience diff |

## Agent and model systems

| It looks like | Classic pattern | Read how these do it |
|---|---|---|
| Repeated prompts are slow and expensive | Prefix caching: keep the shared prefix byte-stable and append only | Provider prompt caching; KV cache reuse in vLLM |
| An agent's tool call may run twice after a retry | Idempotent side effects with keys and a ledger | Stripe idempotency keys; the outbox pattern above |
| An agent waits hours for a human approval | Durable execution with a signal | Temporal signals; Step Functions callback tasks |
| An agent loop that should keep a goal true | Control loop with observe, decide, act | Kubernetes controllers; OODA loop |
| Checking that model behaviour did not regress | Regression test suite over recorded cases | Golden tests; snapshot testing |
