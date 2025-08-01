import os
import pandas as pd
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = "postgresql://mx_app_db_user:FOZlAImnRPMHt0quUqbxF2t18DWVoYVJ@dpg-d23besu3jp1c739oerj0-a.oregon-postgres.render.com/mx_app_db"

def user_work_map_uploader(file_path, table_name="prod.user_work_map"):
    file_path = os.path.abspath(file_path)
    df = pd.read_excel(file_path) if file_path.lower().endswith(".xlsx") else pd.read_csv(file_path)

    # Normalize column names
    df.rename(columns=lambda x: x.lower().strip(), inplace=True)

    # Expected columns
    expected = ["username", "repo_id"]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Replace pandas NaN with None (SQL NULL)
    df = df.where(pd.notnull(df), None)

    # Build UPSERT SQL
    col_list = ", ".join(expected)
    val_list = ", ".join([f"%({c})s" for c in expected])
    update_list = ", ".join([f"{c}=EXCLUDED.{c}" for c in expected])  # redundant, but safe

    insert_sql = f"""
    INSERT INTO {table_name} ({col_list})
    VALUES ({val_list})
    ON CONFLICT (username, repo_id) DO NOTHING
    RETURNING (xmax = 0) AS inserted, username, repo_id;
    """

    # Upload data
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for rec in df[expected].to_dict(orient="records"):
                cur.execute(insert_sql, rec)
                r = cur.fetchone()
                if r:  # Only returns row for newly inserted ones
                    print(f"New -> {r['username']} | {r['repo_id']}")
                else:
                    print(f"Exists -> {rec['username']} | {rec['repo_id']}")
        conn.commit()

# ✅ Usage
user_work_map_uploader(r"C:\OneDrive--MEInc\OneDrive\VScode\mx-client\user_work_map.xlsx")
