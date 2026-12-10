import os
import sqlite3
from contextlib import closing
from pathlib import Path

from database.Concert import Concert

DATABASE_DIR = (
    Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "concerti"
)
DATABASE_PATH = DATABASE_DIR / "concerti.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


###########################
#### Utility functions ####
###########################


def convert_to_concert(row: tuple) -> Concert:
    """Convert a DB row into a Concert object."""

    return Concert(
        date=row[1],
        city=row[2],
        institution=row[3],
        title=row[4],
        price=row[5],
        typology=row[6],
        subtypology=row[7],
        program=row[8],
        comment=row[9],
    )


###########################
#### Core DB functions ####
###########################


def get_connection(database_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    """Open a connection to the concerts DB."""
    return sqlite3.connect(database_path)


def initialize_database(database_path: Path = DATABASE_PATH) -> None:
    """Create the database tables if they do not exist."""

    database_path.parent.mkdir(parents=True, exist_ok=True)

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    connection = get_connection(database_path)

    try:
        connection.executescript(schema)
        connection.commit()
    finally:
        connection.close()


def add_concert(concert: Concert) -> int:
    """Insert a concert into the database and return its ID."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
                INSERT INTO concerts (
                    concert_date, city, institution, title, price, typology, subtypology, program, comment
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
            (
                concert.date,
                concert.city,
                concert.institution,
                concert.title,
                concert.price,
                concert.typology,
                concert.subtypology,
                concert.program,
                concert.comment,
            ),
        )

        return cursor.lastrowid


def add_concerts(concerts: list[Concert]) -> int:
    """Insert multiple concerts."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.executemany(
            """
            INSERT INTO concerts (
                concert_date, city, institution, title, price, typology, subtypology, program, comment
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    concert.date,
                    concert.city,
                    concert.institution,
                    concert.title,
                    concert.price,
                    concert.typology,
                    concert.subtypology,
                    concert.program,
                    concert.comment,
                )
                for concert in concerts
            ],
        )

        return cursor.rowcount


def replace_concerts(concerts: list[Concert]) -> int:
    """Replace all concerts in the database."""

    with closing(get_connection()) as connection, connection:
        connection.execute("DELETE FROM concerts")

        connection.executemany(
            """
            INSERT INTO concerts (
                concert_date, city, institution, title, price, typology, subtypology, program, comment
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    concert.date,
                    concert.city,
                    concert.institution,
                    concert.title,
                    concert.price,
                    concert.typology,
                    concert.subtypology,
                    concert.program,
                    concert.comment,
                )
                for concert in concerts
            ],
        )

        return len(concerts)


def get_concerts() -> list[tuple[int, Concert]]:
    """Return all concerts from the DB."""

    with closing(get_connection()) as connection:
        cursor = connection.execute("SELECT * FROM concerts ORDER BY concert_date DESC")
        return [(row[0], convert_to_concert(row)) for row in cursor.fetchall()]


def get_concert(concert_id: int) -> tuple[int, Concert] | None:
    """Return a concert by ID, or None if it does not exist."""

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            "SELECT * FROM concerts WHERE id = ?",
            (concert_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None
        return row[0], convert_to_concert(row)


def get_cities():
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT DISTINCT city
            FROM concerts
            WHERE city IS NOT NULL
                AND TRIM(city) != ''
            ORDER BY city COLLATE NOCASE
            """
        )

        return [row[0] for row in cursor.fetchall()]


def get_institutions():
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT DISTINCT institution
            FROM concerts
            WHERE institution IS NOT NULL
                AND TRIM(institution) != ''
            ORDER BY institution COLLATE NOCASE
            """
        )

        return [row[0] for row in cursor.fetchall()]


def get_latest_concerts(limit: int = 10) -> list[tuple[int, Concert]]:
    """Return the concerts with the latest dates."""

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT * FROM concerts
            ORDER BY concert_date DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [(row[0], convert_to_concert(row)) for row in cursor.fetchall()]


def update_concert(
    concert_id: int,
    concert: Concert,
) -> bool:
    """Update a concert and return whether it existed."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
            UPDATE concerts
            SET
                concert_date = ?,
                city = ?,
                institution = ?,
                title = ?,
                price = ?,
                typology = ?,
                subtypology = ?,
                program = ?,
                comment = ?
            WHERE id = ?
            """,
            (
                concert.date,
                concert.city,
                concert.institution,
                concert.title,
                concert.price,
                concert.typology,
                concert.subtypology,
                concert.program,
                concert.comment,
                concert_id,
            ),
        )

        return cursor.rowcount > 0


def delete_concert(concert_id: int) -> bool:
    """Delete a concert and return whether it existed."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute("DELETE FROM concerts WHERE id = ?", (concert_id,))

        connection.commit()

        return cursor.rowcount > 0


def add_future_concert(concert: Concert) -> int:
    """Insert a future concert and return its ID."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
            INSERT INTO future_concerts (
                concert_date, city, institution, title, price, typology, subtypology, program, comment
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                concert.date,
                concert.city,
                concert.institution,
                concert.title,
                concert.price,
                concert.typology,
                concert.subtypology,
                concert.program,
                concert.comment,
            ),
        )

        return cursor.lastrowid


def get_future_concerts() -> list[tuple[int, Concert]]:
    """Return all future concerts, ordered by date."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "SELECT * FROM future_concerts ORDER BY concert_date ASC, id ASC"
        )

        return [(row[0], convert_to_concert(row)) for row in cursor.fetchall()]


def get_overdue_future_concerts(today: str) -> list[tuple[int, Concert]]:
    """Return future concerts whose date is in the past."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
            SELECT * FROM future_concerts
            WHERE concert_date < ?
            ORDER BY concert_date ASC, id ASC
            """,
            (today,),
        )

        return [(row[0], convert_to_concert(row)) for row in cursor.fetchall()]


def update_future_concert(concert_id: int, concert: Concert) -> bool:
    """Update a future concert."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
            UPDATE future_concerts
            SET
                concert_date = ?,
                city = ?,
                institution = ?,
                title = ?,
                price = ?,
                typology = ?,
                subtypology = ?,
                program = ?,
                comment = ?
            WHERE id = ?
            """,
            (
                concert.date,
                concert.city,
                concert.institution,
                concert.title,
                concert.price,
                concert.typology,
                concert.subtypology,
                concert.program,
                concert.comment,
                concert_id,
            ),
        )

        return cursor.rowcount > 0


def delete_future_concert(concert_id: int) -> bool:
    """Delete a future concert."""

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "DELETE FROM future_concerts WHERE id = ?",
            (concert_id,),
        )

        return cursor.rowcount > 0


def move_future_concerts(concert_ids: list[int]) -> int:
    """Move selected future concerts into the official archive."""

    if not concert_ids:
        return 0

    placeholders = ", ".join("?" for _ in concert_ids)

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            f"""
            INSERT INTO concerts (concert_date, city, institution, title, price, typology, subtypology, program, comment)
            SELECT
                concert_date, city, institution, title, price, typology, subtypology, program, comment
            FROM future_concerts
            WHERE id IN ({placeholders})
            """,
            concert_ids,
        )

        moved_count = cursor.rowcount

        connection.execute(
            f"DELETE FROM future_concerts WHERE id IN ({placeholders})",
            concert_ids,
        )

        return moved_count
