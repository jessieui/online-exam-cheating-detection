
from flask import Flask, render_template, request, redirect, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from models.user_model import get_db_connection
from datetime import datetime
import cv2
import numpy as np
import base64
import traceback

from detection.face_detection import FaceDetector
from detection.head_detection import HeadDetector
from detection.object_detection import ObjectDetector, check_special_objects
from data_mining import analyze_attempt


app = Flask(__name__)
app.secret_key = "online_exam_secret_key"


# =========================================================
# INITIALIZE AI DETECTORS
# =========================================================

print("Loading AI detectors...")

face_detector = FaceDetector()
head_detector = HeadDetector()
object_detector = ObjectDetector()

# In-memory debounce: prevents the same camera event being written every frame.
# The database remains the permanent source of recorded violations.
_no_face_streak = {}
_last_frame_violation = {}

def frame_violation_is_due(attempt_id, violation_type, cooldown_seconds=15):
    now = datetime.now().timestamp()
    key = (str(attempt_id), str(violation_type).upper())
    previous = _last_frame_violation.get(key, 0)
    if now - previous < cooldown_seconds:
        return False
    _last_frame_violation[key] = now
    return True

print("AI detectors loaded successfully!")


# =========================================================
# COMMON CLASSIFICATION FUNCTION
# =========================================================

def classify_attempt_from_database(attempt_id):
    try:
        result = analyze_attempt(attempt_id)
        models = result.get("models", {})
        classification = result.get("classification", "Analysis Error")

        return {
            "status": result.get("status", "success"),
            "attempt_id": attempt_id,
            "classification": classification,
            "final": classification,
            "final_classification": classification,
            "risk": result.get("risk_level", "UNKNOWN"),
            "risk_score": result.get("risk_score", 0),
            "features": result.get("features", {}),
            "decision_tree": models.get("decision_tree", "Not configured"),
            "random_forest": models.get("random_forest", "Not configured"),
            "logistic_regression": models.get(
                "logistic_regression", "Not configured"
            ),
            "logistic_probability": None,
        }

    except Exception as error:
        print("Classification Error:", error)
        traceback.print_exc()

        return {
            "status": "error",
            "attempt_id": attempt_id,
            "classification": "Analysis Error",
            "final": "Analysis Error",
            "final_classification": "Analysis Error",
            "risk": "UNKNOWN",
            "risk_score": 0,
            "features": {},
            "decision_tree": "Not configured",
            "random_forest": "Not configured",
            "logistic_regression": "Not configured",
            "logistic_probability": None,
            "message": str(error),
        }


# =========================================================
# CREATE DEFAULT LOGIN ACCOUNTS
# =========================================================

def create_default_users():
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        faculty_password = generate_password_hash("FAC123")
        student_password = generate_password_hash("STU123")

        users = [
            (
                "FAC001",
                "Latha Mam",
                "faculty@gmail.com",
                faculty_password,
                "Faculty",
            ),
            (
                "STU001",
                "Monisha",
                "monisha@gmail.com",
                student_password,
                "Student",
            ),
            (
                "STU002",
                "Priya",
                "priya@gmail.com",
                student_password,
                "Student",
            ),
            (
                "STU003",
                "Divya",
                "divya@gmail.com",
                student_password,
                "Student",
            ),
        ]

        cursor.executemany(
            """
            INSERT INTO users
                (user_id, name, email, password_hash, role)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                password_hash = VALUES(password_hash),
                role = VALUES(role)
            """,
            users,
        )

        connection.commit()
        print("Default accounts created successfully!")

    except Exception as error:
        connection.rollback()
        print("Error creating default users:", error)
        traceback.print_exc()

    finally:
        cursor.close()
        connection.close()


# =========================================================
# LOGIN AND LOGOUT
# =========================================================

