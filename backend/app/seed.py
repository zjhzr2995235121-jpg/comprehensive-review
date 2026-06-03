"""
南京师大地理科学学院 综合测评平台 - 种子数据
依据：2024 级综测细则
四大模块：思想品德 10% + 专业学习 70% + 身心素质 5% + 能力素质 15%
"""
from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection as PsycopgConnection

from app.core.security import get_password_hash


# ============================================================================
# 一级模块定义
# ============================================================================
MODULES = [
    # (code, name, weight, base_score, max_score, description, display_order)
    ("moral", "思想品德", 0.10, 80.0, 100.0, "基础分 80，按表彰、活动等加分；违纪扣分；封顶 100", 1),
    ("academic", "专业学习", 0.70, 0.0, 100.0, "按平均学分绩计算，五级制换算（优95/良85/中75/及格65/不及格50）", 2),
    ("physical", "身心素质", 0.05, 0.0, 100.0, "体育竞赛 + 心理活动 + 日常锻炼", 3),
    ("ability", "能力素质", 0.15, 0.0, 100.0, "创新 + 审美 + 劳动 + 社会工作 + 其他活动", 4),
]


# ============================================================================
# 二级子模块定义
# ============================================================================
SUB_MODULES = [
    # (module_code, sub_code, name, max_score, description, display_order)
    # ----- 思想品德 -----
    ("moral", "moral_virtue", "个人美德/见义勇为", None, "省+10、校+5、院+3（按最高）", 1),
    ("moral", "moral_honor", "个人荣誉表彰", None, "省级三好/校级标兵等", 2),
    ("moral", "moral_collective", "集体获奖（支部/团学/班级）", None, "先进党支部、星级学生会、十佳班级等", 3),
    ("moral", "moral_competition", "思想教育类竞赛", None, "省 > 校 > 院 逐级减半", 4),
    ("moral", "moral_activity", "主题党日/团日活动", None, "负责人按等级加分", 5),
    ("moral", "moral_deduction", "违纪扣分项", None, "旷课、违纪、处分、学术不端等", 99),
    # ----- 身心素质 -----
    ("physical", "physical_sport", "体育竞赛", None, "个人/团体，省 > 校 > 院 减半", 1),
    ("physical", "physical_mental", "心理健康活动", None, "微电影、手语操、征文等", 2),
    ("physical", "physical_daily", "日常体育锻炼", None, "酌情加分", 3),
    # ----- 能力素质 -----
    ("ability", "ability_innovation", "创新素质", None, "论文、竞赛、大创、专利、技能证书等", 1),
    ("ability", "ability_aesthetic", "审美素质", None, "艺术/文化竞赛、艺术团/社团参与", 2),
    ("ability", "ability_labor", "劳动素质", None, "社会实践、志愿服务、文明寝室", 3),
    ("ability", "ability_social_work", "社会工作", None, "学生干部按职位+优秀/合格", 4),
    ("ability", "ability_other", "其他活动", None, "学院统一活动一次+0.5（上限+5）", 5),
]


