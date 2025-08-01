import os
import pandas as pd
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = "postgresql://mx_app_db_user:FOZlAImnRPMHt0quUqbxF2t18DWVoYVJ@dpg-d23besu3jp1c739oerj0-a.oregon-postgres.render.com/mx_app_db"

def upload_packages(file_path, table_name="prod.mx_packages"):
    file_path = os.path.abspath(file_path)
    df = pd.read_excel(file_path)

    # ✅ Normalize column names
    df.rename(columns=lambda x: x.strip().lower().replace(" ", "_"), inplace=True)

    # ✅ Required columns
    required = ["pack_id", "pack_desc", "work_id", "work_rank"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in Excel: {missing}")

    # ✅ Convert types
    df["pack_id"] = pd.to_numeric(df["pack_id"], errors="raise")
    df["work_rank"] = pd.to_numeric(df["work_rank"], errors="coerce")
    df = df.sort_values(["pack_id", "work_rank"], na_position="last")

    # ✅ Check for pack_id with multiple pack_desc values
    desc_check = df.groupby("pack_id")["pack_desc"].nunique()
    conflicts = desc_check[desc_check > 1]
    if not conflicts.empty:
        for pid in conflicts.index:
            descs = df.loc[df["pack_id"] == pid, "pack_desc"].unique()
            print(f"❌ ERROR: pack_id {pid} has multiple pack_desc values: {list(descs)}")
        raise ValueError("Data validation failed: Some pack_id have inconsistent pack_desc")

    # ✅ Group to build pack_contents
    grouped = (
        df.groupby(["pack_id", "pack_desc"])["work_id"]
        .apply(lambda x: "|".join(str(i) for i in x if pd.notna(i)))
        .reset_index(name="pack_contents")
        .drop_duplicates(subset=["pack_id"])  # ensure unique
    )

    # ✅ UPSERT SQL
    cols = ["pack_id", "pack_desc", "pack_contents"]
    col_list = ", ".join(cols)
    val_list = ", ".join([f"%({c})s" for c in cols])
    update_list = ", ".join([f"{c}=EXCLUDED.{c}" for c in cols if c != "pack_id"])

    insert_sql = f"""
    INSERT INTO {table_name} ({col_list})
    VALUES ({val_list})
    ON CONFLICT (pack_id) DO UPDATE SET {update_list}
    RETURNING (xmax = 0) AS inserted, pack_id;
    """

    # ✅ Insert/Update
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for rec in grouped.to_dict(orient="records"):
                cur.execute(insert_sql, rec)
                r = cur.fetchone()
                print(f"{'New' if r['inserted'] else 'Update'} -> {r['pack_id']}")
        conn.commit()

# ✅ Usage
if __name__ == "__main__":
    upload_packages(r"C:\OneDrive--MEInc\OneDrive\VScode\mx-client\data\repo.xlsx")