@app.route("/")
def login():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login_user():
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE user_id=%s AND role=%s",
            (user_id, role),
        )
        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if user and check_password_hash(user["password_hash"], password):
        session["user_id"] = user["id"]
        session["user_role"] = user["role"]
        session["user_name"] = user["name"]

        if role == "Student":
            return redirect("/student/dashboard")

        if role == "Faculty":
            return redirect("/faculty/dashboard")

    return render_template(
        "login.html",
        error="Invalid ID, password or role",
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.route("/student/dashboard")
def student_dashboard():
    if (
        "user_id" not in session
        or session.get("user_role") != "Student"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM exams ORDER BY id DESC")
        exams = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "student_dashboard.html",
        name=session["user_name"],
        exams=exams,
    )


# =========================================================
# EXAM INSTRUCTIONS PAGE
# =========================================================

@app.route("/student/pre-exam/<int:exam_id>")
def pre_exam(exam_id):
    if (
        "user_id" not in session
        or session.get("user_role") != "Student"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM exams WHERE id=%s",
            (exam_id,),
        )
        exam = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if not exam:
        return "Examination not found", 404

    return render_template("pre_exam.html", exam=exam)


# =========================================================
# START EXAM
# =========================================================

@app.route("/student/start-exam/<int:exam_id>", methods=["POST"])
def start_exam(exam_id):
    if (
        "user_id" not in session
        or session.get("user_role") != "Student"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM exams WHERE id=%s",
            (exam_id,),
        )

        if not cursor.fetchone():
            return "Examination not found", 404

        cursor.execute(
            """
            INSERT INTO exam_attempts
                (exam_id, student_id, start_time, status)
            VALUES (%s, %s, %s, %s)
            """,
            (
                exam_id,
                session["user_id"],
                datetime.now(),
                "Started",
            ),
        )

        attempt_id = cursor.lastrowid
        connection.commit()

        return redirect(
            f"/student/exam/{exam_id}/{attempt_id}"
        )

    except Exception as error:
        connection.rollback()
        traceback.print_exc()
        return f"Error starting exam: {error}", 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# DISPLAY EXAM QUESTIONS
# =========================================================

@app.route("/student/exam/<int:exam_id>/<int:attempt_id>")
def student_exam(exam_id, attempt_id):
    if (
        "user_id" not in session
        or session.get("user_role") != "Student"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT *
            FROM exam_attempts
            WHERE id=%s AND student_id=%s AND exam_id=%s
            """,
            (attempt_id, session["user_id"], exam_id),
        )
        attempt = cursor.fetchone()

        if not attempt:
            return "Invalid examination attempt", 403

        if attempt.get("end_time"):
            return "This examination has already been submitted.", 400

        cursor.execute(
            "SELECT * FROM exams WHERE id=%s",
            (exam_id,),
        )
        exam = cursor.fetchone()

        cursor.execute(
            "SELECT * FROM questions WHERE exam_id=%s ORDER BY id",
            (exam_id,),
        )
        questions = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    if not exam:
        return "Examination not found", 404

    if not questions:
        return (
            '<h2>No questions have been added to this examination yet.</h2>'
            '<a href="/student/dashboard">Back to Dashboard</a>'
        )

    return render_template(
        "exam.html",
        exam=exam,
        questions=questions,
        attempt_id=attempt_id,
    )


# =========================================================
# SUBMIT EXAM - RESTORED ROUTE
# =========================================================

@app.route(
    "/student/submit-exam/<int:exam_id>/<int:attempt_id>",
    methods=["POST"],
)
def submit_exam(exam_id, attempt_id):
    if (
        "user_id" not in session
        or session.get("user_role") != "Student"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # Verify that this attempt belongs to the logged-in student.
        cursor.execute(
            """
            SELECT *
            FROM exam_attempts
            WHERE id=%s AND student_id=%s AND exam_id=%s
            """,
            (attempt_id, session["user_id"], exam_id),
        )
        attempt = cursor.fetchone()

        if not attempt:
            return "Invalid examination attempt", 403

        if attempt.get("end_time"):
            return "This exam attempt has already been submitted.", 400

        # Load the questions.
        cursor.execute(
            "SELECT * FROM questions WHERE exam_id=%s ORDER BY id",
            (exam_id,),
        )
        questions = cursor.fetchall()

        # Get the pass percentage configured for this exam.
        cursor.execute(
            "SELECT * FROM exams WHERE id=%s",
            (exam_id,),
        )
        exam_data = cursor.fetchone()

        if not exam_data:
            return "Examination not found", 404

        score = 0
        total_marks = 0

        # Save the student's answers and calculate the score.
        for question in questions:
            question_id = question["id"]
            correct_answer = question["correct_answer"]
            selected_answer = request.form.get(
                f"question_{question_id}"
            )

            marks = question.get("marks") or 1
            total_marks += marks

            is_correct = (
                selected_answer is not None
                and selected_answer == correct_answer
            )

            if is_correct:
                score += marks

            cursor.execute(
                """
                INSERT INTO answers
                    (attempt_id, question_id, selected_answer, is_correct)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    attempt_id,
                    question_id,
                    selected_answer,
                    is_correct,
                ),
            )

        percentage = (
            score / total_marks * 100
            if total_marks
            else 0
        )

        pass_percentage = exam_data.get("pass_percentage") or 0

        exam_status = (
            "Passed"
            if percentage >= float(pass_percentage)
            else "Failed"
        )

        # Mark the exam attempt as submitted.
        cursor.execute(
            """
            UPDATE exam_attempts
            SET end_time=%s, score=%s, status=%s
            WHERE id=%s AND student_id=%s
            """,
            (
                datetime.now(),
                score,
                exam_status,
                attempt_id,
                session["user_id"],
            ),
        )

        connection.commit()

        # Run data-mining analysis after saving the answers.
        analysis = classify_attempt_from_database(attempt_id)

        risk_score = analysis.get("risk_score", 0)
        risk_level = analysis.get("risk", "UNKNOWN")

        # Save the calculated risk details.
        cursor.execute(
            """
            UPDATE exam_attempts
            SET risk_score=%s, risk_level=%s
            WHERE id=%s
            """,
            (risk_score, risk_level, attempt_id),
        )

        connection.commit()

        print(
            "Exam submitted:",
            attempt_id,
            "Score:",
            score,
            "Risk:",
            risk_level,
            risk_score,
        )

        return render_template(
            "result.html",
            score=score,
            total_marks=total_marks,
            percentage=round(percentage, 2),
            status=exam_status,
            exam_id=exam_id,
            risk_score=risk_score,
            risk_level=risk_level,
        )

    except Exception as error:
        connection.rollback()
        print("SUBMIT EXAM ERROR:", error)
        traceback.print_exc()
        return f"Error while submitting exam: {error}", 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# RECORD KEYBOARD / TAB-SWITCH VIOLATIONS
