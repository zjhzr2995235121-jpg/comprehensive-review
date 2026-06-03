"""
数据库重置脚本
危险：会删除所有数据！仅用于开发环境的 schema 升级。
"""
from app.db.session import connect_db, run_schema_sql
from app.seed import seed_data


DROP_SQL = """
DROP TABLE IF EXISTS submission_reviews CASCADE;
DROP TABLE IF EXISTS score_submissions CASCADE;
DROP TABLE IF EXISTS student_gpa_records CASCADE;
DROP TABLE IF EXISTS score_categories CASCADE;
DROP TABLE IF EXISTS evaluation_sub_modules CASCADE;
DROP TABLE IF EXISTS evaluation_modules CASCADE;
DROP TABLE IF EXISTS evaluation_terms CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TYPE IF EXISTS userrole CASCADE;
DROP TYPE IF EXISTS submissionstatus CASCADE;
DROP TYPE IF EXISTS reviewaction CASCADE;
DROP TYPE IF EXISTS awardlevel CASCADE;
"""


def run() -> None:
    conn = connect_db()
    try:
        print("[1/3] Dropping old tables...")
        with conn.cursor() as cur:
            cur.execute(DROP_SQL)
        conn.commit()
        print("      OK")

        print("[2/3] Creating new schema...")
        run_schema_sql(conn)
        print("      OK")

        print("[3/3] Seeding data...")
        seed_data(conn)
        print("      OK")

        print("\n========================================")
        print("Database reset successfully!")
        print("  Admin:    admin / admin123")
        print("  Student1: 20250001 / student123")
        print("  Student2: 20250002 / student123")
        print("  Student3: 20250003 / student123")
        print("========================================")
    except Exception as e:
        conn.rollback()
        print(f"\nERROR: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run()
