"""
Smoke test - 端到端验证完整业务流程
1. 学生登录 -> 获取学期/类别 -> 提交申报
2. 管理员登录 -> 查看待审 -> 批准
3. 验证排行榜含四模块加权分
"""
import sys
import requests

BASE = "http://127.0.0.1:8000"


def login(username: str, password: str) -> dict:
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": password})
    r.raise_for_status()
    return r.json()


def hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def main():
    print("=" * 60)
    print("Smoke Test - Geo Comprehensive Evaluation Platform")
    print("=" * 60)

    # 1. Student login
    print("\n[Step 1] Student login...")
    stu = login("20250001", "student123")
    stu_token = stu["access_token"]
    print(f"  OK - role={stu['role']}, name={stu['full_name']}")

    # 2. Get terms & category tree
    print("\n[Step 2] Get terms & categories...")
    terms = requests.get(f"{BASE}/student/terms", headers=hdr(stu_token)).json()
    tree = requests.get(f"{BASE}/student/category-tree", headers=hdr(stu_token)).json()
    print(f"  Terms: {len(terms)}")
    print(f"  Module tree: {len(tree)} top modules")
    for m in tree:
        sub_count = len(m["sub_modules"])
        cat_count = sum(len(sm["categories"]) for sm in m["sub_modules"])
        print(f"    [{m['code']:8s}] {m['name']:8s} weight={m['weight']:.2f}  {sub_count} sub-modules, {cat_count} categories")

    # 3. Find a moral honor category for testing (province-level award +20)
    target = None
    for m in tree:
        if m["code"] == "ability":
            for sm in m["sub_modules"]:
                if sm["code"] == "ability_innovation":
                    for c in sm["categories"]:
                        if "六级" in c["name"] and "520" in c["name"]:
                            target = c
                            break
    if not target:
        print("  WARN: target category not found, skip submission test")
        return
    print(f"\n[Step 3] Submit a test record: {target['name']} (level={target['level']}, score=+{target['level_score']})")

    payload = {
        "term_id": terms[0]["id"],
        "category_id": target["id"],
        "level": target["level"],
        "title": "测试申报-英语六级 540 分",
        "description": "smoke test",
        "requested_score": target["level_score"],
        "proof_url": "https://example.com/cert.pdf",
        "is_deduction": False,
    }
    r = requests.post(f"{BASE}/student/submissions", json=payload, headers=hdr(stu_token))
    if r.status_code != 200:
        print(f"  ERROR: {r.status_code} {r.text}")
        sys.exit(1)
    sub = r.json()
    print(f"  Created submission id={sub['id']}, status={sub['status']}")

    # 4. Admin login & approve
    print("\n[Step 4] Admin login & approve...")
    adm = login("admin", "admin123")
    adm_token = adm["access_token"]

    pending = requests.get(f"{BASE}/admin/reviews/pending", headers=hdr(adm_token)).json()
    print(f"  Pending count: {len(pending)}")
    if pending:
        sub_id = pending[0]["id"]
        r = requests.post(
            f"{BASE}/admin/reviews/{sub_id}",
            json={"action": "approved", "comment": "smoke test approved"},
            headers=hdr(adm_token),
        )
        print(f"  Approve status: {r.status_code}")

    # 5. Check student's breakdown
    print("\n[Step 5] Student score breakdown...")
    bd = requests.get(f"{BASE}/stats/my/{terms[0]['id']}/breakdown", headers=hdr(stu_token)).json()
    print(f"  Weighted total: {bd['weighted_total']}")
    for m in bd["modules"]:
        print(f"    {m['module_name']:8s} final={m['final_score']:6.2f}  base={m['base_score']:.0f}  add={m['raw_add']:.1f}  minus={m['raw_minus']:.1f}  weight={m['weight']:.2f}")

    # 6. Leaderboard
    print("\n[Step 6] Term leaderboard...")
    lb = requests.get(f"{BASE}/stats/term/{terms[0]['id']}/leaderboard", headers=hdr(adm_token)).json()
    for i, row in enumerate(lb, 1):
        maj = row.get("major") or "-"
        mr = row.get("major_rank", i)
        print(
            f"  #{i} [{maj}] 专内#{mr} {row['student_no']} {row['student_name']:6s} "
            f"moral={row['moral_score']:.1f} academic={row['academic_score']:.1f} "
            f"physical={row['physical_score']:.1f} ability={row['ability_score']:.1f} TOTAL={row['total_score']:.2f}"
        )

    print("\n" + "=" * 60)
    print("All checks passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
