import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, 'wordle.db')

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS scores
                     (user_id INTEGER PRIMARY KEY, username TEXT, 
                      games_won INTEGER DEFAULT 0, games_failed INTEGER DEFAULT 0,
                      total_guesses INTEGER DEFAULT 0, total_points INTEGER DEFAULT 0)''')

def update_score(user_id, username, result):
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


def get_leaderboard(limit=10):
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