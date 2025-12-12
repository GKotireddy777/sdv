import mysql.connector
from mysql.connector import Error

try:
    conn = mysql.connector.connect(
        host="172.22.70.171",  # IP of Laptop A
        user="koti",
        password="abassakanni",
        database="face_auth"
    )

    if conn.is_connected():
        print("✅ Connection to MySQL database was successful!")

except Error as e:
    print("❌ Error while connecting to MySQL:", e)

finally:
    if conn.is_connected():
        conn.close()
        print("🔒 MySQL connection closed.")