# =========================================================

@app.route("/student/violation", methods=["POST"])
def student_violation():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    if session.get("user_role") != "Student":
        return jsonify({"error": "Student access required"}), 403

    data = request.get_json(silent=True) or {}

    attempt_id = data.get("attempt_id")
    violation_type = data.get("violation_type")
    severity = str(data.get("severity", "MEDIUM")).upper()
    confidence = data.get("confidence", 100)

    if not attempt_id or not violation_type:
        return jsonify({"error": "Missing data"}), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id
            FROM exam_attempts
            WHERE id=%s AND student_id=%s AND exam_id IS NOT NULL
            """,
            (attempt_id, session["user_id"]),
        )

        if not cursor.fetchone():
            return jsonify({"error": "Invalid exam attempt"}), 403

        cursor.execute(
            """
            INSERT INTO violations
                (attempt_id, student_id, violation_type,
                 severity, confidence, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                attempt_id,
                session["user_id"],
                str(violation_type).upper(),
                severity,
                confidence,
                "ACTIVE",
            ),
        )

        connection.commit()

        print(
            "Violation recorded:",
            violation_type,
            "| Attempt:",
            attempt_id,
        )

        return jsonify(
            {
                "status": "recorded",
                "violation": violation_type,
                "attempt_id": attempt_id,
            }
        )

    except Exception as error:
        connection.rollback()
        traceback.print_exc()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# FACULTY DASHBOARD
# =========================================================

