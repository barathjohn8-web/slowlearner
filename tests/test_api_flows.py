from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_auth_verify_accepts_bearer_header():
    login = client.post(
        "/api/auth/login",
        json={"username": "verify_flow_student", "password": "x", "role": "student"},
    )
    assert login.status_code == 200
    token = login.json()["token"]
    res = client.get("/api/auth/verify", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["valid"] is True


def test_parent_meeting_reads_json_message():
    # Ensure a student exists first
    signup = client.post(
        "/api/auth/signup",
        json={"username": "parent_flow_student", "password": "x", "role": "student"},
    )
    assert signup.status_code in (200, 400)

    student_login = client.post(
        "/api/auth/login",
        json={"username": "parent_flow_student", "password": "x", "role": "student"},
    )
    assert student_login.status_code == 200
    student_id = student_login.json()["user_id"]

    res = client.post(
        f"/api/parent/request-teacher-meeting/{student_id}",
        json={"message": "Please schedule meeting"},
    )
    assert res.status_code == 200
    assert res.json()["parent_message"] == "Please schedule meeting"


def test_teacher_slow_learners_returns_only_slow_classified():
    student_name = "slow_filter_case_1"

    payload = {
        "student_name": student_name,
        "mcq_questions": [
            {
                "question": "What is a variable in programming?",
                "options": ["A container", "A loop", "A function", "A comment"],
                "answer": "A container",
            }
        ],
        # Intentionally wrong + empty writing to force low score
        "mcq_answers": ["A loop"],
        "writing_prompts": ["Explain loops"],
        "writing_answers": [""],
    }

    saved = client.post("/api/save-test-flow", json=payload)
    assert saved.status_code == 200
    assert saved.json()["status"] == "success"
    assert saved.json()["learner_type"] == "Slow Learner"

    slow = client.get("/api/teacher/slow-learners")
    assert slow.status_code == 200
    names = {item["student_name"] for item in slow.json()["learners"]}
    assert student_name in names
