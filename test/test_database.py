import sqlite3

import pytest

from database import database
from database.Concert import Concert
from database.Trip import Trip, TripExpense


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """Create an isolated DB for each test."""

    database_path = tmp_path / "concerti_test.db"

    # Initialize the temporary DB
    database.initialize_database(database_path)

    # Use the temprary DB for all test operations
    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    monkeypatch.setattr(database, "get_connection", get_test_connection)

    return database_path


def test_add_get_concert(test_database):
    """Test inserting and retrieving a concert."""

    concert = Concert(
        date="2026-11-12",
        title="Test",
        institution="Teatro",
        price=35.0,
        typology="Concerto",
        subtypology="Sinfonico",
        program="Programma",
        comment="Commento",
    )

    concert_id = database.add_concert(concert)

    stored_id, stored_concert = database.get_concert(concert_id)

    assert stored_id == concert_id
    assert stored_concert == concert


def test_add_concert_rollback(test_database):
    """Test inserting a wrong item in the DB."""

    concert = Concert(
        date="2026-11-12",
        title=None,
    )

    with pytest.raises(sqlite3.IntegrityError):
        database.add_concert(concert)

    assert database.get_concerts() == []


def test_get_concerts(test_database):
    """Test retrieving all concerts."""

    concert_1 = Concert(date="2026-11-12", title="Test 1", institution="Teatro")

    concert_2 = Concert(
        date="2026-11-11",
        title="Test 2",
        price=10.0,
    )

    concert_id_1 = database.add_concert(concert_1)
    concert_id_2 = database.add_concert(concert_2)

    concerts = database.get_concerts()

    assert concerts == [
        (concert_id_1, concert_1),
        (concert_id_2, concert_2),
    ]


def test_update_concert(test_database):
    """Test updating an existing concert in the DB."""

    concert = Concert(
        date="2026-11-12",
        title="Test",
        price=35.0,
    )

    concert_id = database.add_concert(concert)

    updated_concert = Concert(
        date="2026-11-11",
        title="Test aggiornato",
        institution="Teatro",
    )

    update_result = database.update_concert(concert_id, updated_concert)

    assert update_result == True
    assert database.get_concert(concert_id) == (concert_id, updated_concert)


def test_delete_concert(test_database):
    """Test deleting an existing concert from the DB."""

    concert = Concert(
        date="2026-11-12",
        title="Test",
    )

    concert_id = database.add_concert(concert)

    delete_result = database.delete_concert(concert_id)

    assert delete_result == True
    assert database.get_concert(concert_id) is None


def test_update_delete_of_nonexisting_concerts(test_database):
    """TEst updating and deleting a non existing concert in the DB."""

    concert_id = 100

    assert database.get_concert(concert_id) is None
    assert (
        database.update_concert(
            concert_id,
            Concert(
                date="2026-11-12",
                title="Test",
            ),
        )
        is False
    )
    assert database.delete_concert(concert_id) is False


def test_add_get_future_concert(test_database):
    """Test inserting and retrieving a future concert."""

    concert = Concert(
        date="2027-02-11",
        title="Don Giovanni",
        city="Milano",
        institution="Teatro alla Scala",
        price=10.0,
        typology="Opera",
    )

    concert_id = database.add_future_concert(concert)

    future_concerts = database.get_future_concerts()

    assert future_concerts == [(concert_id, concert)]


def test_get_future_concerts_ordered_by_date(test_database):
    """Test that future concerts are ordered by date."""

    concert_1 = Concert(date="2027-05-10", title="Concerto 1")
    concert_2 = Concert(date="2027-02-20", title="Concerto 2")

    id_1 = database.add_future_concert(concert_1)
    id_2 = database.add_future_concert(concert_2)

    assert database.get_future_concerts() == [
        (id_2, concert_2),
        (id_1, concert_1),
    ]


def test_get_overdue_future_concerts(test_database):
    """Test retrieving only future concerts with a past date."""

    past_concert = Concert(date="2026-12-01", title="Evento passato")
    today_concert = Concert(date="2026-12-10", title="Evento di oggi")
    future_concert = Concert(date="2027-01-15", title="Evento futuro")

    past_id = database.add_future_concert(past_concert)
    database.add_future_concert(today_concert)
    database.add_future_concert(future_concert)

    assert database.get_overdue_future_concerts("2026-12-10") == [
        (past_id, past_concert)
    ]


def test_update_future_concert(test_database):
    """Test updating a future concert."""

    concert = Concert(date="2027-02-11", title="Fidelio")
    concert_id = database.add_future_concert(concert)

    updated_concert = Concert(
        date="2027-02-18",
        title="Don Giovanni (aggiornato)",
        city="Milano",
    )

    assert database.update_future_concert(concert_id, updated_concert) is True
    assert database.get_future_concerts() == [(concert_id, updated_concert)]