@app.route("/faculty/dashboard")
def faculty_dashboard():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    return render_template(
        "faculty_dashboard.html",
        name=session["user_name"],
    )


# =========================================================
# CREATE EXAM
# =========================================================

@app.route("/faculty/create-exam")
def create_exam():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    return render_template("create_exam.html")


@app.route("/faculty/save-exam", methods=["POST"])
def save_exam():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    fields = [
        "exam_name",
        "description",
        "duration",
        "question_count",
        "pass_percentage",
    ]

    values = [request.form.get(field) for field in fields]

    if not values[0] or not values[2]:
        return "Exam name and duration are required.", 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO exams
                (exam_name, description, duration, question_count,
                 pass_percentage, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (*values, session["user_id"]),
        )

        connection.commit()
        return redirect("/faculty/question-bank")

    except Exception as error:
        connection.rollback()
        traceback.print_exc()
        return f"Error creating exam: {error}", 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# FACULTY QUESTION BANK
# =========================================================

@app.route("/faculty/question-bank")
def question_bank():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM exams ORDER BY id DESC")
        exams = cursor.fetchall()

        cursor.execute(
            """
            SELECT q.*, e.exam_name
            FROM questions q
            JOIN exams e ON q.exam_id=e.id
            ORDER BY q.id DESC
            """
        )
        questions = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "question_bank.html",
        exams=exams,
        questions=questions,
    )


# Accept either URL for adding a question.
@app.route("/faculty/add-question", methods=["POST"])
@app.route("/faculty/save-question", methods=["POST"])
def add_question():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    exam_id = request.form.get("exam_id")
    question_text = (
        request.form.get("question_text")
        or request.form.get("question")
    )

    option_a = request.form.get("option_a")
    option_b = request.form.get("option_b")
    option_c = request.form.get("option_c")
    option_d = request.form.get("option_d")
    correct_answer = request.form.get("correct_answer")
    marks = request.form.get("marks") or 1

    if not exam_id or not question_text or not correct_answer:
        return "Exam, question and correct answer are required.", 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO questions
                (exam_id, question_text, option_a, option_b,
                 option_c, option_d, correct_answer, marks)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                exam_id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_answer,
                marks,
            ),
        )

        connection.commit()
        return redirect("/faculty/question-bank")

    except Exception as error:
        connection.rollback()
        traceback.print_exc()
        return f"Error adding question: {error}", 500

    finally:
        cursor.close()
        connection.close()




