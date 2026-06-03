from app.db.session import connect_db, ensure_schema
from app.seed import seed_data


def run():
    conn = connect_db()
    try:
        ensure_schema(conn)
        seed_data(conn)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("Database initialized with seed data.")


if __name__ == "__main__":
    run()
