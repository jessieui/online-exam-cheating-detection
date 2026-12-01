
# models/user_model.py

import mysql.connector
from mysql.connector import Error

from config import (
    MYSQL_HOST,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE,
    MYSQL_PORT
)


def get_db_connection():
    connection = None

    try:
        connection = mysql.connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            port=int(MYSQL_PORT),
            connection_timeout=10
        )

        if connection.is_connected():
            return connection

        raise Error("MySQL connection could not be established.")

    except (Error, ValueError) as error:
        if connection and connection.is_connected():
            connection.close()

        print(f"Database connection failed: {error}")
        raise


def test_db_connection():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        print("Database connected successfully!")
        print(f"Connected database: {result[0]}")

        return True

    except Exception as error:
        print(f"Database test failed: {error}")
        return False

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    test_db_connection()
