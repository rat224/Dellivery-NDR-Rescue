
from app.db import Base, engine
from app.models import TMSOperation, Conversation


def initialize_database():
    try:
        Base.metadata.create_all(bind=engine)

        print("\nDatabase initialization successful.")
        print("Created/verified tables:")

        for table_name in Base.metadata.tables:
            print(f"- {table_name}")

    except Exception as error:
        print("\nDatabase initialization failed.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    initialize_database()
