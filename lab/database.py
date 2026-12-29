"""Independent SQLite replay plus a real bounded writer-lock experiment."""
from contextlib import closing
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import time

SQL = Path(__file__).with_name("replay.sql").read_text()


def experiment(fault=True):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "replay.db"
        with closing(sqlite3.connect(path)) as a, closing(sqlite3.connect(path, timeout=.2)) as b:
            a.executescript(SQL)
            if fault:
                a.execute("BEGIN IMMEDIATE")
            try:
                started = time.monotonic()
                b.execute("INSERT INTO deliveries VALUES(2,2) ON CONFLICT(key) DO NOTHING")
                b.commit()
                print("second writer admitted")
            except sqlite3.OperationalError as error:
                if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                    raise
                print(f"second writer blocked: SQLite busy after {time.monotonic()-started:.2f}s")
            finally:
                a.rollback()
            try:
                b.execute("INSERT INTO deliveries VALUES(2,99) ON CONFLICT(key) DO NOTHING")
            except sqlite3.IntegrityError as error:
                print(error)
                b.rollback()
            print("rows, total:", b.execute("SELECT count(*), sum(amount) FROM deliveries").fetchone())


if __name__ == "__main__":
    import sys

    experiment("--clear" not in sys.argv)
