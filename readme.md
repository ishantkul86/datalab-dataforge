DataForge — End-to-End Docker, Spark, Iceberg, Polaris & RustFS Setup

Project: DataForge
Environment: Windows 11 + Docker Desktop
Docker Engine: Linux containers
Spark: 3.5.9
Java: 17
Scala: 2.12.18
Apache Iceberg: 1.9.2
Apache Polaris: apache/polaris:latest
Object Storage: RustFS
Source Database: Microsoft SQL Server 2022

1. Architecture

DataForge implements the following CDC-based lakehouse architecture:

text
                  DATAFORGE ARCHITECTURE

              Microsoft SQL Server 2022
                         |
                         |
                    Python CDC
                         |
                         |
                  Apache Spark 3.5.9
                         |
                         |
                  Apache Iceberg 1.9.2
                         |
                    REST API
                         |
                  Apache Polaris
                    (Catalog)
                         |
                         |
                      RustFS
                  (S3 Object Storage)
                         |
                         |
                 Parquet + Iceberg
                     Metadata

Component responsibilities
Component	Responsibility
SQL Server	Transactional source database
Python	CDC extraction and incremental ingestion
Spark	Data processing and transformation
Iceberg	Open table format and ACID transactions
Polaris	Iceberg REST catalog and access control
RustFS	S3-compatible object storage
Docker network architecture

All services communicate through the Docker bridge network:

text
Network: dataforge-net
Subnet:  172.18.0.0/16
Gateway: 172.18.0.1

Container	Internal hostname	Port
SQL Server	sql-cdc-lab	1433
Spark	cdc-spark	7077, 8080, 4040
Polaris	cdc-polaris	8181, 8182
RustFS	cdc-rustfs	9000, 9001

Important: Containers communicate using Docker hostnames, not localhost.

For example:

Spark to Polaris: http://cdc-polaris:8181
Spark to RustFS: http://cdc-rustfs:9000
Polaris to RustFS: http://cdc-rustfs:9000
Windows to Polaris: http://localhost:8181
Windows to RustFS: http://localhost:9000
2. Project directory structure

Expected directory structure:

text
C:\WORK\datalab-dataforge
│
├── docker
│   │
│   ├── .env
│   │
│   ├── spark
│   │   └── docker-compose.yml
│   │
│   ├── rustFS
│   │   └── docker-compose.yml
│   │
│   ├── polaris
│   │   └── docker-compose.yml
│   │
│   └── sqlserver
│       └── docker-compose.yml
│
├── python
│   └── cdc
│
├── config
│
├── scripts
│
└── README.md


The directory names above describe the intended project organization. Use the actual Compose filenames in your repository if they differ.

3. Environment variables

Navigate to the Docker directory:

cmd
cd C:\WORK\datalab-dataforge\docker


Check the environment file:

cmd
dir /a .env


Example .env configuration:

env
# SQL SERVER
MSSQL_SA_PASSWORD=ChangeThis_StrongPassword123!

# POLARIS
POLARIS_ROOT_CLIENT_ID=root
POLARIS_ROOT_CLIENT_SECRET=ReplaceWithYourNewSecret

# RUSTFS
RUSTFS_ACCESS_KEY=cdcadmin
RUSTFS_SECRET_KEY=ReplaceWithYourNewRustFSSecret


Use the same RustFS credentials in every service that needs direct S3 access.

Security rules:

Never commit .env to Git.
Never print OAuth tokens or passwords in logs.
Do not use root credentials for production Spark applications.
Use dedicated principals and restricted permissions for production.
4. Start Docker services

Run these commands from:

text
C:\WORK\datalab-dataforge\docker

4.1 Start SQL Server
cmd
docker compose --env-file .env -f sqlserver/docker-compose.yml up -d


Check:

cmd
docker ps -a


Check logs:

cmd
docker logs --tail 100 sql-cdc-lab


Check port:

cmd
docker port sql-cdc-lab


