import os
import time
import psycopg2
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(
    page_title="Real-Time Food Order Dashboard",
    layout="wide"
)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "food_orders")

@st.cache_resource
def get_db_connection():
    try:
        connection = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return connection
    except Exception as e:
        st.error(f"Error connecting to database: {e}")
        return None

def fetch_aggregated_metrics():
    conn = get_db_connection()
    if conn is None:
         return pd.DataFrame()
    
    query = "SELECT * FROM aggregated_restaurant_metrics ORDER BY total_revenue DESC"
    try:
        df = pd.read_sql(query, conn)
        return df
    except Exception as e:
         st.error(f"Error fetching data: {e}")
         return pd.DataFrame()

def fetch_recent_orders():
    conn = get_db_connection()
    if conn is None:
         return pd.DataFrame()
    
    query = "SELECT * FROM raw_orders ORDER BY order_timestamp DESC LIMIT 50"
    try:
        df = pd.read_sql(query, conn)
        return df
    except Exception as e:
         st.error(f"Error fetching data: {e}")
         return pd.DataFrame()

st.title("🍔 Real-Time Food Order Dashboard")
st.markdown("Live analytics from Kafka and PostgreSQL")

placeholder = st.empty()

# Auto-refresh loop
while True:
    metrics_df = fetch_aggregated_metrics()
    recent_orders_df = fetch_recent_orders()
    
    with placeholder.container():
        if not metrics_df.empty:
            total_revenue = metrics_df['total_revenue'].sum()
            total_orders = metrics_df['total_orders'].sum()
            
            # Key Metrics
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Platform Revenue", f"${total_revenue:,.2f}")
            col2.metric("Total Food Orders", f"{total_orders:,}")
            col3.metric("Active Restaurants", f"{len(metrics_df)}")
            
            st.markdown("---")
            
            # Charts
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                st.subheader("Top Restaurants by Revenue")
                fig_rev = px.bar(
                    metrics_df.head(10), 
                    x='restaurant_id', 
                    y='total_revenue',
                    color='total_revenue',
                    color_continuous_scale="Viridis",
                    labels={'total_revenue': 'Revenue ($)', 'restaurant_id': 'Restaurant'}
                )
                st.plotly_chart(fig_rev, use_container_width=True)
                
            with col_chart2:
                st.subheader("Order Volume by Restaurant")
                fig_ord = px.pie(
                    metrics_df.head(10), 
                    names='restaurant_id', 
                    values='total_orders',
                    hole=0.4
                )
                st.plotly_chart(fig_ord, use_container_width=True)
                
            st.markdown("---")
            
        else:
            st.warning("No aggregated metrics available yet. Waiting for data...")

        if not recent_orders_df.empty:
            st.subheader("Recent Live Orders")
            st.dataframe(
                recent_orders_df[['order_id', 'restaurant_id', 'price', 'status', 'order_timestamp']], 
                use_container_width=True, 
                hide_index=True
            )
        else:
            st.info("No raw orders yet.")
            
    # Refresh interval
    time.sleep(2)
