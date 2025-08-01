import os
import pandas as pd
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = "postgresql://mx_app_db_user:FOZlAImnRPMHt0quUqbxF2t18DWVoYVJ@dpg-d23besu3jp1c739oerj0-a.oregon-postgres.render.com/mx_app_db"

def user_works_uploader(file_path, table_name="prod.user_works"):
    file_path = os.path.abspath(file_path)
    user_packs = pd.read_excel(file_path)

    # ✅ Validate Excel columns
    required = ["username", "pack_id"]
    if not all(col in user_packs.columns for col in required):
        raise ValueError("Excel must have columns: username, pack_id")

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for _, row in user_packs.iterrows():
                username = row["username"]
                pack_id = int(row["pack_id"])

                # ✅ Fetch works for the given pack_id
                cur.execute("""
                    SELECT 
                        m.pack_id,
                        m.pack_desc,
                        r.work_id,
                        r.work_level,
                        r.work_name,
                        r.work_link,
                        ROW_NUMBER() OVER () AS work_rank
                    FROM prod.repo r
                    JOIN (
                        SELECT pack_id, pack_desc, unnest(string_to_array(pack_contents, '|')) AS work_id
                        FROM prod.mx_packages
                        WHERE pack_id = %s
                    ) m ON r.work_id = m.work_id;
                """, (pack_id,))
                works = cur.fetchall()

                # ✅ Insert SQL matching new schema
                insert_sql = f"""
                INSERT INTO {table_name} (
                    username, pack_id, work_id,
                    work_level, work_name, work_link,
                    work_rank, pack_desc,
                    submitted_at, work_score, incorrect, work_views, work_status, last_updated
                ) VALUES (
                    %(username)s, %(pack_id)s, %(work_id)s,
                    %(work_level)s, %(work_name)s, %(work_link)s,
                    %(work_rank)s, %(pack_desc)s,
                    NULL, NULL, NULL, NULL, 'future', CURRENT_TIMESTAMP
                )
                ON CONFLICT (username, pack_id, work_id) DO NOTHING;
                """

                # ✅ Insert all works for the user/pack
                for w in works:
                    rec = dict(w)
                    rec.update({
                        "username": username,
                        "submitted_at": None,
                        "work_score": None,
                        "incorrect": None,
                        "work_views": None,
                        "work_status": "future",
                        "last_updated": None
                    })
                    cur.execute(insert_sql, rec)

                print(f"✅ Inserted works for user={username}, pack_id={pack_id}")

            conn.commit()

# ✅ Usage
if __name__ == "__main__":
    user_works_uploader(r"C:\OneDrive--MEInc\OneDrive\VScode\mx-client\data\user_pack_map.xlsx")