Expected:

text
1433/tcp -> 0.0.0.0:1433

4.2 Start Polaris
cmd
docker compose --env-file .env -f polaris/docker-compose.yml up -d


Check:

cmd
docker ps -a


Check logs:

cmd
docker logs --tail 100 cdc-polaris


Check health:

cmd
curl http://localhost:8182/q/health


Expected:

json
{
  "status": "UP"
}

4.3 Start RustFS
cmd
docker compose --env-file .env -f rustFS/docker-compose.yml up -d


Check:

cmd
docker ps -a


Check logs:

cmd
docker logs --tail 100 cdc-rustfs


RustFS console:

text
http://localhost:9001


S3 API:

text
http://localhost:9000


Verify port mapping:

cmd
docker port cdc-rustfs

4.4 Start Spark
cmd
docker compose --env-file .env -f spark/docker-compose.yml up -d


Check:

cmd
docker ps -a


Check logs:

cmd
docker logs --tail 100 cdc-spark


Spark Web UI:

text
http://localhost:8080


Spark Application UI:

text
http://localhost:4040

5. Verify Docker containers

Run:

cmd
docker ps -a


Expected containers:

text
cdc-spark
cdc-polaris
cdc-rustfs
sql-cdc-lab


Check Docker networks:

cmd
docker network ls


Inspect the DataForge network:

cmd
docker network inspect dataforge-net


Expected network:

text
Name: dataforge-net
Driver: bridge
Subnet: 172.18.0.0/16


Check each container's network:

cmd
docker inspect cdc-spark --format "{{json .NetworkSettings.Networks}}"

cmd
docker inspect cdc-polaris --format "{{json .NetworkSettings.Networks}}"

cmd
docker inspect cdc-rustfs --format "{{json .NetworkSettings.Networks}}"

cmd
docker inspect sql-cdc-lab --format "{{json .NetworkSettings.Networks}}"


All four should be connected to dataforge-net.

6. Verify container-to-container connectivity
6.1 Spark to Polaris
cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-polaris/8181"


No error means the TCP connection succeeded.

6.2 Spark to RustFS
cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-rustfs/9000"

6.3 Polaris to RustFS
cmd
docker exec cdc-polaris bash -c "echo > /dev/tcp/cdc-rustfs/9000"

6.4 Test Polaris from Windows
cmd
curl -i http://localhost:8181/api/catalog/v1/config


Expected:

text
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer


This is expected because the request has no OAuth token.

6.5 Test Polaris health
cmd
curl http://localhost:8182/q/health


Expected:

json
{
  "status": "UP"
}

6.6 Test RustFS endpoint
cmd
curl -I http://localhost:9000


An HTTP response indicates that the endpoint is reachable. A 403 response can also occur because an unauthenticated S3 request is not authorized.

7. Verify Spark installation

Enter the Spark container:

cmd
docker exec -it cdc-spark bash


Check Java:

bash
java -version


Check Spark:

bash
/opt/spark/bin/spark-submit --version


Check Scala:

bash
ls /opt/spark/jars/scala-library-*


Expected:

text
scala-library-2.12.18.jar


Check Spark user:

bash
id


Expected:

text
uid=185(spark) gid=185(spark)


Check Ivy directory:

bash
ls -ld /tmp/ivy


The Spark user must be able to write to this directory.

8. Configure Apache Iceberg

The project uses:

text
Spark:   3.5.9
Scala:   2.12
Iceberg: 1.9.2


The corresponding Maven dependencies are:

text
org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.9.2

org.apache.iceberg:iceberg-aws-bundle:1.9.2


Check the Spark defaults:

cmd
docker exec cdc-spark cat /opt/spark/conf/spark-defaults.conf


Required configuration:

properties
spark.jars.packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.9.2,org.apache.iceberg:iceberg-aws-bundle:1.9.2

spark.jars.ivy /tmp/ivy

spark.sql.extensions org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions


