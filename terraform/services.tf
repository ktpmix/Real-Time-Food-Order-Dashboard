resource "docker_image" "zookeeper" {
  name         = "confluentinc/cp-zookeeper:7.4.0"
  keep_locally = true
}

resource "docker_container" "zookeeper" {
  name  = "zookeeper"
  image = docker_image.zookeeper.image_id

  env = [
    "ZOOKEEPER_CLIENT_PORT=2181",
    "ZOOKEEPER_TICK_TIME=2000"
  ]

  ports {
    internal = 2181
    external = 2181
  }

  networks_advanced {
    name = docker_network.stream_net.name
  }
}

resource "docker_image" "kafka" {
  name         = "confluentinc/cp-kafka:7.4.0"
  keep_locally = true
}

resource "docker_container" "kafka" {
  name  = "kafka"
  image = docker_image.kafka.image_id

  env = [
    "KAFKA_BROKER_ID=1",
    "KAFKA_ZOOKEEPER_CONNECT=zookeeper:2181",
    "KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://kafka:9092,PLAINTEXT_HOST://localhost:29092",
    "KAFKA_LISTENERS=PLAINTEXT://0.0.0.0:9092,PLAINTEXT_HOST://0.0.0.0:29092",
    "KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT",
    "KAFKA_INTER_BROKER_LISTENER_NAME=PLAINTEXT",
    "KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1"
  ]

  ports {
    internal = 9092
    external = 9092
  }
  ports {
    internal = 29092
    external = 29092
  }

  networks_advanced {
    name = docker_network.stream_net.name
  }
  depends_on = [docker_container.zookeeper]
}

resource "docker_image" "producer" {
  name         = "custom-food-producer:latest"
  keep_locally = true
}

resource "docker_container" "producer" {
  name  = "producer"
  image = docker_image.producer.image_id

  env = [
    "KAFKA_BOOTSTRAP_SERVERS=kafka:9092"
  ]

  networks_advanced {
    name = docker_network.stream_net.name
  }
  depends_on = [docker_container.kafka]
}

resource "docker_image" "consumer" {
  name         = "custom-food-consumer:latest"
  keep_locally = true
}

resource "docker_container" "consumer" {
  name  = "consumer"
  image = docker_image.consumer.image_id

  env = [
    "KAFKA_BOOTSTRAP_SERVERS=kafka:9092",
    "DB_HOST=postgres",
    "DB_PORT=5432",
    "DB_USER=user",
    "DB_PASSWORD=password",
    "DB_NAME=food_orders"
  ]

  networks_advanced {
    name = docker_network.stream_net.name
  }
  depends_on = [docker_container.kafka, docker_container.postgres]
}

resource "docker_image" "aggregation" {
  name         = "custom-food-aggregation:latest"
  keep_locally = true
}

resource "docker_container" "aggregation" {
  name  = "aggregation"
  image = docker_image.aggregation.image_id

  env = [
    "DB_HOST=postgres",
    "DB_PORT=5432",
    "DB_USER=user",
    "DB_PASSWORD=password",
    "DB_NAME=food_orders"
  ]

  networks_advanced {
    name = docker_network.stream_net.name
  }
  depends_on = [docker_container.postgres]
}

resource "docker_image" "dashboard" {
  name         = "custom-food-dashboard:latest"
  keep_locally = true
}

resource "docker_container" "dashboard" {
  name  = "dashboard"
  image = docker_image.dashboard.image_id

  env = [
    "DB_HOST=postgres",
    "DB_PORT=5432",
    "DB_USER=user",
    "DB_PASSWORD=password",
    "DB_NAME=food_orders"
  ]

  ports {
    internal = 8501
    external = 8501
  }

  networks_advanced {
    name = docker_network.stream_net.name
  }
  depends_on = [docker_container.postgres]
}
