
import json
from pathlib import Path
from datetime import datetime, timezone

CHECKPOINT_FILE = (
    Path(__file__).resolve().parents[2]
    / "config"
    / "checkpoints"
    / "checkpoint.json"
)


def load_checkpoint():
    with open(CHECKPOINT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def get_last_processed_lsn(table_name):
    checkpoint = load_checkpoint()

    return checkpoint["tables"][table_name]["last_processed_lsn"]


def update_checkpoint(table_name, lsn, batch_id=None):
    checkpoint = load_checkpoint()

    checkpoint["tables"][table_name]["last_processed_lsn"] = lsn
    checkpoint["tables"][table_name]["last_batch_id"] = batch_id
    checkpoint["tables"][table_name]["last_updated_at"] = (
        datetime.now(timezone.utc).isoformat()
    )
    checkpoint["tables"][table_name]["status"] = "SUCCESS"

    temp_file = CHECKPOINT_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(checkpoint, file, indent=4)

    temp_file.replace(CHECKPOINT_FILE)

    print(f"Checkpoint updated: {table_name} -> {lsn}")


if __name__ == "__main__":
    table = "dbo.Employees"

    print("Current checkpoint:")
    print(get_last_processed_lsn(table))
