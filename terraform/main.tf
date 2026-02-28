terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0.1"
    }
  }
}

provider "docker" {
  host = "npipe:////./pipe/docker_engine" # Windows Named Pipe format for Docker Desktop
}

resource "docker_network" "stream_net" {
  name = "stream-net"
}

# NOTE: For a full local setup using Terraform equivalent to docker-compose,
# you would define docker_image and docker_container resources for each service.
# However, for local development, docker-compose is typically preferred.
# This serves as a starting point to illustrate infrastructure-as-code.

resource "docker_image" "postgres" {
  name         = "postgres:15"
  keep_locally = false
}

resource "docker_container" "postgres" {
  image = docker_image.postgres.image_id
  name  = "postgres"

  env = [
    "POSTGRES_USER=user",
    "POSTGRES_PASSWORD=password",
    "POSTGRES_DB=food_orders"
  ]

  ports {
    internal = 5432
    external = 5432
  }

  volumes {
    host_path      = abspath("${path.module}/../db/init.sql")
    container_path = "/docker-entrypoint-initdb.d/init.sql"
  }

  networks_advanced {
    name = docker_network.stream_net.name
  }
}
