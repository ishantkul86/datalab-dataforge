
import json
import hashlib
import os

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal

from connection import get_connection

from checkpoint import (
    initialize_checkpoint,
    get_last_processed_lsn,
    update_checkpoint
)


# =====================================
# CONFIGURATION
# =====================================

TABLE_NAME = "dbo.Employees"
CAPTURE_INSTANCE = "dbo_Employees"

BASE_DIR = Path(__file__).resolve().parents[2]

STAGING_DIR = BASE_DIR / "data" / "cdc_staging"

STAGING_DIR.mkdir(parents=True, exist_ok=True)


# =====================================
# DATA CONVERSION
# =====================================

def convert_value(value):

    if isinstance(value, bytes):
        return value.hex()

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    return value


# =====================================
# CDC BOUNDARIES
# =====================================

def get_lsn_boundaries(conn):

    cursor = conn.cursor()

    cursor.execute(
        "SELECT sys.fn_cdc_get_min_lsn(?)",
        CAPTURE_INSTANCE
    )
    min_lsn = cursor.fetchone()[0]

    cursor.execute(
        "SELECT sys.fn_cdc_get_max_lsn()"
    )
    max_lsn = cursor.fetchone()[0]

    return min_lsn, max_lsn


def increment_lsn(conn, lsn):

    cursor = conn.cursor()

    cursor.execute(
        "SELECT sys.fn_cdc_increment_lsn(?)",
        lsn
    )

    return cursor.fetchone()[0]


# =====================================
# CDC EXTRACTION
# =====================================


def extract_cdc(conn, from_lsn, to_lsn):

    query = """
        SELECT *
        FROM cdc.fn_cdc_get_all_changes_dbo_Employees(
            ?, ?, 'all'
        )
        ORDER BY
            __$start_lsn,
            __$seqval;
    """

    cursor = conn.cursor()

    cursor.execute(query, from_lsn, to_lsn)

    columns = [
        column[0] for column in cursor.description
    ]

    rows = []

    while True:

        batch = cursor.fetchmany(1000)

        if not batch:
            break

        for row in batch:

            rows.append({
                column: convert_value(value)
                for column, value in zip(columns, row)
            })

    return rows


# =====================================
# BATCH PERSISTENCE
# =====================================

def persist_batch(rows, from_lsn, to_lsn):

    batch_id = hashlib.sha256(
        f"{from_lsn.hex()}:{to_lsn.hex()}".encode()
    ).hexdigest()[:20]

    final_file = STAGING_DIR / f"{batch_id}.jsonl"
    temp_file = final_file.with_suffix(".tmp")

    if final_file.exists():

        print("Existing batch:", final_file)

        return batch_id

    with open(temp_file, "w", encoding="utf-8") as file:

        for row in rows:
            file.write(json.dumps(row) + "\n")

        file.flush()
        os.fsync(file.fileno())

    os.replace(temp_file, final_file)

    print("Batch saved:", final_file)

    return batch_id


# =====================================
# MAIN PIPELINE
# =====================================

def run_pipeline():

    print("=" * 55)
    print("DATALAB DATAFORGE - SQL SERVER CDC")
    print("=" * 55)

    initialize_checkpoint(
        TABLE_NAME,
        CAPTURE_INSTANCE
    )

    last_lsn_hex = get_last_processed_lsn(TABLE_NAME)

    with get_connection() as conn:

        min_lsn, max_lsn = get_lsn_boundaries(conn)

        if min_lsn is None or max_lsn is None:
            raise RuntimeError("CDC LSN boundaries unavailable.")

        if last_lsn_hex:

            last_lsn = bytes.fromhex(last_lsn_hex)

            if last_lsn < min_lsn:
                raise RuntimeError(
                    "Checkpoint expired from CDC retention."
                )

            from_lsn = increment_lsn(conn, last_lsn)

        else:

            from_lsn = min_lsn

        if from_lsn > max_lsn:

            print("No new CDC records.")
            return

        to_lsn = max_lsn

        print("From LSN:", from_lsn.hex())
        print("To LSN:", to_lsn.hex())

        rows = extract_cdc(
            conn,
            from_lsn,
            to_lsn
        )

        print("Extracted records:", len(rows))

        batch_id = persist_batch(
            rows,
            from_lsn,
            to_lsn
        )

    update_checkpoint(
        TABLE_NAME,
        to_lsn.hex(),
        batch_id
    )

    print("\nCDC INGESTION COMPLETED SUCCESSFULLY")


if __name__ == "__main__":

    try:
        run_pipeline()

    except Exception as error:

        print("\nCDC INGESTION FAILED:", str(error))
        raise
