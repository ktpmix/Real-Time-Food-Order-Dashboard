-- Create raw orders table
CREATE TABLE IF NOT EXISTS raw_orders (
    order_id VARCHAR(255) PRIMARY KEY,
    restaurant_id VARCHAR(255) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    status VARCHAR(50) NOT NULL,
    order_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create aggregated metrics table
CREATE TABLE IF NOT EXISTS aggregated_restaurant_metrics (
    restaurant_id VARCHAR(255) PRIMARY KEY,
    total_orders INT NOT NULL DEFAULT 0,
    total_revenue DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- For idempotency, the primary key on order_id ensures we don't insert the same order twice.
