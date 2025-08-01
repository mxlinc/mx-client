import os
import pandas as pd
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = "postgresql://mx_app_db_user:FOZlAImnRPMHt0quUqbxF2t18DWVoYVJ@dpg-d23besu3jp1c739oerj0-a.oregon-postgres.render.com/mx_app_db"

def upload_users(file_path, table_name="prod.user_table"):
    file_path = os.path.abspath(file_path)
    df = pd.read_excel(file_path) if file_path.lower().endswith(".xlsx") else pd.read_csv(file_path)
    df = df.where(pd.notnull(df), None)


    # Normalize column names to match DB (lowercase, underscores)
    df.rename(columns=lambda x: x.lower().replace(" ", "_"), inplace=True)

    # Ensure all expected columns are present (excluding id)
    expected = ["username", "is_active", "password_hash", "user_role", "full_name", "student_level", "hint"]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in Excel: {missing}")

    # Prepare dynamic insert/update (upsert) SQL
    col_list = ", ".join(expected)
    val_list = ", ".join([f"%({c})s" for c in expected])
    update_list = ", ".join([f"{c}=EXCLUDED.{c}" for c in expected if c != "username"])

    insert_sql = f"""
    INSERT INTO {table_name} ({col_list})
    VALUES ({val_list})
    ON CONFLICT (username) DO UPDATE SET {update_list}
    RETURNING (xmax = 0) AS inserted, username;
    """

    # Upload data
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for rec in df[expected].to_dict(orient="records"):
                cur.execute(insert_sql, rec)
                r = cur.fetchone()
                print(f"{'New' if r['inserted'] else 'Update'} -> {r['username']}")
        conn.commit()

# ✅ Usage
upload_users(r"C:\OneDrive--MEInc\OneDrive\VScode\mx-client\data\user_table.xlsx")