# ============================================================================
# 加分项字典（核心数据，按真实综测细则）
# ============================================================================
# 字段：(module_code, sub_code, name, level, level_score, max_score, is_deduction, description, display_order)
# level: 'national'/'provincial'/'school'/'department'/'none'
CATEGORIES = [
    # ========================================================================
    # 一、思想品德模块
    # ========================================================================
    # 1.1 个人美德/见义勇为
    ("moral", "moral_virtue", "个人美德/见义勇为", "provincial", 10, 10, False, "省级表彰", 1),
    ("moral", "moral_virtue", "个人美德/见义勇为", "school", 5, 5, False, "校级表彰", 2),
    ("moral", "moral_virtue", "个人美德/见义勇为", "department", 3, 3, False, "院级表彰", 3),

    # 1.2 个人荣誉表彰
    ("moral", "moral_honor", "省级三好学生/优秀学生干部/优秀党员", "provincial", 20, 20, False, "省级荣誉", 1),
    ("moral", "moral_honor", "校级标兵", "school", 15, 15, False, "校级标兵", 2),
    ("moral", "moral_honor", "校级三好/优干/优秀党员/优秀团干", "school", 8, 8, False, "校级荣誉", 3),
    ("moral", "moral_honor", "校级其他先进个人", "school", 5, 5, False, "校级其他先进", 4),

    # 1.3 集体获奖（支部/团学/班级）
    ("moral", "moral_collective", "先进党支部/星级学生会/十佳班级/红旗团支部（负责人）", "school", 5, 5, False, "集体获奖-负责人", 1),
    ("moral", "moral_collective", "先进党支部/星级学生会/十佳班级/红旗团支部（成员）", "school", 2, 2, False, "集体获奖-成员", 2),

    # 1.4 思想教育类竞赛
    ("moral", "moral_competition", "思想教育类竞赛获奖", "provincial", 8, 8, False, "省级，校减半，院再减半", 1),
    ("moral", "moral_competition", "思想教育类竞赛获奖", "school", 4, 4, False, "校级", 2),
    ("moral", "moral_competition", "思想教育类竞赛获奖", "department", 2, 2, False, "院级", 3),

    # 1.5 主题党日/团日活动
    ("moral", "moral_activity", "主题党日/团日活动获奖", "school", 3, 3, False, "校级", 1),
    ("moral", "moral_activity", "主题党日/团日活动获奖", "department", 2, 2, False, "院级", 2),

    # 1.6 减分项
    ("moral", "moral_deduction", "旷课（每次）", "none", 2, 20, True, "旷课每次扣 2 分", 1),
    ("moral", "moral_deduction", "迟到/早退（每次）", "none", 1, 10, True, "每次扣 1 分", 2),
    ("moral", "moral_deduction", "宿舍违纪", "none", 5, 30, True, "视情节扣 5-30 分", 3),
    ("moral", "moral_deduction", "通报批评", "school", 10, 30, True, "校级通报扣 10 分起", 4),
    ("moral", "moral_deduction", "违纪处分（警告/严重警告/记过）", "school", 20, 60, True, "处分按等级扣 20-60 分", 5),
    ("moral", "moral_deduction", "学术不端/网络不当言论/恶意欠费", "school", 30, 80, True, "性质严重，重扣", 6),

    # ========================================================================
    # 三、身心素质模块
    # ========================================================================
    # 3.1 体育竞赛 - 省级
    ("physical", "physical_sport", "体育竞赛省级一等奖", "provincial", 40, 40, False, "省级以上一等奖", 1),
    ("physical", "physical_sport", "体育竞赛省级二等奖", "provincial", 30, 30, False, "省级以上二等奖", 2),
    ("physical", "physical_sport", "体育竞赛省级三等奖", "provincial", 20, 20, False, "省级以上三等奖", 3),
    # 3.2 体育竞赛 - 校级（省级减半）
    ("physical", "physical_sport", "体育竞赛校级一等奖", "school", 20, 20, False, "校级一等奖", 4),
    ("physical", "physical_sport", "体育竞赛校级二等奖", "school", 15, 15, False, "校级二等奖", 5),
    ("physical", "physical_sport", "体育竞赛校级三等奖", "school", 10, 10, False, "校级三等奖", 6),
    # 3.3 体育竞赛 - 院级（校级再减半）
    ("physical", "physical_sport", "体育竞赛院级一等奖", "department", 10, 10, False, "院级一等奖", 7),
    ("physical", "physical_sport", "体育竞赛院级二等奖", "department", 7, 7, False, "院级二等奖", 8),
    ("physical", "physical_sport", "体育竞赛院级三等奖", "department", 5, 5, False, "院级三等奖", 9),

    # 3.4 心理健康活动获奖
    ("physical", "physical_mental", "心理健康活动获奖（省级）", "provincial", 8, 8, False, "微电影/手语操/征文等", 1),
    ("physical", "physical_mental", "心理健康活动获奖（校级）", "school", 4, 4, False, "校级", 2),
    ("physical", "physical_mental", "心理健康活动获奖（院级）", "department", 2, 2, False, "院级", 3),

    # 3.5 日常体育锻炼
    ("physical", "physical_daily", "日常体育锻炼认定", "none", 2, 5, False, "酌情加分，上限 5 分", 1),

    # ========================================================================
    # 四、能力素质模块
    # ========================================================================
    # 4.1 创新素质 - 期刊论文（一类～六类，上限 16 分）
    ("ability", "ability_innovation", "期刊论文一类（核心 SCI/SSCI/CSSCI）", "none", 80, 16, False, "一类期刊，上限 16 分", 1),
    ("ability", "ability_innovation", "期刊论文二类（一般核心）", "none", 40, 16, False, "二类期刊", 2),
    ("ability", "ability_innovation", "期刊论文三类（中文学术期刊）", "none", 20, 16, False, "三类期刊", 3),
    ("ability", "ability_innovation", "期刊论文四类", "none", 10, 16, False, "四类期刊", 4),
    ("ability", "ability_innovation", "期刊论文五类", "none", 8, 16, False, "五类期刊", 5),
    ("ability", "ability_innovation", "期刊论文六类（一般刊物）", "none", 8, 16, False, "六类期刊", 6),

    # 4.2 创新素质 - 学科竞赛（一类A/B、二类、三类）
    ("ability", "ability_innovation", "学科竞赛一类A（国家级A类）", "national", 30, 30, False, "国家级一类A", 11),
    ("ability", "ability_innovation", "学科竞赛一类B（国家级B类）", "national", 20, 20, False, "国家级一类B", 12),
    ("ability", "ability_innovation", "学科竞赛二类（省级）", "provincial", 10, 10, False, "省级二类", 13),
    ("ability", "ability_innovation", "学科竞赛三类（校级）", "school", 5, 5, False, "校级三类", 14),

    # 4.3 创新素质 - 大创项目
    ("ability", "ability_innovation", "大创国家级项目主持人", "national", 12, 12, False, "国家级大创主持", 21),
    ("ability", "ability_innovation", "大创国家级项目成员", "national", 6, 6, False, "国家级大创成员", 22),
    ("ability", "ability_innovation", "大创省级项目主持人", "provincial", 8, 8, False, "省级大创主持", 23),
    ("ability", "ability_innovation", "大创省级项目成员", "provincial", 4, 4, False, "省级大创成员", 24),
    ("ability", "ability_innovation", "大创校级项目主持人", "school", 4, 4, False, "校级大创主持", 25),
    ("ability", "ability_innovation", "大创校级项目成员", "school", 2, 2, False, "校级大创成员", 26),

    # 4.4 创新素质 - 专利/软著
    ("ability", "ability_innovation", "发明专利", "none", 15, 15, False, "授权发明专利", 31),
    ("ability", "ability_innovation", "实用新型专利", "none", 6, 6, False, "实用新型", 32),
    ("ability", "ability_innovation", "软件著作权", "none", 8, 8, False, "软著", 33),

    # 4.5 创新素质 - 技能/语言证书
    ("ability", "ability_innovation", "教师资格证/会计/导游等技能证书", "none", 4, 4, False, "技能证书", 41),
    ("ability", "ability_innovation", "英语六级（520+）", "none", 4, 4, False, "六级 520 分以上", 42),
    ("ability", "ability_innovation", "英语六级（425+）", "none", 2, 2, False, "六级 425 分以上", 43),
    ("ability", "ability_innovation", "计算机等级证书", "none", 2, 2, False, "计算机二级及以上", 44),
    ("ability", "ability_innovation", "普通话等级证书", "none", 2, 2, False, "普通话二甲及以上", 45),

    # 4.6 审美素质
    ("ability", "ability_aesthetic", "艺术/文化竞赛获奖（国家级）", "national", 15, 15, False, "国家级艺术奖", 1),
    ("ability", "ability_aesthetic", "艺术/文化竞赛获奖（省级）", "provincial", 8, 8, False, "省级艺术奖", 2),
    ("ability", "ability_aesthetic", "艺术/文化竞赛获奖（校级）", "school", 4, 4, False, "校级艺术奖", 3),
    ("ability", "ability_aesthetic", "校艺术团/社团参与", "none", 2, 2, False, "艺术团/社团成员", 4),

    # 4.7 劳动素质
    ("ability", "ability_labor", "社会实践先进个人", "school", 5, 5, False, "校级先进个人", 1),
    ("ability", "ability_labor", "社会实践优秀团队（成员）", "school", 3, 3, False, "校级优秀团队成员", 2),
    ("ability", "ability_labor", "社会实践优秀报告", "school", 3, 3, False, "校级优秀报告", 3),
    ("ability", "ability_labor", "优秀志愿者", "school", 5, 5, False, "校级优秀志愿者", 4),
    ("ability", "ability_labor", "先进志愿小分队（成员）", "school", 3, 3, False, "校级先进小分队", 5),
    ("ability", "ability_labor", "志愿时长（一学期≥50 小时）", "none", 4, 4, False, "志愿时长达标", 6),
    ("ability", "ability_labor", "文明寝室（校级）", "school", 4, 4, False, "校级文明寝室", 7),
    ("ability", "ability_labor", "文明寝室（院级）", "department", 2, 2, False, "院级文明寝室", 8),

    # 4.8 社会工作（学生干部）
    ("ability", "ability_social_work", "校级学生会/团委-主席（优秀）", "school", 12, 12, False, "校学生会主席-优秀", 1),
    ("ability", "ability_social_work", "校级学生会/团委-主席（合格）", "school", 8, 8, False, "校学生会主席-合格", 2),
    ("ability", "ability_social_work", "校级学生会/团委-部长（优秀）", "school", 8, 8, False, "校部长-优秀", 3),
    ("ability", "ability_social_work", "校级学生会/团委-部长（合格）", "school", 5, 5, False, "校部长-合格", 4),
    ("ability", "ability_social_work", "院级学生会/团委-主席（优秀）", "department", 8, 8, False, "院学生会主席-优秀", 5),
    ("ability", "ability_social_work", "院级学生会/团委-主席（合格）", "department", 5, 5, False, "院学生会主席-合格", 6),
    ("ability", "ability_social_work", "院级学生会/团委-部长（优秀）", "department", 5, 5, False, "院部长-优秀", 7),
    ("ability", "ability_social_work", "院级学生会/团委-部长（合格）", "department", 3, 3, False, "院部长-合格", 8),
    ("ability", "ability_social_work", "班长/团支书（优秀）", "department", 6, 6, False, "班长/团支书-优秀", 9),
    ("ability", "ability_social_work", "班长/团支书（合格）", "department", 4, 4, False, "班长/团支书-合格", 10),
    ("ability", "ability_social_work", "其他班委（优秀）", "department", 3, 3, False, "其他班委-优秀", 11),
    ("ability", "ability_social_work", "其他班委（合格）", "department", 2, 2, False, "其他班委-合格", 12),
    ("ability", "ability_social_work", "学生会/团委干事", "department", 2, 2, False, "干事", 13),

    # 4.9 其他活动
    ("ability", "ability_other", "学院统一活动参与（每次）", "department", 0.5, 5, False, "上限 +5 分", 1),
]


