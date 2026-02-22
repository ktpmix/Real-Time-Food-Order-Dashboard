import json
import logging
import os
import random
import signal
import sys
import time
import uuid
from datetime import datetime
from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("OrderProducer")

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TOPIC_NAME = "orders"
NUM_PARTITIONS = 3
REPLICATION_FACTOR = 1

def delivery_report(err, msg):
    """ Called once for each message produced to indicate delivery result.
        Triggered by poll() or flush(). """
    if err is not None:
        logger.error(f"Message delivery failed: {err}")
    else:
        logger.info(f"Message delivered to {msg.topic()} [{msg.partition()}] at offset {msg.offset()}")

def create_topic(admin_client, topic_name):
    """Creates a kafka topic if it doesn't already exist."""
    max_retries = 30
    topics = {}
    for attempt in range(max_retries):
        try:
            topics = admin_client.list_topics(timeout=5).topics
            break
        except Exception as e:
            logger.warning(f"Kafka not ready, retrying... ({e})")
            if attempt == max_retries - 1:
                logger.error("Failed to connect to Kafka. Exiting.")
                sys.exit(1)
            time.sleep(2)

    if topic_name not in topics:
        logger.info(f"Topic {topic_name} does not exist. Creating...")
        new_topic = NewTopic(topic_name, num_partitions=NUM_PARTITIONS, replication_factor=REPLICATION_FACTOR)
        futures = admin_client.create_topics([new_topic])
        for topic, future in futures.items():
            try:
                future.result()
                logger.info(f"Topic {topic_name} created.")
            except Exception as e:
                logger.error(f"Failed to create topic {topic_name}: {e}")
    else:
        logger.info(f"Topic {topic_name} already exists.")

def generate_order():
    """Generates a random food order."""
    restaurants = [f"restaurant_{i}" for i in range(1, 11)]
    statuses = ["PENDING", "PREPARING", "READY", "DELIVERING", "DELIVERED"]
    weights = [0.1, 0.2, 0.1, 0.2, 0.4] # Mostly delivered
    
    order = {
        "order_id": str(uuid.uuid4()),
        "restaurant_id": random.choice(restaurants),
        "price": round(random.uniform(5.0, 100.0), 2),
        "status": random.choices(statuses, weights=weights)[0],
        "timestamp": datetime.utcnow().isoformat()
    }
    return order

# Global producer instance for graceful shutdown
producer = None
running = True

def signal_handler(sig, frame):
    global running
    logger.info("Graceful shutdown initiated...")
    running = False
    if producer is not None:
        producer.flush()
    sys.exit(0)

def main():
    global producer
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info(f"Starting producer, connecting to {KAFKA_BOOTSTRAP_SERVERS}...")
    
    # Admin client for topic creation
    admin_client = AdminClient({'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS})
    create_topic(admin_client, TOPIC_NAME)

    producer_conf = {
        'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
        'client.id': 'order_producer'
    }
    producer = Producer(producer_conf)

    logger.info("Starting to generate orders...")
    
    while running:
        try:
            order = generate_order()
            order_json = json.dumps(order)
            
            # Using restaurant_id as key ensures that all orders for a restaurant go to the same partition
            producer.produce(
                topic=TOPIC_NAME,
                key=order['restaurant_id'],
                value=order_json,
                callback=delivery_report
            )
            
            # Serve delivery reports
            producer.poll(0)
            
            # Sleep for a short random time to simulate real traffic
            time.sleep(random.uniform(0.1, 0.5))
            
        except Exception as e:
            logger.error(f"Exception while producing message: {e}")
            time.sleep(1) # Backoff on error

if __name__ == "__main__":
    main()
