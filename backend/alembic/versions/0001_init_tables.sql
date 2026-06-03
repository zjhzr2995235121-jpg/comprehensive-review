-- ============================================================================
-- Geo Science Comprehensive Evaluation Platform - Database Schema
-- 南京师大地理科学学院 综合测评平台 - 数据库结构
-- 依据：南京师大地理科学学院 2024 级综测细则（4 大模块加权制）
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 枚举类型
-- ----------------------------------------------------------------------------
CREATE TYPE userrole AS ENUM ('student', 'admin');
CREATE TYPE submissionstatus AS ENUM ('pending', 'approved', 'rejected');
CREATE TYPE reviewaction AS ENUM ('approved', 'rejected');
CREATE TYPE awardlevel AS ENUM ('national', 'provincial', 'school', 'department', 'none');

-- ----------------------------------------------------------------------------
-- 用户表
-- ----------------------------------------------------------------------------
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(100) NOT NULL,
  student_id VARCHAR(30) UNIQUE,
  class_name VARCHAR(50),
  major VARCHAR(100),
  role userrole NOT NULL DEFAULT 'student',
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 测评学期表
-- ----------------------------------------------------------------------------
CREATE TABLE evaluation_terms (
  id SERIAL PRIMARY KEY,
  academic_year VARCHAR(20) NOT NULL,
  term_number INTEGER NOT NULL,
  display_name VARCHAR(30) UNIQUE NOT NULL,
  CONSTRAINT uq_year_term UNIQUE (academic_year, term_number)
);

-- ----------------------------------------------------------------------------
-- 一级模块表（思想品德 / 专业学习 / 身心素质 / 能力素质）
-- ----------------------------------------------------------------------------
CREATE TABLE evaluation_modules (
  id SERIAL PRIMARY KEY,
  code VARCHAR(50) UNIQUE NOT NULL,        -- 'moral'/'academic'/'physical'/'ability'
  name VARCHAR(100) NOT NULL,              -- 思想品德/专业学习/身心素质/能力素质
  weight FLOAT NOT NULL,                   -- 权重: 0.10 / 0.70 / 0.05 / 0.15
  base_score FLOAT NOT NULL DEFAULT 0,     -- 基础分（思想品德 80）
  max_score FLOAT NOT NULL DEFAULT 100,    -- 模块上限分
  description TEXT,
  display_order INT NOT NULL DEFAULT 0
);

-- ----------------------------------------------------------------------------
-- 二级子模块表（如：能力素质下分 创新/审美/劳动/社会工作/其他）
-- ----------------------------------------------------------------------------
CREATE TABLE evaluation_sub_modules (
  id SERIAL PRIMARY KEY,
  module_id INT NOT NULL REFERENCES evaluation_modules(id) ON DELETE CASCADE,
  code VARCHAR(50) NOT NULL,
  name VARCHAR(100) NOT NULL,
  max_score FLOAT,                         -- 子模块上限（可选）
  description TEXT,
  display_order INT NOT NULL DEFAULT 0,
  CONSTRAINT uq_sub_module UNIQUE (module_id, code)
);

-- ----------------------------------------------------------------------------
-- 加分项字典（带等级与减分标记）
-- ----------------------------------------------------------------------------
CREATE TABLE score_categories (
  id SERIAL PRIMARY KEY,
  module_id INT NOT NULL REFERENCES evaluation_modules(id),
  sub_module_id INT REFERENCES evaluation_sub_modules(id),
  name VARCHAR(150) NOT NULL,              -- 加分项名称
  level awardlevel NOT NULL DEFAULT 'none',-- 等级（国/省/校/院/无）
  level_score FLOAT NOT NULL DEFAULT 0,    -- 该等级对应的分值（如省一+40）
  max_score FLOAT NOT NULL,                -- 单条申报上限
  is_deduction BOOLEAN NOT NULL DEFAULT FALSE, -- 是否为减分项
  description TEXT,
  display_order INT NOT NULL DEFAULT 0
);

-- ----------------------------------------------------------------------------
-- 学生申报表（流水）
-- ----------------------------------------------------------------------------
CREATE TABLE score_submissions (
  id SERIAL PRIMARY KEY,
  student_id INTEGER NOT NULL REFERENCES users(id),
  term_id INTEGER NOT NULL REFERENCES evaluation_terms(id),
  category_id INTEGER NOT NULL REFERENCES score_categories(id),
  level awardlevel NOT NULL DEFAULT 'none',
  title VARCHAR(200) NOT NULL,
  description TEXT,
  requested_score FLOAT NOT NULL,          -- 学生申请分值（已根据等级算好）
  proof_url VARCHAR(500),
  status submissionstatus NOT NULL DEFAULT 'pending',
  is_deduction BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_submissions_student_term ON score_submissions(student_id, term_id);
CREATE INDEX idx_submissions_status ON score_submissions(status);

-- ----------------------------------------------------------------------------
-- 审核日志表
-- ----------------------------------------------------------------------------
CREATE TABLE submission_reviews (
  id SERIAL PRIMARY KEY,
  submission_id INTEGER NOT NULL REFERENCES score_submissions(id),
  reviewer_id INTEGER NOT NULL REFERENCES users(id),
  action reviewaction NOT NULL,
  comment TEXT,
  reviewed_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 学分绩记录表（专业学习模块直接读这里）
-- ----------------------------------------------------------------------------
CREATE TABLE student_gpa_records (
  id SERIAL PRIMARY KEY,
  student_id INTEGER NOT NULL REFERENCES users(id),
  term_id INTEGER NOT NULL REFERENCES evaluation_terms(id),
  gpa FLOAT NOT NULL,                      -- 平均学分绩 (0-100)
  total_credits FLOAT,
  remarks TEXT,
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_gpa_student_term UNIQUE (student_id, term_id)
);
