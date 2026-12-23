import os
import pyodbc
from dotenv import load_dotenv

load_dotenv("docker/.env")

def get_connection():

    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={os.getenv('SQLSERVER_HOST', 'localhost,1433')};"
        f"DATABASE={os.getenv('SQLSERVER_DATABASE', 'CDCTestDB')};"
        f"UID={os.getenv('SQLSERVER_USER', 'sa')};"
        f"PWD={os.environ['SQLSERVER_PASSWORD']};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )

    return pyodbc.connect(connection_string)


if __name__ == "__main__":
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION, DB_NAME()")
        print(cursor.fetchone())
        print("SQL Server connection successful!")