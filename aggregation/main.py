import logging
import os
import signal
import sys
import time
import psycopg2
from psycopg2 import OperationalError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AggregationService")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "food_orders")

AGGREGATION_INTERVAL = int(os.getenv("AGGREGATION_INTERVAL", "10")) # seconds

running = True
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

def run_aggregation():
    """Run SQL aggregation query to update metrics for delivered orders."""
    global conn
    
    if conn is None or conn.closed != 0:
        conn = get_db_connection()
        
    try:
        with conn.cursor() as cursor:
            # Upsert logic to continuously compute metrics per restaurant
            agg_query = """
                INSERT INTO aggregated_restaurant_metrics (restaurant_id, total_orders, total_revenue, last_updated)
                SELECT 
                    restaurant_id, 
                    COUNT(*) as total_orders, 
                    SUM(price) as total_revenue,
                    NOW() as last_updated
                FROM raw_orders
                GROUP BY restaurant_id
                ON CONFLICT (restaurant_id) DO UPDATE 
                SET total_orders = EXCLUDED.total_orders, 
                    total_revenue = EXCLUDED.total_revenue,
                    last_updated = EXCLUDED.last_updated;
            """
            cursor.execute(agg_query)
        conn.commit()
        logger.info("Successfully updated aggregated metrics.")
    except Exception as e:
        logger.error(f"Failed to run aggregation: {e}")
        conn.rollback()

def main():
    global conn
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info(f"Starting Aggregation Service. Interval: {AGGREGATION_INTERVAL}s")

    while running:
        run_aggregation()
        time.sleep(AGGREGATION_INTERVAL)

    logger.info("Closing DB connection and exiting.")
    if conn and conn.closed == 0:
        conn.close()

if __name__ == "__main__":
    main()
