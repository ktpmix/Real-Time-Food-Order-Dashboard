# Terraform Infrastructure as Code (IaC)

This document explains the automated infrastructure management for the Food Streaming project using Terraform.

## About Terraform in this Project
This project uses Terraform to manage Docker containers as an alternative to the standard `docker-compose` approach. This demonstrates the capabilities of Infrastructure as Code (IaC). Although Docker Compose is more commonly used for local environments, this concept can be directly extended to provision a K8s cluster on a cloud provider.

In this example (`main.tf`), the infrastructure provisioned on Docker Desktop (Windows) includes:
- Docker Network: `stream-net`
- Docker Container: A PostgreSQL database instance `postgres:15` named `tf-postgres`

## Installation and Execution

Prerequisites:
- Terraform installed on your system
- Docker Desktop (Windows) running

1. Initialize:
   Prepare the working directory and download the required provider (`kreuzwerker/docker`).
   ```bash
   terraform init
   ```

2. Plan:
   Preview the actions Terraform will take (create/update/destroy) before applying them.
   ```bash
   terraform plan
   ```

3. Apply:
   Execute the plan to create the containers and networks as defined (type `yes` to confirm).
   ```bash
   terraform apply
   ```
   Note: Once applied successfully, you can verify it by running `docker ps` to see `tf-postgres` running.

4. Destroy:
   Use this command when you want to remove all containers, networks, and resources created by Terraform.
   ```bash
   terraform destroy
   ```

## Next Steps
To have Terraform manage the entire infrastructure stack (Kafka, Zookeeper, Producer, etc.), you can add additional `docker_image` and `docker_container` resources into the `main.tf` file, following the existing pattern used for `postgres`.
