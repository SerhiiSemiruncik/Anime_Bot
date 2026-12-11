import sqlite3
from anime_bot.domain.entities import Anime, Genre, Episode


class SQLiteAnimeCatalogRepository:
    def __init__(self, database_path: str) -> None:
        self.database_path = database_path

    def get_or_create_anime(self, name: str) -> Anime:

        name = name.strip()
        if not name:
            raise ValueError("Anime name cannot be empty")

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            try:
                cursor.execute("SELECT id, name FROM anime WHERE name = ?", (name,))
                row = cursor.fetchone()
                if row:
                    anime_id, anime_name = row
                    return Anime(id=anime_id, name=anime_name, genres=())
                else:
                    cursor.execute("INSERT INTO anime (name) VALUES (?)", (name,))
                    anime_id = cursor.lastrowid
                    conn.commit()
                    return Anime(id=anime_id, name=name, genres=())
            except sqlite3.Error:
                raise

    def get_or_create_genre(self, name: str) -> Genre:

        name = name.strip()
        if not name:
            raise ValueError("Genre name cannot be empty")

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            try:
                cursor.execute("SELECT id, name "
                               "FROM genres "
                               "WHERE name = ?", (name,))
                row = cursor.fetchone()
                if row:
                    genre_id, genre_name = row
                    return Genre(id=genre_id, name=genre_name)
                else:
                    cursor.execute("INSERT INTO genres (name) "
                                   "VALUES (?)", (name,))
                    genre_id = cursor.lastrowid
                    conn.commit()
                    return Genre(id=genre_id, name=name)
            except sqlite3.Error:
                raise

    def add_genre_to_anime(self, anime_id: int, genre_id: int) -> None:

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            try:
                cursor.execute(
                    "INSERT OR IGNORE INTO anime_genres (anime_id, genre_id) VALUES (?, ?)",
                    (anime_id, genre_id),
                )
                conn.commit()
            except sqlite3.Error:
                raise

    def save_episode(
        self,
        anime_id: int,
        episode_number: int,
        telegram_channel_id: int,
        telegram_message_id: int,
    ) -> Episode:

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")

            cursor.execute(
                """
                INSERT OR IGNORE INTO episodes (
                    anime_id,
                    episode_number,
                    telegram_channel_id,
                    telegram_message_id
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    anime_id,
                    episode_number,
                    telegram_channel_id,
                    telegram_message_id,
                ),
            )
            conn.commit()

            cursor.execute(
                """
                SELECT
                    id,
                    anime_id,
                    episode_number,
                    telegram_channel_id,
                    telegram_message_id
                FROM episodes
                WHERE anime_id = ? AND episode_number = ?
                """,
                (anime_id, episode_number),
            )
            row = cursor.fetchone()

            episode = Episode(
                id=row[0],
                anime_id=row[1],
                episode_number=row[2],
                telegram_channel_id=row[3],
                telegram_message_id=row[4],
            )

            return episode

    def get_episodes_by_anime_id(self, anime_id: int) -> list[Episode]:

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    id,
                    anime_id,
                    episode_number,
                    telegram_channel_id,
                    telegram_message_id
                FROM episodes
                WHERE anime_id = ?
                ORDER BY episode_number ASC
                """,
                (anime_id,),
            )

            rows = cursor.fetchall()

            return [
                Episode(
                    id=row[0],
                    anime_id=row[1],
                    episode_number=row[2],
                    telegram_channel_id=row[3],
                    telegram_message_id=row[4],
                )
                for row in rows
            ]

    def get_episode_by_id(self, episode_id: int) -> Episode | None:

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, anime_id, episode_number, telegram_channel_id, telegram_message_id
                FROM episodes
                WHERE id = ?
                """,
            (episode_id, ),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return Episode(
                id=row[0],
                anime_id=row[1],
                episode_number=row[2],
                telegram_channel_id=row[3],
                telegram_message_id=row[4]
            )

    def get_anime_by_id(self, anime_id: int) -> Anime | None:

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT a.id, a.name, g.id, g.name
                FROM anime AS a
                LEFT JOIN anime_genres AS ag ON ag.anime_id = a.id
                LEFT JOIN genres AS g ON g.id = ag.genre_id
                WHERE a.id = ?
                ORDER BY g.name ASC
                """,
                (anime_id,),
            )

            rows = cursor.fetchall()

            if not rows:
                return None

            first_row = rows[0]

            genres = tuple(
                Genre(id=row[2], name=row[3])
                for row in rows
                if row[2] is not None
            )

            return Anime(
                id=first_row[0],
                name=first_row[1],
                genres=genres,
            )

    def search_anime_by_name(self, name: str) -> list[Anime]:
        name = name.strip()
        if not name:
            return []

        with sqlite3.connect(self.database_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT DISTINCT a.id, a.name
                FROM anime AS a
                WHERE LOWER(a.name) LIKE LOWER(?)
                ORDER BY a.name ASC
                """,
                (f"%{name}%",),
            )

            rows = cursor.fetchall()

            return [
                Anime(id=row[0], name=row[1], genres=())
                for row in rows
            ]

    def search_anime_by_genre(self, genre_name: str) -> list[Anime]:
        pass