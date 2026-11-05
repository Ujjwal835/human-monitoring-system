from sqlalchemy import text

from app.core.database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user")
        )

        database, user = result.fetchone()

        print("Database connection successful")
        print("Database:", database)
        print("User:", user)

except Exception as error:
    print("Database connection failed:", error)
    raise

finally:
    engine.dispose()