The Ivy cache is important because the container's default home directory may not be writable.

Create the directory if needed:

cmd
docker exec -u 0 cdc-spark mkdir -p /tmp/ivy


Set permissions:

cmd
docker exec -u 0 cdc-spark chmod -R 777 /tmp/ivy


Restart Spark:

cmd
docker restart cdc-spark


Start Spark Shell:

cmd
docker exec -it cdc-spark /opt/spark/bin/spark-shell


Expected:

text
Welcome to
Spark version 3.5.9

Spark session available as 'spark'.

8.1 Verify Iceberg dependencies

During Spark Shell initialization, check for:

text
org.apache.iceberg#iceberg-spark-runtime-3.5_2.12;1.9.2

org.apache.iceberg#iceberg-aws-bundle;1.9.2


Check the JAR cache:

cmd
docker exec cdc-spark ls -lh /tmp/ivy/jars


Both Iceberg dependencies should be available.

Exit Spark Shell using:

text
:quit


Do not use exit or quit as Scala expressions.

9. Polaris architecture and API endpoints

Polaris exposes two important APIs.

Management API

Base URL:

text
http://cdc-polaris:8181/api/management/v1


Windows URL:

text
http://localhost:8181/api/management/v1


Used for:

Creating catalogs
Listing catalogs
Creating principals
Creating principal roles
Creating catalog roles
Granting catalog privileges
Iceberg REST Catalog API

Base URL:

text
http://cdc-polaris:8181/api/catalog/v1


Used for:

Catalog configuration
Namespace creation
Namespace discovery
Table creation
Table discovery
Iceberg metadata operations
Polaris health API
text
http://cdc-polaris:8182/q/health

OpenAPI endpoint
text
http://cdc-polaris:8181/q/openapi


The OpenAPI endpoint can be used to inspect the API operations exposed by the running Polaris version.

10. Generate a Polaris OAuth access token

Polaris requires OAuth2 bearer authentication.

The root principal uses:

text
Client ID: root
Client Secret: POLARIS_ROOT_CLIENT_SECRET


The grant type is:

text
client_credentials


The scope is:

text
PRINCIPAL_ROLE:ALL

10.1 Generate token from Windows CMD

First, navigate to the Docker directory:

cmd
cd C:\WORK\datalab-dataforge\docker


Load the secret from .env:

cmd
for /f "tokens=1,* delims==" %A in ('findstr "^POLARIS_ROOT_CLIENT_SECRET=" .env') do set "POLARIS_SECRET=%B"


Generate the token:

cmd
curl -s -X POST "http://localhost:8181/api/catalog/v1/oauth/tokens" -H "Content-Type: application/x-www-form-urlencoded" -d "grant_type=client_credentials&client_id=root&client_secret=%POLARIS_SECRET%&scope=PRINCIPAL_ROLE:ALL"


Expected response:

json
{
  "access_token": "<ACCESS_TOKEN>",
  "token_type": "bearer",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "expires_in": 3600
}


Never share the actual access token.

10.2 Generate token from inside Spark

Enter the container:

cmd
docker exec -it cdc-spark bash


Use:

bash
read -s -p "Polaris client secret: " SECRET
echo


Generate the token:

bash
TOKEN=$(curl -s -X POST \
  http://cdc-polaris:8181/api/catalog/v1/oauth/tokens \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=root" \
  --data-urlencode "client_secret=${SECRET}" \
  --data-urlencode "scope=PRINCIPAL_ROLE:ALL" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")


Remove the secret from the shell variable:

bash
unset SECRET


Validate token:

bash
test -n "$TOKEN" && echo "OAuth token obtained"


Expected:

text
OAuth token obtained


The token is valid for approximately one hour according to the returned expires_in value. Generate a new token when it expires.

11. Validate Polaris APIs

All the following commands run inside the Spark container after generating TOKEN.

11.1 Validate health API
bash
curl -s http://cdc-polaris:8182/q/health


Expected:

json
{
  "status": "UP"
}

11.2 Validate Iceberg catalog configuration endpoint
bash
curl -i \
  -H "Authorization: Bearer $TOKEN" \
  http://cdc-polaris:8181/api/catalog/v1/config


This request checks authentication and endpoint routing. The configuration endpoint may require a warehouse parameter in your Polaris version.

For the actual lakehouse catalog:

bash
curl -i \
  -H "Authorization: Bearer $TOKEN" \
  "http://cdc-polaris:8181/api/catalog/v1/config?warehouse=lakehouse"


Before creating the catalog, an error here can be expected.

11.3 Validate Management API
bash
curl -i \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  http://cdc-polaris:8181/api/management/v1/catalogs


Your previous result:

json
{
  "catalogs": []
}


means:

OAuth authentication succeeded.
The Management API is reachable.
No catalog has been registered yet.
11.4 Validate OpenAPI
bash
curl -s \
  http://cdc-polaris:8181/q/openapi \
  -o /tmp/polaris-openapi.json


List API paths:

bash
python3 -c "import json; d=json.load(open('/tmp/polaris-openapi.json')); print('\n'.join(d.get('paths',{})))"


This is useful when the API changes between Polaris versions.

12. Create the Iceberg catalog in Polaris

The target catalog name is:

text
lakehouse


Its default warehouse location is:

text
s3://lakehouse/warehouse


RustFS bucket:

text
lakehouse


Polaris storage endpoints:

text
External:
http://localhost:9000

Internal:
http://cdc-rustfs:9000

12.1 Create catalog JSON

Inside the Spark container:

bash
cat > /tmp/create-lakehouse.json <<'EOF'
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
EOF


Validate JSON:

bash
python3 -m json.tool /tmp/create-lakehouse.json

12.2 Create catalog using Management API
bash
curl -i -X POST \
  http://cdc-polaris:8181/api/management/v1/catalogs \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  -H "Content-Type: application/json" \
  --data-binary @/tmp/create-lakehouse.json


A successful creation should return an HTTP success status.

Storage configuration note: This JSON carries forward the S3 endpoint and location settings from the DataForge configuration you supplied. The running Polaris version and RustFS authentication mode must also support the chosen storage credentials and STS behavior. A successful catalog creation alone does not prove that Spark can write objects. If the API rejects the payload, inspect /q/openapi and the Polaris logs rather than guessing field names.

12.3 List catalogs
bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  http://cdc-polaris:8181/api/management/v1/catalogs \
  | python3 -m json.tool


Expected catalog:

json
{
  "catalogs": [
    {
      "name": "lakehouse"
    }
  ]
}


The actual response may include additional fields.

12.4 Check catalog configuration
bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  "http://cdc-polaris:8181/api/catalog/v1/config?warehouse=lakehouse" \
  | python3 -m json.tool


This verifies that the Iceberg REST catalog recognizes the warehouse.

13. RustFS storage validation

RustFS provides S3-compatible object storage.

Endpoints:

text
S3 API:  http://localhost:9000
Console: http://localhost:9001


Inside Docker:

text
http://cdc-rustfs:9000

13.1 Inspect RustFS environment

From Windows:

cmd
docker inspect cdc-rustfs --format "{{range .Config.Env}}{{println .}}{{end}}"


Confirm:

text
RUSTFS_ACCESS_KEY
RUSTFS_SECRET_KEY
RUSTFS_VOLUMES


Do not publish the values.

13.2 Check RustFS data directory
cmd
docker exec cdc-rustfs sh -c "ls -la /data"

13.3 Verify the lakehouse bucket

Open:

text
http://localhost:9001


Log in using the configured RustFS credentials.

Verify that the lakehouse bucket exists.

If it does not exist, create it through the RustFS console.

13.4 Check Spark-to-RustFS TCP connectivity
cmd
docker exec cdc-spark bash -c "echo > /dev/tcp/cdc-rustfs/9000"

13.5 Check Polaris-to-RustFS TCP connectivity
cmd
docker exec cdc-polaris bash -c "echo > /dev/tcp/cdc-rustfs/9000"


TCP connectivity is not equivalent to successful S3 authentication. The actual Iceberg write test in Section 16 is the final storage verification.

14. Configure Spark to use Polaris

Spark must use the Iceberg REST catalog implementation.

The required catalog properties are:

properties
spark.sql.catalog.polaris=org.apache.iceberg.spark.SparkCatalog

spark.sql.catalog.polaris.type=rest

spark.sql.catalog.polaris.uri=http://cdc-polaris:8181/api/catalog

spark.sql.catalog.polaris.warehouse=lakehouse

spark.sql.catalog.polaris.scope=PRINCIPAL_ROLE:ALL


Also configure the realm header:

properties
spark.sql.catalog.polaris.header.Polaris-Realm=POLARIS


For OAuth, configure the client credentials:

properties
spark.sql.catalog.polaris.credential=root:YOUR_POLARIS_SECRET


For local testing only, this uses the root principal. Replace it with a dedicated Spark principal before production.

Important: Do not put real secrets into a committed spark-defaults.conf. Pass them securely at launch time or use a secret-management mechanism.

15. Configure Spark to access RustFS

Spark needs an S3-compatible filesystem implementation.

The Iceberg AWS bundle already provides the AWS-related dependencies.

For static S3 credentials, the relevant Spark settings are:

properties
spark.sql.catalog.polaris.s3.endpoint=http://cdc-rustfs:9000

spark.sql.catalog.polaris.s3.path-style-access=true

spark.sql.catalog.polaris.s3.region=us-east-1

spark.sql.catalog.polaris.s3.access-key-id=YOUR_RUSTFS_ACCESS_KEY

spark.sql.catalog.polaris.s3.secret-access-key=YOUR_RUSTFS_SECRET_KEY


These settings describe the direct/static-credential approach. Use them only when the Polaris catalog is configured for the matching no-STS storage mode.

There are two supported integration approaches:

Approach A — STS credential vending

Polaris obtains temporary storage credentials from RustFS.
Polaris passes restricted credentials to Spark.
Spark uses the vended credentials.
Spark does not need permanent RustFS credentials.

Approach B — Static credentials

Spark authenticates directly to RustFS using S3 access keys.
The Polaris catalog must be configured for storage without credential vending.
Spark must not request vended credentials for that catalog.

Do not combine the two approaches without configuring the catalog accordingly.

For DataForge, first verify which mode your Polaris/RustFS configuration supports. The official Apache Polaris S3-compatible guide documents both modes.

16. End-to-end Iceberg test using Spark

This is the most important integration test.

The goal is to:

Authenticate with Polaris.
Connect to the lakehouse catalog.
Create an Iceberg namespace.
Create an Iceberg table.
Insert records.
Read records.
Verify files in RustFS.
16.1 Start Spark Shell with Polaris configuration

From Windows:

cmd
docker exec -it cdc-spark bash


Inside the container, request the secret:

bash
read -s -p "Polaris root secret: " SECRET
echo


Launch Spark Shell:

bash
/opt/spark/bin/spark-shell \
  --conf spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions \
  --conf spark.sql.catalog.polaris=org.apache.iceberg.spark.SparkCatalog \
  --conf spark.sql.catalog.polaris.type=rest \
  --conf spark.sql.catalog.polaris.uri=http://cdc-polaris:8181/api/catalog \
  --conf spark.sql.catalog.polaris.warehouse=lakehouse \
  --conf spark.sql.catalog.polaris.scope=PRINCIPAL_ROLE:ALL \
  --conf spark.sql.catalog.polaris.header.Polaris-Realm=POLARIS \
  --conf spark.sql.catalog.polaris.credential="root:${SECRET}" \
  --conf spark.sql.catalog.polaris.token-refresh-enabled=false


Unset the secret after Spark Shell has started:

bash
unset SECRET


This command is the basic REST catalog connection test. If your catalog uses STS, configure the vended-credentials header as documented by Polaris. If it uses static credentials, pass the matching RustFS S3 properties as additional --conf arguments.

16.2 Verify Spark SQL

Inside Spark Shell:

scala
spark.version


Expected:

text
3.5.9


Check the Iceberg extension:

scala
spark.conf.get("spark.sql.extensions")


Expected:

text
org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions

16.3 List catalogs
scala
spark.sql("SHOW CATALOGS").show(false)


Expected:

text
polaris
spark_catalog

16.4 Select Polaris
scala
spark.sql("USE polaris")

16.5 Create namespace
scala
spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse_test")


List namespaces:

scala
spark.sql("SHOW NAMESPACES IN polaris").show(false)

16.6 Create Iceberg table
scala
spark.sql("""
CREATE TABLE IF NOT EXISTS polaris.lakehouse_test.customer_events (
    event_id BIGINT,
    customer_name STRING,
    event_type STRING,
    event_timestamp TIMESTAMP
)
USING iceberg
""")

16.7 Insert test data
scala
spark.sql("""
INSERT INTO polaris.lakehouse_test.customer_events
VALUES
(1, 'Alice', 'INSERT', current_timestamp()),
(2, 'Bob', 'INSERT', current_timestamp()),
(3, 'Charlie', 'UPDATE', current_timestamp())
""")

16.8 Read the table
scala
spark.sql("""
SELECT *
FROM polaris.lakehouse_test.customer_events
""").show(false)


Expected:

text
+--------+-------------+----------+-------------------+
|event_id|customer_name|event_type|event_timestamp    |
+--------+-------------+----------+-------------------+
|1       |Alice        |INSERT    |...                |
|2       |Bob          |INSERT    |...                |
|3       |Charlie      |UPDATE    |...                |
+--------+-------------+----------+-------------------+

16.9 Validate table metadata
scala
spark.sql("""
DESCRIBE EXTENDED polaris.lakehouse_test.customer_events
""").show(100, false)

16.10 Validate Iceberg snapshots
scala
spark.sql("""
SELECT *
FROM polaris.lakehouse_test.customer_events.snapshots
""").show(false)


A successful insert should produce an Iceberg snapshot.

16.11 Validate Iceberg files

Open RustFS:

text
http://localhost:9001


Navigate to:

text
lakehouse/
    warehouse/
        lakehouse_test/
            customer_events/
                data/
                metadata/


The exact folder hierarchy depends on the catalog's configured base location.

Look for:

text
metadata/
    v1.metadata.json
    version-hint.text
    snap-....avro

data/
    *.parquet


The exact filenames and metadata version depend on the commits.

Success condition: The table can be queried through Spark, and the corresponding Iceberg metadata and Parquet objects are present in RustFS.

17. Validate Polaris APIs after creating the table

Generate a fresh token if necessary.

List catalogs:

bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  -H "Polaris-Realm: POLARIS" \
  http://cdc-polaris:8181/api/management/v1/catalogs


Get catalog configuration:

bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  "http://cdc-polaris:8181/api/catalog/v1/config?warehouse=lakehouse"


List namespaces:

bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  http://cdc-polaris:8181/api/catalog/v1/lakehouse/namespaces


List tables in the namespace:

bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  http://cdc-polaris:8181/api/catalog/v1/lakehouse/namespaces/lakehouse_test/tables


These calls validate the Iceberg REST API, not just the management API.

18. SQL Server connectivity test from Python

Python will act as the CDC ingestion layer between SQL Server and Spark.

Check the SQL Server container:

cmd
docker logs --tail 100 sql-cdc-lab


Check its port:

cmd
docker port sql-cdc-lab


Install the Python SQL Server driver in the Python environment:

cmd
pip install pyodbc


Install Microsoft ODBC Driver 18 for SQL Server on the machine running Python if it is not already installed.

Example connectivity test:

python
import pyodbc
import os

connection_string = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost,1433;"
    "DATABASE=master;"
    f"UID=sa;"
    f"PWD={os.environ['MSSQL_SA_PASSWORD']};"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

connection = pyodbc.connect(connection_string)

cursor = connection.cursor()

cursor.execute("SELECT @@VERSION")

print(cursor.fetchone()[0])

connection.close()


Run:

cmd
python test_sqlserver.py


Expected: SQL Server version information.

If Python runs inside Docker on dataforge-net, use:

text
SERVER=sql-cdc-lab,1433


instead of localhost.

19. Docker troubleshooting commands
List containers
cmd
docker ps -a

Inspect Spark logs
cmd
docker logs -f cdc-spark

Inspect Polaris logs
cmd
docker logs -f cdc-polaris

Inspect RustFS logs
cmd
docker logs -f cdc-rustfs

Inspect SQL Server logs
cmd
docker logs -f sql-cdc-lab

Restart Spark
cmd
docker restart cdc-spark

Restart Polaris
cmd
docker restart cdc-polaris

Restart RustFS
cmd
docker restart cdc-rustfs

Check Compose projects
cmd
docker compose ls

Check container resource usage
cmd
docker stats

Inspect network
cmd
docker network inspect dataforge-net

Check Spark Ivy cache
cmd
docker exec cdc-spark ls -lh /tmp/ivy/jars

20. Common problems and solutions
Error	Likely reason	Solution
empty compose file	Wrong directory or empty Compose file	Check the correct -f path
Docker Compose displays usage	Missing command such as up -d	Add up -d
401 Unauthorized	Missing or invalid OAuth token	Generate a fresh token
405 Method Not Allowed	Incorrect HTTP method	Use POST for token generation
unauthorized_client	Incorrect client credentials	Check client ID and secret
catalogs: []	No catalog registered	Create the catalog
Could not resolve host	Running curl on Windows using a Docker hostname	Use localhost on Windows
/nonexistent/.ivy2/cache	Invalid Ivy cache directory	Set spark.jars.ivy /tmp/ivy
FileNotFoundException in Ivy	Cache directory not writable	Fix directory permissions
Spark cannot load Iceberg classes	Incorrect Maven dependency or version	Verify Spark, Scala and Iceberg compatibility
RustFS connection refused	Container or port unavailable	Inspect RustFS logs and network
S3 Access Denied	Incorrect credentials or permissions	Verify RustFS credentials and bucket access
Catalog creation fails	Invalid storage configuration	Inspect Polaris OpenAPI and logs
Iceberg table creation fails	Catalog authorization or storage issue	Check principal grants and storage mode

21. Final architecture milestone

The final integration test should demonstrate:

text
SQL SERVER
    |
    | Transaction changes
    v
PYTHON CDC
    |
    | Incremental records
    v
APACHE SPARK 3.5.9
    |
    | Iceberg operations
    v
APACHE POLARIS
    |
    | REST catalog
    v
RUSTFS
    |
    | Parquet + Metadata
    v
ICEBERG LAKEHOUSE


Definition of Done:

A record inserted or updated in SQL Server is captured by Python, processed by Spark, committed to an Iceberg table through Polaris, and physically persisted in RustFS.

23. Official documentation
Apache Polaris REST API: https://polaris.apache.org/guides/rest-api/
Apache Polaris S3-compatible storage: https://polaris.apache.org/guides/s3-compatible/
Apache Polaris Spark integration: https://polaris.apache.org/in-dev/unreleased/getting-started/using-polaris/
Apache Iceberg documentation: https://iceberg.apache.org/docs/latest/
Apache Spark documentation: https://spark.apache.org/docs/3.5.9/
RustFS documentation: https://docs.rustfs.com/
Docker Compose documentation: https://docs.docker.com/compose/

End of DataForge Infrastructure and Iceberg Integration Guide.