@app.route("/faculty/performance")
def faculty_performance():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                u.user_id AS student_user_id,
                e.exam_name AS exam_name,
                ea.start_time,
                ea.end_time,
                ea.score,
                ea.status,
                ea.risk_score,
                ea.risk_level
            FROM exam_attempts AS ea
            LEFT JOIN users AS u
                ON ea.student_id = u.id
            LEFT JOIN exams AS e
                ON ea.exam_id = e.id
            ORDER BY ea.id DESC
        """)

        attempts = cursor.fetchall()

        return render_template(
            "performance.html",
            attempts=attempts
        )

    except Exception as error:
        print("Performance page error:", error)
        return f"Unable to load performance data: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()



# =========================================================
# FACULTY SUSPICIOUS ACTIVITY REPORTS
# =========================================================

@app.route("/faculty/reports")
@app.route("/faculty/suspicious-reports")
def suspicious_reports():
    if (
        "user_id" not in session
        or session.get("user_role") != "Faculty"
    ):
        return redirect("/")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT ea.id AS attempt_id,
                   ea.exam_id,
                   ea.student_id,
                   ea.score,
                   ea.status,
                   ea.risk_score,
                   ea.risk_level,
                   ea.start_time,
                   ea.end_time,
                   u.user_id,
                   u.name,
                   e.exam_name
            FROM exam_attempts ea
            JOIN users u ON ea.student_id=u.id
            JOIN exams e ON ea.exam_id=e.id
            ORDER BY ea.id DESC
            """
        )
        attempts = cursor.fetchall()

        cursor.execute(
            """
            SELECT v.id, v.attempt_id, v.student_id,
                   v.violation_type, v.timestamp, v.severity,
                   v.confidence, v.status, v.evidence_path,
                   u.user_id, u.name
            FROM violations v
            JOIN users u ON v.student_id=u.id
            ORDER BY v.timestamp DESC
            """
        )
        reports = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    student_analysis = {}

    # Analyze the most recent attempt for each student.
    for attempt in attempts:
        student_user_id = attempt["user_id"]

        if student_user_id in student_analysis:
            continue

        attempt_id = attempt["attempt_id"]
        analysis = classify_attempt_from_database(attempt_id)

        student_analysis[student_user_id] = {
            "status": analysis.get("status", "success"),
            "student_id": student_user_id,
            "student_name": attempt["name"],
            "attempt_id": attempt_id,
            "final": analysis.get("final", "Analysis Error"),
            "classification": analysis.get(
                "classification", "Analysis Error"
            ),
            "final_classification": analysis.get(
                "final_classification", "Analysis Error"
            ),
            "decision_tree": analysis.get(
                "decision_tree", "Not configured"
            ),
            "random_forest": analysis.get(
                "random_forest", "Not configured"
            ),
            "logistic_regression": analysis.get(
                "logistic_regression", "Not configured"
            ),
            "logistic_probability": analysis.get(
                "logistic_probability"
            ),
            "risk_score": analysis.get("risk_score", 0),
            "features": analysis.get("features", {}),
        }

        # Update the stored risk values.
        update_connection = None
        update_cursor = None

        try:
            update_connection = get_db_connection()
            update_cursor = update_connection.cursor()

            update_cursor.execute(
                """
                UPDATE exam_attempts
                SET risk_score=%s, risk_level=%s
                WHERE id=%s
                """,
                (
                    analysis.get("risk_score", 0),
                    analysis.get(
                        "risk_level",
                    analysis.get("risk", "UNKNOWN")
                    ),
                    attempt_id,
                ),
            )

            update_connection.commit()

        except Exception as error:
            print("Report database update error:", error)

        finally:
            if update_cursor:
                update_cursor.close()

            if update_connection:
                update_connection.close()

    return render_template(
        "suspicious_report.html",
        reports=reports,
        attempts=attempts,
        student_analysis=student_analysis,
    )


# =========================================================
# AI WEBCAM FRAME ANALYSIS
# =========================================================

