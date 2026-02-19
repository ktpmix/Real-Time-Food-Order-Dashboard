# Real-Time Food Order Streaming Pipeline

A production-style real-time streaming pipeline designed for high throughput, simulating a food delivery platform. It uses Kafka as a message broker to stream simulated orders, processes and sinks them idempotently into PostgreSQL, aggregates metrics continuously, and serves live data via a Streamlit Dashboard.

## Architecture

```text
[Order Producer] 
   (Python) ---> Generates JSON orders
       |
       v
[Apache Kafka] ---> Topic: "orders" (3 partitions)
       |
       v
[Kafka Consumer] 
   (Python) ---> Reads Kafka topic 'orders', writes to DB
       |         Idempotent DB inserts (ON CONFLICT DO UPDATE)
       v         Manual offset commits for at-least-once processing
[PostgreSQL] ---> Stores raw orders and aggregated metrics
       |
       v
[Aggregation Service]
   (Python) ---> Periodically runs SQL aggregations on raw orders
       |         and updates 'aggregated_restaurant_metrics' table
       v
[Streamlit Dashboard]
   (Python) ---> Live auto-refreshing UI displaying total revenue, 
                 order volume per restaurant, and raw recent orders.
```

## Folder Structure

- `/db`: Database initialization scripts (SQL schema containing idempotency constraints).
- `/producer`: Python script generating simulated traffic to Kafka.
- `/consumer`: Python script reading Kafka and writing to PostgreSQL.
- `/aggregation`: Python service computing summary statistics at regular intervals.
- `/dashboard`: Streamlit real-time UI mapping to PostgreSQL.
- `/k8s`: Kubernetes Deployment YAMLs.
- `/terraform`: Terraform scripts for bootstrapping local Docker infrastructure.
- `docker-compose.yml`: For rapid local deployment of all services.

## How to Run

1. Ensure Docker and Docker Compose are installed.
2. In the root directory (`/de_project`), run:

```bash
docker-compose up -d --build
```

3. View logs to verify startup:

```bash
# Check producer logs (generating orders)
docker logs -f producer

# Check consumer logs (processing orders)
docker logs -f consumer
```

4. Open the Streamlit Dashboard in your browser:
   **http://localhost:8501**

5. To shut down gracefully:

```bash
docker-compose down -v
```

## Design Decisions and Tradeoffs

1. **Idempotency and Exactly-Once Semantics:**
   - **Decision:** The consumer uses an `ON CONFLICT (order_id) DO UPDATE` strategy when inserting into PostgreSQL. It disables `auto.commit` and only manually commits Kafka offsets *after* a successful database transaction.
   - **Tradeoff:** This ensures *effectively-once* processing even under failure scenarios at the cost of slight performance overhead due to DB conflict checks.
2. **Key-based Partitioning:**
   - **Decision:** The producer uses `restaurant_id` as the message key.
   - **Advantage:** Guarantees that all events for a specific restaurant go to the same partition. This ensures strict ordering per restaurant if stateful stream processing is needed later.
3. **Periodic SQL Aggregation vs. Kafka Streams/Flink:**
   - **Decision:** Used a dedicated Python script running periodic `INSERT ... SELECT ... ON CONFLICT` over the raw table instead of a heavy stream processor.
   - **Tradeoff:** This is simpler to implement and deploy for basic metrics, but it increases the load on the transactional database (PostgreSQL) and introduces minor latency bounded by the aggregation interval.

## Scaling Strategy

Handling high throughput in a startup scenario:

1. **Partition vs. Consumer Scaling:**
   - Kafka topics are divided into partitions (defaulted to 3 here). The consumer group (`order_consumer_group`) can scale up to the number of partitions.
   - **Strategy:** If consumer lag increases, scale the topic to `N` partitions and scale the Consumer Kubernetes Deployment to `N` replicas.
2. **Database Bottlenecks:**
   - The current setup writes all raw orders to a single PostgreSQL instance. High throughput will eventually cause I/O bottlenecks.
   - **Strategy:** Introduce connection pooling (e.g., PgBouncer). If throughput exceeds a single node's capacity, partition the `raw_orders` table by `date` or `restaurant_id`, or sink raw data to a scalable OLAP store (like ClickHouse) while reserving PostgreSQL for metadata/aggregations.
3. **Producer Scaling:**
   - Producers are stateless and horizontal scaling is trivial. Add more pods behind a load balancer if needed. 

## Advanced Features Included

- Proper environment variable configuration (`KAFKA_BOOTSTRAP_SERVERS`, `DB_HOST`, etc.).
- Graceful shutdown mechanisms using signal handling in all Python services.
- Wait-and-retry logic inside consumer connections to prevent startup race conditions with the database.
- Included `/k8s` manifests for Kubernetes-native deployment.
