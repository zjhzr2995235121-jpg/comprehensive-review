from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    # 对应 users.username（本项目学生账号默认使用学号）
    username: str
    # 密码（后端会进行 bcrypt 哈希）
    password: str
    # 用户真实姓名
    full_name: str
    # 学号（可选；不填则默认等于 username）
    student_id: str | None = None
    # 班级（可选）
    class_name: str | None = None
    # 专业（可选）
    major: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
