# Kubernetes Deployment (K8s)

This document describes the structure and usage of the Kubernetes configuration files for the Food Streaming Pipeline project.

## Architecture

The `deployments.yaml` file provisions the following system components within the `food-streaming` namespace:

1. Infrastructure Core:
   - Zookeeper: Manages the cluster for Kafka (Port: 2181)
   - Kafka: Central message broker for data streaming (Ports: 9092, 29092)
   - PostgreSQL: Primary database (Port: 5432)

2. Application Core:
   - Producer: Simulates and sends order data to Kafka
   - Consumer (x2 Replicas): Consumes data from Kafka and stores it in PostgreSQL
   - Aggregation: Service that processes and summarizes raw data (Runs every 10 seconds)
   - Dashboard (Streamlit): Web-based dashboard for data visualization (Port: 8501, LoadBalancer type)

## Setup and Deployment

Prerequisites:
- A running Kubernetes Cluster (e.g., Minikube, Docker Desktop K8s, or a Cloud K8s provider)
- Since this project uses local images, ensure you have built the application images (Producer, Consumer, Aggregation, Dashboard) before deploying.

1. Deploy the system:
   ```bash
   kubectl apply -f deployments.yaml
   ```

2. Status Check:
   Check the status of all Pods:
   ```bash
   kubectl get pods -n food-streaming
   ```
   Check the status of Services (to find the port/IP or LoadBalancer for the Dashboard):
   ```bash
   kubectl get svc -n food-streaming
   ```

3. View Logs:
   You can view the runtime logs of the Consumer (replace the pod name accordingly):
   ```bash
   kubectl logs -f <consumer-pod-name> -n food-streaming
   ```

4. Teardown:
   ```bash
   kubectl delete -f deployments.yaml
   ```

## Scaling
If there is a high volume of incoming data, you can scale the Consumer to match the number of Kafka Partitions by modifying the `replicas` value in `deployments.yaml` or by running the following command:
```bash
kubectl scale deployment consumer --replicas=3 -n food-streaming
```
