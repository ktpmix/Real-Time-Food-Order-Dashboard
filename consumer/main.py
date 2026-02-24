import json
import logging
import os
import signal
import sys
import time
import psycopg2
from psycopg2.extras import DictCursor
from psycopg2 import IntegrityError, OperationalError
from confluent_kafka import Consumer, KafkaException, KafkaError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("KafkaConsumer")

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TOPIC_NAME = "orders"
CONSUMER_GROUP = "order_consumer_group"

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "food_orders")

running = True
consumer = None
conn = None

def signal_handler(sig, frame):
    global running
    logger.info("Graceful shutdown initiated...")
    running = False

def get_db_connection():
    """Establish and return a database connection, with retries."""
    retries = 5
    while retries > 0:
        try:
            connection = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME
            )
            return connection
        except OperationalError as e:
            logger.warning(f"Database connection failed. Retrying... ({retries} left). Error: {e}")
            time.sleep(5)
            retries -= 1
    logger.error("Failed to connect to the database after multiple retries.")
    sys.exit(1)

def insert_order(order):
    """Insert order into PostgreSQL idempotently."""
    global conn
    
    if conn is None or conn.closed != 0:
        conn = get_db_connection()
        
    try:
        with conn.cursor() as cursor:
            insert_query = """
                INSERT INTO raw_orders (order_id, restaurant_id, price, status, order_timestamp)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (order_id) DO UPDATE 
                SET status = EXCLUDED.status, order_timestamp = EXCLUDED.order_timestamp;
            """
            cursor.execute(insert_query, (
                order['order_id'],
                order['restaurant_id'],
                order['price'],
                order['status'],
                order['timestamp']
            ))
        conn.commit()
        return True
    
    except IntegrityError as e:
        # Handles potential concurrent duplicate insertions not caught by ON CONFLICT
        logger.warning(f"Integrity error for order {order.get('order_id')}: {e}")
        conn.rollback()
        return True # Treat as success so we map commit offset later
    except OperationalError as e:
        logger.error(f"Database connection error: {e}")
        conn = None # Force reconnect
        return False
    except Exception as e:
        logger.error(f"Failed to insert order: {e}")
        conn.rollback()
        return False

def main():
    global consumer, conn
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    conn = get_db_connection()
    logger.info("Connected to PostgreSQL successfully.")

    consumer_conf = {
        'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
        'group.id': CONSUMER_GROUP,
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': False # Manual commit for exactly-once or at-least-once semantics
    }
    
    consumer = Consumer(consumer_conf)
    consumer.subscribe([TOPIC_NAME])
    
    logger.info("Kafka Consumer started and subscribed to topic.")

    while running:
        # Poll for messages
        msg = consumer.poll(timeout=1.0)
        
        if msg is None:
            continue
        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                logger.debug(f"Reached end of partition {msg.partition()}")
            else:
                logger.error(f"Consumer error: {msg.error()}")
                raise KafkaException(msg.error())
            continue

        try:
            value = msg.value().decode('utf-8')
            order = json.loads(value)
            
            # Idempotent database insert
            success = insert_order(order)
            
            if success:
                # Commit offset ONLY if db insertion was successful
                consumer.commit(asynchronous=False)
                logger.info(f"Processed and committed order {order.get('order_id')}")
            else:
                logger.warning(f"Failed to process order {order.get('order_id')}. Will retry.")
                # We could implement more complex retry logic here (e.g. DLQ, backoff)
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}. Skipping massage.")
            consumer.commit(asynchronous=False) # Commit to skip bad format message
        except Exception as e:
            logger.error(f"Unexpected error processing message: {e}")
            time.sleep(1) # Prevent tight loop on recurring error

    logger.info("Closing Kafka consumer and DB connection.")
    consumer.close()
    if conn and conn.closed == 0:
        conn.close()

if __name__ == "__main__":
    main()
