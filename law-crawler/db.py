import os

from peewee import MySQLDatabase

# Mặc định giữ như máy dev cũ; ghi đè bằng MYSQL_* (vd khi nạp vào MySQL tạm / production)
db = MySQLDatabase(
    database=os.getenv("MYSQL_DATABASE", "law"),
    host=os.getenv("MYSQL_HOST", "localhost"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", "123456789"),
    charset="utf8mb4",
)