# 演示学生登录名（不计入学期排行榜；须与 seed_data 中 demo_students 的 username 一致）
DEMO_STUDENT_USERNAMES: tuple[str, ...] = ("20250001", "20250002", "20250003")


# ============================================================================
# 主函数
# ============================================================================
def seed_data(conn: PsycopgConnection) -> None:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        # ----- 1. 默认管理员 -----
        cur.execute("SELECT id FROM users WHERE username = %s", ("admin",))
        if not cur.fetchone():
            cur.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role)
                VALUES (%s, %s, %s, 'admin'::userrole)
                """,
                ("admin", get_password_hash("admin123"), "系统管理员"),
            )

        # ----- 2. 默认学生（用于演示登录；不计入排行榜，见 score_calculator） -----
        # 演示账号 username 集合须与 DEMO_STUDENT_USERNAMES 一致
        demo_students = [
            ("20250001", "student123", "张三", "20250001", "演示1班", None),
            ("20250002", "student123", "李四", "20250002", "演示1班", None),
            ("20250003", "student123", "王五", "20250003", "演示2班", None),
        ]
        for username, password, name, sno, cls, major in demo_students:
            cur.execute("SELECT id FROM users WHERE username = %s", (username,))
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO users (username, password_hash, full_name, student_id, class_name, major, role)
                    VALUES (%s, %s, %s, %s, %s, %s, 'student'::userrole)
                    """,
                    (username, get_password_hash(password), name, sno, cls, major),
                )

        # ----- 3. 学期 -----
        term_data = [
            ("2025-2026", 1, "2025-2026-1"),
            ("2025-2026", 2, "2025-2026-2"),
        ]
        for year, no, display_name in term_data:
            cur.execute(
                "SELECT id FROM evaluation_terms WHERE display_name = %s",
                (display_name,),
            )
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO evaluation_terms (academic_year, term_number, display_name)
                    VALUES (%s, %s, %s)
                    """,
                    (year, no, display_name),
                )

        # ----- 4. 一级模块 -----
        module_id_map: dict[str, int] = {}
        for code, name, weight, base, max_s, desc, order in MODULES:
            cur.execute("SELECT id FROM evaluation_modules WHERE code = %s", (code,))
            row = cur.fetchone()
            if row:
                module_id_map[code] = row["id"]
            else:
                cur.execute(
                    """
                    INSERT INTO evaluation_modules (code, name, weight, base_score, max_score, description, display_order)
                    VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
                    """,
                    (code, name, weight, base, max_s, desc, order),
                )
                module_id_map[code] = cur.fetchone()["id"]

        # ----- 5. 二级子模块 -----
        sub_module_id_map: dict[tuple[str, str], int] = {}
        for module_code, sub_code, name, max_s, desc, order in SUB_MODULES:
            mid = module_id_map[module_code]
            cur.execute(
                "SELECT id FROM evaluation_sub_modules WHERE module_id = %s AND code = %s",
                (mid, sub_code),
            )
            row = cur.fetchone()
            if row:
                sub_module_id_map[(module_code, sub_code)] = row["id"]
            else:
                cur.execute(
                    """
                    INSERT INTO evaluation_sub_modules (module_id, code, name, max_score, description, display_order)
                    VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                    """,
                    (mid, sub_code, name, max_s, desc, order),
                )
                sub_module_id_map[(module_code, sub_code)] = cur.fetchone()["id"]

        # ----- 6. 加分项字典 -----
        for module_code, sub_code, name, level, lvl_score, max_s, is_ded, desc, order in CATEGORIES:
            mid = module_id_map[module_code]
            sid = sub_module_id_map.get((module_code, sub_code))
            cur.execute(
                """
                SELECT id FROM score_categories
                WHERE module_id = %s AND sub_module_id = %s AND name = %s AND level = %s::awardlevel
                """,
                (mid, sid, name, level),
            )
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO score_categories
                        (module_id, sub_module_id, name, level, level_score, max_score, is_deduction, description, display_order)
                    VALUES (%s, %s, %s, %s::awardlevel, %s, %s, %s, %s, %s)
                    """,
                    (mid, sid, name, level, lvl_score, max_s, is_ded, desc, order),
                )

        # ----- 7. 给演示学生注入示例 GPA（专业学习模块用）-----
        cur.execute("SELECT id FROM users WHERE username = '20250001'")
        s1 = cur.fetchone()
        cur.execute("SELECT id FROM evaluation_terms WHERE display_name = '2025-2026-1'")
        t1 = cur.fetchone()
        if s1 and t1:
            cur.execute(
                "SELECT id FROM student_gpa_records WHERE student_id = %s AND term_id = %s",
                (s1["id"], t1["id"]),
            )
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO student_gpa_records (student_id, term_id, gpa, total_credits, remarks)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (s1["id"], t1["id"], 87.5, 22.0, "示例数据：平均学分绩 87.5"),
                )

    conn.commit()
