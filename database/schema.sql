CREATE TABLE IF NOT EXISTS concerts (
    id INTEGER PRIMARY KEY,
    concert_date TEXT NOT NULL,
    city TEXT,
    institution TEXT,
    title TEXT NOT NULL,
    price REAL,
    typology TEXT,
    subtypology TEXT,
    program TEXT,
    comment TEXT
);

CREATE TABLE IF NOT EXISTS future_concerts (
    id INTEGER PRIMARY KEY,
    concert_date TEXT NOT NULL,
    city TEXT,
    institution TEXT,
    title TEXT NOT NULL,
    price REAL,
    typology TEXT,
    subtypology TEXT,
    program TEXT,
    comment TEXT
);

CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY,
    location TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trip_expenses (
    id INTEGER PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    FOREIGN KEY (trip_id) REFERENCES trips(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_trip_expenses_trip_id
ON trip_expenses(trip_id)
