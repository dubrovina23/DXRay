"""DXRay demo: journal and image identifiers, using synthetic data only."""
import re
import sqlite3


class Journal:
    def __init__(self, database=":memory:"):
        self.db = sqlite3.connect(database)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY,
                request_id TEXT NOT NULL UNIQUE,
                serial TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id INTEGER NOT NULL REFERENCES entries(id),
                filename TEXT UNIQUE
            );
        """)

    def register(self, request_id: str, serial: str) -> int:
        """Repeat submissions must not create a second journal entry."""
        if not all(isinstance(s, str) and s.strip() for s in (request_id, serial)):
            raise ValueError("Expected non-empty text")
        with self.db:
            self.db.execute(
                "INSERT INTO entries(request_id, serial) VALUES (?, ?) "
                "ON CONFLICT(request_id) DO NOTHING", (request_id, serial)
            )
            entry_id, original = self.db.execute(
                "SELECT id, serial FROM entries WHERE request_id = ?", (request_id,)
            ).fetchone()
            if original != serial:
                raise ValueError("Request ID reused with different data")
            return entry_id

    def reserve(self, entry_id: int) -> str:
        with self.db:
            row = self.db.execute(
                "INSERT INTO images(entry_id) VALUES (?)", (entry_id,)
            )
            return f"IMG-{row.lastrowid:06d}"

    def receive(self, filename: str) -> None:
        """Simulate an archive event. No real file is read."""
        match = re.fullmatch(r"IMG-([0-9]{6,18})\.tif", filename)
        if not match:
            raise ValueError("Invalid image name")
        number = int(match[1])
        if filename != f"IMG-{number:06d}.tif":
            raise ValueError("Non-canonical image name")
        with self.db:
            row = self.db.execute(
                "UPDATE images SET filename = ? WHERE id = ?", (filename, number)
            )
            if row.rowcount != 1:
                raise LookupError("Unknown reservation")

    def report(self):
        return self.db.execute("""
            SELECT e.serial, i.id, i.filename
            FROM images AS i JOIN entries AS e ON e.id = i.entry_id
            ORDER BY i.id
        """).fetchall()


if __name__ == "__main__":
    journal = Journal()
    try:
        a = journal.reserve(journal.register("demo-a", "000012"))
        b = journal.reserve(journal.register("demo-b", "B-007"))
        for image in (b, a):
            journal.receive(image + ".tif")
            print(f"Received {image}.tif")
            for serial, number, filename in journal.report():
                print(f"  {serial} | IMG-{number:06d} | {filename or 'reserved'}")
    finally:
        journal.db.close()
