from werkzeug.security import generate_password_hash
from models.user_model import get_db_connection


connection = get_db_connection()

cursor = connection.cursor()


student_password = generate_password_hash("student123")

faculty_password = generate_password_hash("faculty123")


cursor.execute("""
INSERT INTO users
(user_id, name, email, password_hash, role)
VALUES (%s, %s, %s, %s, %s)
""", (
    "ST001",
    "Student One",
    "student@example.com",
    student_password,
    "Student"
))


cursor.execute("""
INSERT INTO users
(user_id, name, email, password_hash, role)
VALUES (%s, %s, %s, %s, %s)
""", (
    "FAC001",
    "Faculty One",
    "faculty@example.com",
    faculty_password,
    "Faculty"
))


connection.commit()

cursor.close()
connection.close()

print("Users created successfully!")