from fastapi import APIRouter, Depends, HTTPException, status
from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection as PsycopgConnection

from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, conn: PsycopgConnection = Depends(get_db)):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM users WHERE username = %s", (payload.username,))
        row = cur.fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    role_str = str(row["role"])
    token = create_access_token(row["username"], role_str)
    return TokenResponse(access_token=token, role=role_str, full_name=row["full_name"])


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, conn: PsycopgConnection = Depends(get_db)):
    # Ensure username is unique
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id FROM users WHERE username = %s", (payload.username,))
        if cur.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")

        # Ensure student_id is unique (can be null in schema, but here we try to avoid duplicates)
        student_id = payload.student_id or payload.username
        cur.execute("SELECT id FROM users WHERE student_id = %s", (student_id,))
        if cur.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student ID already exists")

        from app.core.security import get_password_hash

        cur.execute(
            """
            INSERT INTO users (username, password_hash, full_name, student_id, class_name, major, role)
            VALUES (%s, %s, %s, %s, %s, %s, 'student'::userrole)
            RETURNING username, role, full_name
            """,
            (
                payload.username,
                get_password_hash(payload.password),
                payload.full_name,
                student_id,
                payload.class_name,
                payload.major,
            ),
        )
        row = cur.fetchone()
        conn.commit()

    token = create_access_token(row["username"], str(row["role"]))
    return TokenResponse(access_token=token, role=str(row["role"]), full_name=row["full_name"])
