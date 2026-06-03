"""验证学分绩对加权总分的影响"""
import requests

BASE = "http://127.0.0.1:8000"


def main():
    # 管理员登录
    r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "admin123"})
    admin_token = r.json()["access_token"]
    hdr = {"Authorization": f"Bearer {admin_token}"}

    terms = requests.get(f"{BASE}/admin/terms", headers=hdr).json()
    print("All terms:")
    for t in terms:
        print(f"  id={t['id']}, name={t['display_name']}")

    # 找学期 2025-2026-1（已注入 GPA）
    term_1 = [t for t in terms if t["display_name"] == "2025-2026-1"][0]
    print(f"\nLeaderboard for {term_1['display_name']} (Zhang San has GPA=87.5):")
    lb = requests.get(f"{BASE}/stats/term/{term_1['id']}/leaderboard", headers=hdr).json()
    for r in lb:
        total_calc = (
            r["moral_score"] * 0.10
            + r["academic_score"] * 0.70
            + r["physical_score"] * 0.05
            + r["ability_score"] * 0.15
        )
        print(
            f"  {r['student_no']} moral={r['moral_score']:.1f} "
            f"academic={r['academic_score']:.1f} "
            f"physical={r['physical_score']:.1f} "
            f"ability={r['ability_score']:.1f} "
            f"=> TOTAL={r['total_score']:.2f}  (calc={total_calc:.2f})"
        )


if __name__ == "__main__":
    main()
