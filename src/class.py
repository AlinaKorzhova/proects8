import psycopg2
from config import db_config


class DBManager:
    """Класс для работы с базой данных PostgreSQL."""

    def __init__(self):
        self._connection = psycopg2.connect(**db_config)

    def _execute_query(self, query: str, params: tuple = ()) -> list:
        """Выполняет SQL-запрос и возвращает список строк-кортежей."""
        with self._connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()

    def get_countries_and_aeroplanes_count(self) -> list:
        """Список всех стран и количество самолётов в их воздушных пространствах."""
        query = """
            SELECT c.name, COUNT(ica) AS aeroplanes_count
            FROM countries c
            LEFT JOIN airplanes a ON a.country_id = c.country_id
            GROUP BY c.name
            ORDER BY aeroplanes_count DESC;
        """
        return self._execute_query(query)

    def get_all_aeroplanes(self) -> list:
        """Список всех воздушных судов."""
        query = "SELECT * FROM airplanes;"
        return self._execute_query(query)

    def get_avg_speed(self) -> float:
        """Средняя скорость по самолётам."""
        query = "SELECT AVG(velocity) FROM airplanes;"
        result = self._execute_query(query)
        # AVG вернёт None, если в базе нет ни одного самолёта
        return float(result[0][0]) if result[0][0] is not None else 0.0

    def get_aeroplanes_with_higher_speed(self) -> list:
        """Список самолётов, скорость которых выше средней."""
        query = """
            SELECT * FROM airplanes
            WHERE velocity > (SELECT AVG(velocity) FROM airplanes);
        """
        return self._execute_query(query)

    def get_aeroplanes_with_keyword(self, keyword: str) -> list:
        """Список самолётов, в позывном которых содержатся переданные символы.

        Пример: keyword='ACA' — самолёты авиакомпании Air Canada.
        """
        query = """
            SELECT * FROM airplanes
            WHERE callsign ILIKE %s;
        """
        return self._execute_query(query, (f"%{keyword}%",))


if __name__ == "__main__":
    db = DBManager()

    print("Страны и количество самолётов:")
    for name, count in db.get_countries_and_aeroplanes_count():
        print(f"{name}: {count}")

    print(f"\nСредняя скорость: {db.get_avg_speed():.2f}")

    print("\nСамолёты со скоростью выше средней:")
    for plane in db.get_aeroplanes_with_higher_speed():
        print(plane)

    print("\nСамолёты с позывным, содержащим 'ACA':")
    for plane in db.get_aeroplanes_with_keyword("ACA"):
        print(plane)