@app.route("/student/analyze-frame", methods=["POST"])
def analyze_frame():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    if session.get("user_role") != "Student":
        return jsonify({"error": "Student access required"}), 403

    connection = None
    cursor = None

    try:
        data = request.get_json(silent=True) or {}

        attempt_id = data.get("attempt_id")
        image_data = data.get("image")

        if not attempt_id or not image_data:
            return jsonify(
                {"error": "Missing attempt_id or image"}
            ), 400

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, end_time
            FROM exam_attempts
            WHERE id=%s AND student_id=%s
            """,
            (attempt_id, session["user_id"]),
        )

        attempt = cursor.fetchone()

        if not attempt:
            return jsonify({"error": "Invalid exam attempt"}), 403

        if attempt.get("end_time"):
            return jsonify({"error": "Exam already submitted"}), 400

        # Decode the image received from the browser.
        if "," in image_data:
            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(image_data)
        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8,
        )
        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR,
        )

        if frame is None:
            return jsonify(
                {"error": "Could not read webcam image"}
            ), 400

        # Reject tiny/unusable frames before running AI.
        height, width = frame.shape[:2]
        if width < 160 or height < 120 or float(np.mean(frame)) < 3:
            return jsonify({
                "status": "ignored",
                "message": "Webcam frame is too small or too dark; no violation recorded.",
                "attempt_id": attempt_id,
            })

        # Run both face detection and MediaPipe head/eye analysis.
        face_count, faces = face_detector.detect_faces(frame)
        head_info = head_detector.detect(frame)
        head_face_count = int(head_info.get("face_count", 0) or 0)
        # Use the larger count so either detector can identify multiple people.
        face_count = max(int(face_count or 0), head_face_count)
        violations = []

        if face_count == 0:
            _no_face_streak[attempt_id] = _no_face_streak.get(attempt_id, 0) + 1
            # Do not report NO_FACE on one missed frame. Require 3 consecutive
            # valid frames. The frontend should also pause capture when hidden.
            if _no_face_streak[attempt_id] >= 3 and frame_violation_is_due(
                attempt_id, "NO_FACE", cooldown_seconds=20
            ):
                violations.append({
                    "type": "NO_FACE",
                    "severity": "HIGH",
                    "confidence": 90,
                })
        else:
            _no_face_streak[attempt_id] = 0
            if face_count > 1 and frame_violation_is_due(
                attempt_id, "MULTIPLE_FACE", cooldown_seconds=15
            ):
                violations.append({
                    "type": "MULTIPLE_FACE",
                    "severity": "HIGH",
                    "confidence": 90,
                })

            # Log looking away only when the face is present and the head/eye
            # detector reports a non-centred direction. A single camera frame
            # is not proof of cheating; this is a review flag.
            direction = str(head_info.get("direction", "CENTER")).upper()
            eyes = str(head_info.get("eyes", "LOOKING CENTER")).upper()
            looking_away = (
                direction in {"LEFT", "RIGHT", "UP", "DOWN"}
                or eyes in {"LOOKING LEFT", "LOOKING RIGHT"}
            )
            if looking_away and frame_violation_is_due(
                attempt_id, "LOOKING_AWAY", cooldown_seconds=15
            ):
                violations.append({
                    "type": "LOOKING_AWAY",
                    "severity": "MEDIUM",
                    "confidence": 70,
                })

        # Detect objects such as phones, laptops and smartwatches.
        detected_objects = object_detector.detect(frame)
        object_violations = check_special_objects(detected_objects)

        for item in object_violations:
            violation_type = str(
                item.get("type", item.get("violation_type", ""))
            ).upper()
            if not violation_type:
                continue
            item["type"] = violation_type
            item.setdefault("severity", "MEDIUM")
            item.setdefault("confidence", 0)

            # Object detectors run every few seconds; debounce repeated results.
            if not frame_violation_is_due(
                attempt_id, violation_type, cooldown_seconds=15
            ):
                item["_skip_record"] = True

        violations.extend(object_violations)

        # Store each detected violation.
        for violation in violations:
            if violation.get("_skip_record"):
                continue

            violation_type = violation.get(
                "type",
                violation.get("violation_type"),
            )

            if not violation_type:
                continue

            cursor.execute(
                """
                INSERT INTO violations
                    (attempt_id, student_id, violation_type,
                     severity, confidence, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    attempt_id,
                    session["user_id"],
                    str(violation_type).upper(),
                    str(
                        violation.get("severity", "MEDIUM")
                    ).upper(),
                    violation.get("confidence", 0),
                    "ACTIVE",
                ),
            )

        connection.commit()

        return jsonify(
            {
                "status": "success",
                "face_count": face_count,
                "head_direction": head_info.get("direction", "UNKNOWN"),
                "eye_direction": head_info.get("eyes", "UNKNOWN"),
                "detected_objects": detected_objects,
                "violations": violations,
                "attempt_id": attempt_id,
            }
        )

    except Exception as error:
        print("AI FRAME ERROR:", error)
        traceback.print_exc()

        if connection:
            connection.rollback()

        return jsonify(
            {
                "error": "Frame analysis failed",
                "details": str(error),
            }
        ), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# DATABASE CONNECTION TEST
# =========================================================

@app.route("/test-db")
def test_db():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()

        return jsonify(
            {
                "status": "success",
                "message": "Database connection is working",
            }
        )

    except Exception as error:
        traceback.print_exc()
        return jsonify(
            {
                "status": "error",
                "message": str(error),
            }
        ), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    create_default_users()

    print("\n========================================")
    print("AI ONLINE EXAMINATION SYSTEM")
    print("Face detection: ENABLED")
    print("Object detection: ENABLED")
    print("Violation recording: ENABLED")
    print("Data-mining analysis: ENABLED")
    print("Exam submission route: ENABLED")
    print("========================================\n")

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000,
    )
