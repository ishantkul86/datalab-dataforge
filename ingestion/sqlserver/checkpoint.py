
import json
import os

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parents[2]

CHECKPOINT_FILE = (
    BASE_DIR
    / "config"
    / "checkpoints"
    / "checkpoint.json"
)


def initialize_checkpoint(table_name, capture_instance):

    CHECKPOINT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not CHECKPOINT_FILE.exists():

        checkpoint = {"tables": {}}

        checkpoint["tables"][table_name] = {
            "capture_instance": capture_instance,
            "last_processed_lsn": None,
            "last_batch_id": None,
            "last_updated_at": None,
            "status": "INITIALIZED"
        }

        save_checkpoint(checkpoint)

        print("Checkpoint automatically created.")


def load_checkpoint():

    if not CHECKPOINT_FILE.exists():
        raise FileNotFoundError(
            "Checkpoint has not been initialized."
        )

    with open(
        CHECKPOINT_FILE,
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def save_checkpoint(checkpoint):

    CHECKPOINT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = CHECKPOINT_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:

        json.dump(checkpoint, file, indent=4)

        file.flush()
        os.fsync(file.fileno())

    os.replace(temp_file, CHECKPOINT_FILE)


def get_last_processed_lsn(table_name):

    checkpoint = load_checkpoint()

    return checkpoint["tables"][table_name]["last_processed_lsn"]


def update_checkpoint(table_name, lsn, batch_id):

    checkpoint = load_checkpoint()

    table = checkpoint["tables"][table_name]

    table["last_processed_lsn"] = lsn
    table["last_batch_id"] = batch_id
    table["last_updated_at"] = (
        datetime.now(timezone.utc).isoformat()
    )
    table["status"] = "SUCCESS"

    save_checkpoint(checkpoint)

    print(f"Checkpoint updated: {table_name} -> {lsn}")
