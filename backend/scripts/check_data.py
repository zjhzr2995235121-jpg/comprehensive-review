"""快速验证种子数据是否注入成功"""
from psycopg2.extras import RealDictCursor

from app.db.session import connect_db


def main():
    conn = connect_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            print("\n=== Modules ===")
            cur.execute("SELECT code, name, weight, base_score FROM evaluation_modules ORDER BY display_order")
            for r in cur.fetchall():
                print(f"  {r['name']:8s} weight={r['weight']:.2f}  base={r['base_score']:.0f}")

            print("\n=== Sub-modules ===")
            cur.execute("""
                SELECT m.code AS m_code, sm.name FROM evaluation_sub_modules sm
                JOIN evaluation_modules m ON m.id = sm.module_id
                ORDER BY m.display_order, sm.display_order
            """)
            for r in cur.fetchall():
                print(f"  [{r['m_code']:8s}] {r['name']}")

            print("\n=== Categories count by module ===")
            cur.execute("""
                SELECT m.name AS module, COUNT(*) AS cnt
                FROM score_categories c JOIN evaluation_modules m ON m.id = c.module_id
                GROUP BY m.name ORDER BY MIN(m.display_order)
            """)
            for r in cur.fetchall():
                print(f"  {r['module']:8s} {r['cnt']:3d} items")

            cur.execute("SELECT COUNT(*) AS total FROM score_categories")
            print(f"  TOTAL    {cur.fetchone()['total']:3d} items")

            print("\n=== Users ===")
            cur.execute("SELECT username, full_name, role FROM users ORDER BY id")
            for r in cur.fetchall():
                print(f"  {r['username']:12s} {r['full_name']} ({r['role']})")

            print("\n=== Sample GPA ===")
            cur.execute("""
                SELECT u.full_name, t.display_name, g.gpa
                FROM student_gpa_records g
                JOIN users u ON u.id = g.student_id
                JOIN evaluation_terms t ON t.id = g.term_id
            """)
            for r in cur.fetchall():
                print(f"  {r['full_name']} @ {r['display_name']}: GPA={r['gpa']}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