def test_delete_future_concert(test_database):
    """Test deleting a future concert."""

    concert = Concert(date="2027-02-11", title="Don Giovanni")
    concert_id = database.add_future_concert(concert)

    assert database.delete_future_concert(concert_id) is True
    assert database.get_future_concerts() == []


def test_update_delete_nonexisting_future_concert(test_database):
    """Test updating and deleting a non-existing future concert."""

    concert = Concert(date="2027-02-11", title="Don Giovanni")

    assert database.update_future_concert(100, concert) is False
    assert database.delete_future_concert(100) is False


def test_move_future_concerts(test_database):
    """Test moving selected future concerts to the official archive."""

    concert_1 = Concert(
        date="2027-02-11",
        title="Don Giovanni",
        city="Milano",
    )
    concert_2 = Concert(
        date="2027-03-07",
        title="Salonen / Philharmonia Orchestra",
        city="Zurich",
    )
    concert_3 = Concert(
        date="2027-04-02",
        title="Il gallo d'oro",
        city="Berlin",
    )

    id_1 = database.add_future_concert(concert_1)
    id_2 = database.add_future_concert(concert_2)
    id_3 = database.add_future_concert(concert_3)

    moved_count = database.move_future_concerts([id_1, id_3])

    assert moved_count == 2

    official_concerts = database.get_concerts()
    assert len(official_concerts) == 2
    assert [concert for _, concert in official_concerts] == [
        concert_3,
        concert_1,
    ]

    assert database.get_future_concerts() == [
        (id_2, concert_2),
    ]


def test_move_empty_future_concerts(test_database):
    """Test moving an empty selection."""

    assert database.move_future_concerts([]) == 0
    assert database.get_concerts() == []
    assert database.get_future_concerts() == []


def test_save_and_get_trips(test_database):
    trip1 = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )
    trip2 = Trip(
        location="Munchen",
        start_date="2026-11-05",
        end_date="2026-11-08",
    )

    trip1_id = database.save_trip(None, trip1, [])
    trip2_id = database.save_trip(None, trip2, [])

    trips = database.get_trips()

    assert len(trips) == 2
    assert trips[0] == (trip2_id, trip2, 0, False)
    assert trips[1] == (trip1_id, trip1, 0, False)


def test_save_trip_with_expenses(test_database):
    trip = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )
    expenses = [
        TripExpense("Volo", 120.0),
        TripExpense("Hotel", 250.0),
    ]

    trip_id = database.save_trip(None, trip, expenses)

    trips = database.get_trips()

    assert len(trips) == 1
    assert trips[0] == (trip_id, trip, 370.0, True)


def test_update_trip_and_expenses(test_database):
    trip = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )
    expenses = [
        TripExpense("Volo", 120.0),
        TripExpense("Hotel", 250.0),
    ]

    trip_id = database.save_trip(None, trip, expenses)

    updated_trip = Trip(
        location="Paris",
        start_date="2026-10-10",
        end_date="2026-10-13",
    )
    updated_expenses = [
        TripExpense("Treno", 80.0),
        TripExpense("Hotel", 300.0),
    ]

    database.save_trip(trip_id, updated_trip, updated_expenses)

    trips = database.get_trips()
    saved_expenses = database.get_trip_expenses(trip_id)

    assert trips == [(trip_id, updated_trip, 380.0, True)]
    assert [expense for _, expense in saved_expenses] == updated_expenses


def test_save_trip_without_expenses(test_database):
    trip = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )

    trip_id = database.save_trip(None, trip, [])

    trips = database.get_trips()

    assert trips == [(trip_id, trip, 0, False)]
    assert database.get_trip_expenses(trip_id) == []


def test_save_trip_rollback_on_expense_error(test_database):
    trip = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )
    expenses = [TripExpense("Volo", 120.0)]

    trip_id = database.save_trip(None, trip, expenses)

    updated_trip = Trip(
        location="Paris",
        start_date="2026-10-10",
        end_date="2026-10-13",
    )
    invalid_expenses = [TripExpense(None, 100.0)]

    with pytest.raises(sqlite3.IntegrityError):
        database.save_trip(trip_id, updated_trip, invalid_expenses)

    trips = database.get_trips()
    saved_expenses = database.get_trip_expenses(trip_id)

    assert trips == [(trip_id, trip, 120.0, True)]
    assert [expense for _, expense in saved_expenses] == expenses


def test_delete_trip_with_expenses(test_database):
    trip = Trip(
        location="Berlin",
        start_date="2026-09-18",
        end_date="2026-09-20",
    )
    expenses = [TripExpense("Volo", 120.0)]

    trip_id = database.save_trip(None, trip, expenses)

    assert database.delete_trip(trip_id) is True
    assert database.get_trips() == []
    assert database.get_trip_expenses(trip_id) == []
