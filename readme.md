
# DataLab DataForge

### End-to-End CDC and Lakehouse Data Engineering Platform

[![Docker](https://img.shields.io/badge/Docker-Enabled-blue?logo=docker)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-Enabled-blue?logo=python)](https://www.python.org/)
[![Apache Spark](https://img.shields.io/badge/Apache%20Spark-3.5.9-orange?logo=apachespark)](https://spark.apache.org/)
[![Apache Iceberg](https://img.shields.io/badge/Apache%20Iceberg-1.9.2-green)](https://iceberg.apache.org/)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-2022-red?logo=microsoftsqlserver)](https://www.microsoft.com/en-us/sql-server)
[![Polaris](https://img.shields.io/badge/Apache-Polaris-blue)](https://polaris.apache.org/)
[![RustFS](https://img.shields.io/badge/Object%20Storage-RustFS-orange)](https://rustfs.com/)

DataLab DataForge is a containerized data engineering platform designed to implement an end-to-end Change Data Capture (CDC) pipeline and modern lakehouse architecture.

The platform integrates Microsoft SQL Server, Python, Apache Spark, Apache Iceberg, Apache Polaris, and RustFS to capture, process, catalog, and store data.

---

## Table of Contents

- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Docker Infrastructure](#docker-infrastructure)
- [Container Validation](#container-validation)
- [Network Connectivity](#network-connectivity)
- [SQL Server Validation](#sql-server-validation)
- [Python CDC Validation](#python-cdc-validation)
- [Apache Spark Validation](#apache-spark-validation)
- [Apache Iceberg Validation](#apache-iceberg-validation)
- [RustFS Validation](#rustfs-validation)
- [Polaris Authentication](#polaris-authentication)
- [Polaris API Validation](#polaris-api-validation)
- [End-to-End Validation](#end-to-end-validation)
- [Troubleshooting](#troubleshooting)
- [Security](#security)

---

## Architecture

```mermaid
flowchart TD
    A[Source Applications] --> B[Microsoft SQL Server]
    B --> C[Python CDC]
    C --> D[CDC Events]
    D --> E[Apache Spark]
    E --> F[Apache Iceberg]
    F --> G[Apache Polaris Catalog]
    F --> H[RustFS S3 Storage]

    G --> E
    H --> E
```

### Data Pipeline

1. SQL Server acts as the source database.
2. Python captures database changes using CDC.
3. CDC events are processed by Python.
4. Apache Spark processes incoming data.
5. Apache Iceberg manages lakehouse tables.
6. Apache Polaris provides centralized catalog management.
7. RustFS stores Iceberg data and metadata through its S3-compatible interface.

---

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Source Database | SQL Server 2022 | Transactional database |
| CDC | Python | Change data capture |
| Processing | Apache Spark 3.5.9 | Data processing |
| Table Format | Apache Iceberg 1.9.2 | Lakehouse table format |
| Catalog | Apache Polaris | Iceberg REST catalog |
| Object Storage | RustFS | S3-compatible storage |
| Infrastructure | Docker Compose | Container management |

---

## Repository Structure

```text
datalab-dataforge/
│
├── docker/
│   ├── .env
│   ├── .env.example
│   │
│   ├── spark/
│   │   └── docker-compose.yml
│   │
│   ├── rustFS/
│   │   └── docker-compose.yml
│   │
│   └── polaris/
│       └── docker-compose.yml
│
├── python/
│   ├── requirements.txt
│   ├── config/
│   ├── cdc/
│   └── tests/
│
├── sql/
│   ├── schema/
│   └── scripts/
│
├── notebooks/
├── tests/
├── docs/
│
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Prerequisites

Install the following:

- Docker Desktop
- Docker Compose V2
- Python 3.10+
- Git
- Visual Studio Code
- SQL Server Management Studio (optional)

Verify installations:

```cmd
docker --version
docker compose version
python --version
git --version
```

---

## Environment Configuration

Navigate to the Docker directory:

```cmd
cd C:\WORK\datalab-dataforge\docker
```

Create the environment file:

```cmd
copy .env.example .env
```

Configure the required variables.

Example:

```dotenv
# SQL Server
MSSQL_SA_PASSWORD=ChangeThisStrongPassword!

# Polaris
POLARIS_ROOT_CLIENT_ID=root
POLARIS_ROOT_CLIENT_SECRET=ChangeThisPolarisSecret!

# RustFS
RUSTFS_ACCESS_KEY=cdcadmin
RUSTFS_SECRET_KEY=ChangeThisRustFSSecret!

# Iceberg
ICEBERG_WAREHOUSE=s3://lakehouse/warehouse
AWS_REGION=us-east-1
```

Use the exact variable names referenced in your Docker Compose files.

Never commit `.env` to GitHub.

---

## Docker Infrastructure

All infrastructure services should communicate through:

```text
dataforge-net
```

### Start Apache Spark

From the Docker directory:

```cmd
docker compose --env-file .env -f spark/docker-compose.yml up -d
```

### Start RustFS

```cmd
docker compose --env-file .env -f rustFS/docker-compose.yml up -d
```

### Start Apache Polaris

```cmd
docker compose --env-file .env -f polaris/docker-compose.yml up -d
```

Start SQL Server using its configured Compose file.

> Update Compose paths if your repository uses different filenames or directories.

---

## Container Validation

List all containers:

```cmd
docker ps -a
```

Expected containers:

| Container | Service |
|---|---|
| sql-cdc-lab | SQL Server |
| cdc-spark | Apache Spark |
| cdc-polaris | Apache Polaris |
| cdc-rustfs | RustFS |

Check container status:

```cmd
docker inspect cdc-spark --format "{{.State.Status}}"
docker inspect cdc-polaris --format "{{.State.Status}}"
docker inspect cdc-rustfs --format "{{.State.Status}}"
docker inspect sql-cdc-lab --format "{{.State.Status}}"
```

Check service logs:

```cmd
docker logs --tail 100 cdc-spark
docker logs --tail 100 cdc-polaris
docker logs --tail 100 cdc-rustfs
docker logs --tail 100 sql-cdc-lab
```

Check Polaris health:

```cmd
curl http://localhost:8182/q/health
```

Expected response:

```json
{
  "status": "UP",
  "checks": [
    {
      "name": "Database connections health check",
      "status": "UP"
    }
  ]
}
```

---

## Network Connectivity

Inspect Docker network:

```cmd
docker network inspect dataforge-net
```

Verify Spark:

```cmd
docker inspect cdc-spark --format "{{json .NetworkSettings.Networks}}"
```

Verify Polaris:

```cmd
docker inspect cdc-polaris --format "{{json .NetworkSettings.Networks}}"
```

Verify RustFS:

```cmd
docker inspect cdc-rustfs --format "{{json .NetworkSettings.Networks}}"
```

### Test Spark to Polaris

```cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-polaris/8181"
```

### Test Spark to RustFS

```cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-rustfs/9000"
```

### Test Polaris to RustFS

```cmd
docker exec cdc-polaris bash -c "echo > /dev/tcp/cdc-rustfs/9000"
```

Successful execution without connection errors indicates TCP connectivity.

---

## SQL Server Validation

Enter SQL Server:

```cmd
docker exec -it sql-cdc-lab bash
```

Validate SQL Server:

```bash
sqlcmd -S localhost -U sa -P "YOUR_PASSWORD" -C -Q "SELECT @@VERSION;"
```

Check CDC database configuration:

```sql
SELECT
    name,
    is_cdc_enabled
FROM sys.databases;
```

Check CDC tables:

```sql
SELECT *
FROM cdc.change_tables;
```

Validate that CDC is enabled for the required database and source tables.

---

## Python CDC Validation

Create a Python virtual environment:

```cmd
python -m venv .venv
```

Activate:

```cmd
.venv\Scripts\activate
```

Install dependencies:

```cmd
pip install -r requirements.txt
```

Validate Python:

```cmd
python --version
pip list
```

Run the CDC application:

```cmd
python -m cdc.main
```

Replace the module path with your actual application entry point.

Validate:

- SQL Server connection.
- CDC change detection.
- Python event processing.
- Successful record extraction.
- Error-free execution.

---

## Apache Spark Validation

Enter Spark container:

```cmd
docker exec -it cdc-spark bash
```

Check Spark version:

```bash
/opt/spark/bin/spark-submit --version
```

Check Scala version:

```bash
ls /opt/spark/jars/scala-library-*
```

Expected:

```text
scala-library-2.12.18.jar
```

Check Ivy dependencies:

```bash
ls -lh /tmp/ivy/jars/
```

Start Spark Shell:

```bash
/opt/spark/bin/spark-shell
```

Validate Spark:

```scala
spark.version
```

Expected:

```text
3.5.9
```

Exit Spark Shell:

```text
:quit
```

Spark Web UI:

```text
http://localhost:4040
```

---

## Apache Iceberg Validation

Check Spark configuration:

```cmd
docker exec cdc-spark cat /opt/spark/conf/spark-defaults.conf
```

Expected configuration:

```properties
spark.jars.packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.9.2,org.apache.iceberg:iceberg-aws-bundle:1.9.2

spark.sql.extensions org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions

spark.jars.ivy /tmp/ivy
```

Verify Iceberg dependencies:

```cmd
docker exec cdc-spark ls /tmp/ivy/jars/
```

Start Spark Shell:

```cmd
docker exec -it cdc-spark /opt/spark/bin/spark-shell
```

Validate Iceberg extension:

```scala
spark.conf.get("spark.sql.extensions")
```

Expected:

```text
org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions
```

The extension configuration confirms that Spark has the Iceberg extension configured. Actual catalog and table operations must also be tested.

---

## RustFS Validation

Check container:

```cmd
docker ps --filter name=cdc-rustfs
```

Check port mappings:

```cmd
docker port cdc-rustfs
```

Expected ports:

| Port | Service |
|---|---|
| 9000 | S3 API |
| 9001 | Management Console |

Check storage:

```cmd
docker exec cdc-rustfs sh -c "ls -la /data"
```

Expected directory:

```text
/data/lakehouse
```

RustFS Console:

```text
http://localhost:9001
```

S3 endpoints:

**Internal Docker endpoint:**

```text
http://cdc-rustfs:9000
```

**External host endpoint:**

```text
http://localhost:9000
```

Containers on `dataforge-net` should use the internal endpoint.

---

## Polaris Authentication

Apache Polaris uses OAuth 2.0 client credentials for authentication.

### Generate OAuth Token from Windows CMD

Navigate to the Docker directory:

```cmd
cd C:\WORK\datalab-dataforge\docker
```

Load Polaris secret from `.env`:

```cmd
for /f "tokens=1,* delims==" %A in ('findstr "^POLARIS_ROOT_CLIENT_SECRET=" .env') do set "POLARIS_SECRET=%B"
```

Generate token:

```cmd
curl -s -X POST "http://localhost:8181/api/catalog/v1/oauth/tokens" -H "Content-Type: application/x-www-form-urlencoded" -d "grant_type=client_credentials&client_id=root&client_secret=%POLARIS_SECRET%&scope=PRINCIPAL_ROLE:ALL"
```

Expected response:

```json
{
  "access_token": "YOUR_ACCESS_TOKEN",
  "token_type": "bearer",
  "expires_in": 3600
}
```

Clear the secret:

```cmd
set POLARIS_SECRET=
```

### Generate OAuth Token from Spark Container

Enter Spark:

```cmd
docker exec -it cdc-spark bash
```

Run:

```bash
read -s -p "Polaris client secret: " SECRET
echo

TOKEN=$(curl -s -X POST \
  http://cdc-polaris:8181/api/catalog/v1/oauth/tokens \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=root" \
  --data-urlencode "client_secret=${SECRET}" \
  --data-urlencode "scope=PRINCIPAL_ROLE:ALL" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

unset SECRET

test -n "$TOKEN" && echo "OAuth token obtained"
```

The token is stored in the current shell session.

---

## Polaris API Validation

### 1. Validate Catalog Configuration API

```bash
curl -i \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  http://cdc-polaris:8181/api/catalog/v1/config
```

Expected:

```text
HTTP/1.1 200 OK
```

### 2. Validate Polaris Management API

```bash
curl -i \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  http://cdc-polaris:8181/api/management/v1/catalogs
```

Expected when no catalogs exist:

```json
{
  "catalogs": []
}
```

HTTP 200 confirms that the authenticated management API is accessible.

### 3. Validate Catalog Creation Configuration

Inspect catalog configuration:

```cmd
docker exec cdc-spark cat /opt/spark/conf/spark-defaults.conf
```

Example Polaris catalog creation configuration:

```json
{
  "catalog": {
    "name": "lakehouse",
    "type": "INTERNAL",
    "readOnly": false,
    "properties": {
      "default-base-location": "s3://lakehouse/warehouse"
    },
    "storageConfigInfo": {
      "storageType": "S3",
      "allowedLocations": [
        "s3://lakehouse/"
      ],
      "endpoint": "http://localhost:9000",
      "endpointInternal": "http://cdc-rustfs:9000",
      "pathStyleAccess": true,
      "region": "us-east-1"
    }
  }
}
```

A successful OAuth token and HTTP 200 response do not automatically mean that the lakehouse catalog exists.

The catalog must be created through the appropriate Polaris management API.

---

## End-to-End Validation

Use the following checklist to validate the complete platform.

| No. | Component | Validation |
|---|---|---|
| 1 | Docker | All containers running |
| 2 | Network | All containers attached to dataforge-net |
| 3 | SQL Server | Database accessible |
| 4 | Python CDC | Changes captured |
| 5 | Spark | Spark session initialized |
| 6 | Iceberg | Dependencies loaded |
| 7 | RustFS | S3 endpoint accessible |
| 8 | Polaris | OAuth token generated |
| 9 | Polaris API | HTTP 200 response |
| 10 | Catalog | Lakehouse catalog created |
| 11 | Iceberg | Table creation successful |
| 12 | Storage | Data and metadata persisted in RustFS |

### Final Integration Test

The platform is fully validated when:

- SQL Server CDC changes are captured.
- Python processes the CDC records.
- Spark reads and processes the data.
- Polaris successfully registers the Iceberg catalog.
- Spark creates and writes Iceberg tables.
- RustFS stores Iceberg data and metadata.
- Spark successfully reads the stored Iceberg tables.

---

## Troubleshooting

### Empty Compose File

Error:

```text
empty compose file
```

Solution:

```cmd
docker compose -f spark/docker-compose.yml config
```

### Spark Ivy Permission Error

Error:

```text
FileNotFoundException: /nonexistent/.ivy2/cache
```

Solution:

Configure a writable Ivy directory:

```properties
spark.jars.ivy /tmp/ivy
```

### Polaris Unauthorized Client

Error:

```json
{
  "error": "unauthorized_client",
  "error_description": "The client is not authorized"
}
```

Check:

- Polaris client ID.
- Polaris client secret.
- OAuth grant type.
- Requested scope.
- Running container environment configuration.

### Polaris Empty Catalog List

Response:

```json
{
  "catalogs": []
}
```

This means the authenticated API returned successfully, but no catalogs are registered for the authenticated principal.

Create the catalog before testing Iceberg table operations.

### RustFS Connectivity Error

Check:

```cmd
docker logs cdc-rustfs
```

Test:

```cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-rustfs/9000"
```

---

## Security Best Practices

- Never commit `.env` files.
- Never publish OAuth tokens.
- Use strong database passwords.
- Use separate Polaris and RustFS credentials.
- Rotate credentials periodically.
- Restrict external storage access.
- Apply least-privilege permissions.
- Use TLS for production deployments.
- Use a secrets manager for production credentials.

---

## Future Enhancements

- Automated CDC ingestion.
- Spark Structured Streaming.
- Iceberg incremental processing.
- Automated Polaris catalog provisioning.
- RustFS bucket management.
- Data quality validation.
- Schema evolution.
- Data lineage.
- Monitoring and observability.
- Automated integration testing.
- CI/CD pipeline integration.

---

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## Author

**DataLab DataForge**

GitHub Repository:

https://github.com/ishantkul86/datalab-dataforge

---

**DataLab DataForge**

*Building a modern, scalable, open lakehouse data engineering platform.*
