import os
import pymysql


def init_mcp_user():
    connection = pymysql.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user="root",
        password=os.environ["MYSQL_ROOT_PASSWORD"],
        autocommit=True
    )

    try:
        with connection.cursor() as cursor:
            password = os.environ["MCP_MYSQL_PASSWORD"]

            cursor.execute(
                "CREATE USER IF NOT EXISTS 'mcp_reader'@'%%' IDENTIFIED BY %s",
                (password,)
            )

            cursor.execute(
                "ALTER USER 'mcp_reader'@'%%' IDENTIFIED BY %s",
                (password,)
            )

            cursor.execute(
                "GRANT SELECT ON hbntory.branches TO 'mcp_reader'@'%'"
            )

            cursor.execute(
                "GRANT SELECT ON hbntory.stock TO 'mcp_reader'@'%'"
            )

        print("MCP database user initialized successfully.")

    finally:
        connection.close()


if __name__ == "__main__":
    init_mcp_user()