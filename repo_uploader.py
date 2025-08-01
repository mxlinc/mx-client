import os
import pandas as pd
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = "postgresql://mx_app_db_user:FOZlAImnRPMHt0quUqbxF2t18DWVoYVJ@dpg-d23besu3jp1c739oerj0-a.oregon-postgres.render.com/mx_app_db"

def upload_repo(file_path, table_name="prod.repo"):
    file_path = os.path.abspath(file_path)
    df = pd.read_excel(file_path)

    # ✅ Normalize column names to match DB schema
    df.rename(columns=lambda x: x.strip().lower().replace(" ", "_"), inplace=True)

    # ✅ Expected columns based on new schema
    expected_cols = [
        "work_id",
        "work_title",
        "work_level",
        "work_name",
        "work_filename",
        "work_link"
    ]

    # ✅ Keep only columns that exist in schema
    df = df[[c for c in expected_cols if c in df.columns]]

    # ✅ Ensure required column work_id exists
    if "work_id" not in df.columns:
        raise ValueError("Missing required column: work_id")

    # ✅ Replace NaN with None for DB compatibility
    df = df.where(pd.notnull(df), None)

    # ✅ Build UPSERT query (work_id is PK)
    col_list = ", ".join(df.columns)
    val_list = ", ".join([f"%({c})s" for c in df.columns])
    update_list = ", ".join([f"{c}=EXCLUDED.{c}" for c in df.columns if c != "work_id"])

    insert_sql = f"""
    INSERT INTO {table_name} ({col_list})
    VALUES ({val_list})
    ON CONFLICT (work_id) DO UPDATE SET {update_list}
    RETURNING (xmax = 0) AS inserted, work_id;
    """

    # ✅ Insert/Update
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for rec in df.to_dict(orient="records"):
                cur.execute(insert_sql, rec)
                r = cur.fetchone()
                print(f"{'New' if r['inserted'] else 'Update'} -> {r['work_id']}")
        conn.commit()

# ✅ Usage
if __name__ == "__main__":
    upload_repo(r"C:\OneDrive--MEInc\OneDrive\VScode\mx-client\data\repo.xlsx")
