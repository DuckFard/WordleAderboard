import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, 'wordle.db')

CREATE_TABLE_SQL = '''CREATE TABLE IF NOT EXISTS scores
                     (user_id INTEGER PRIMARY KEY, username TEXT,
                      games_won INTEGER DEFAULT 0, games_failed INTEGER DEFAULT 0,
                      total_guesses INTEGER DEFAULT 0, total_points INTEGER DEFAULT 0)'''


def _is_corrupt_db_error(exc):
    return 'file is not a database' in str(exc).lower()


def _backup_corrupt_db():
    if not os.path.exists(DB_NAME):
        return None

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_name = f'wordle.corrupt.{timestamp}.db'
    backup_path = os.path.join(BASE_DIR, backup_name)
    os.replace(DB_NAME, backup_path)
    return backup_path


def _create_schema():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(CREATE_TABLE_SQL)


def _recover_corrupt_db(exc):
    if not _is_corrupt_db_error(exc):
        raise exc

    try:
        backup_path = _backup_corrupt_db()
        if backup_path:
            print(f'Corrupt database detected. Backed up to: {backup_path}')
    except PermissionError as perm_exc:
        raise RuntimeError(
            'wordle.db is locked by another process. Close apps using it and restart the bot.'
        ) from perm_exc

    _create_schema()

def init_db():
    try:
        _create_schema()
    except sqlite3.DatabaseError as exc:
        _recover_corrupt_db(exc)

def update_score(user_id, username, result):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT OR IGNORE INTO scores (user_id, username) VALUES (?, ?)', (user_id, username))

            if result['is_win']:
                cursor.execute('''UPDATE scores SET games_won = games_won + 1,
                                 total_guesses = total_guesses + ?, total_points = total_points + ?,
                                 username = ? WHERE user_id = ?''',
                               (result['guesses'], result['points'], username, user_id))
            else:
                cursor.execute('UPDATE scores SET games_failed = games_failed + 1, username = ? WHERE user_id = ?',
                               (username, user_id))
    except sqlite3.DatabaseError as exc:
        _recover_corrupt_db(exc)
        # Retry once against the recreated DB.
        update_score(user_id, username, result)


def get_leaderboard(limit=10):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT username, games_won, games_failed, total_points
                   FROM scores
                   ORDER BY total_points DESC, games_won DESC, total_guesses ASC
                   LIMIT ?''',
                (limit,),
            )
            return cursor.fetchall()
    except sqlite3.DatabaseError as exc:
        _recover_corrupt_db(exc)
        return []