
import pandas as pd

from connection import get_connection


def read_cdc():

    query = """
        SELECT *
        FROM cdc.dbo_Employees_CT
        ORDER BY
            __$start_lsn,
            __$seqval,
            __$command_id;
    """

    with get_connection() as conn:
        df = pd.read_sql_query(query, conn)

    # Convert binary CDC metadata to hexadecimal
    binary_columns = [
        "__$start_lsn",
        "__$end_lsn",
        "__$seqval",
        "__$update_mask"
    ]

    print(df)
    for col in binary_columns:
        if col in df.columns:
            df[col] = df[col].apply(
                lambda x: x.hex() if isinstance(x, bytes) else x
            )

    print("\nCDC Records:")
    print(df.to_string(index=False))

    return df


if __name__ == "__main__":
    read_cdc()
