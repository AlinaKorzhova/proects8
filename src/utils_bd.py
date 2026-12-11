import psycopg2
from config import db_config
from src.api import NominationApi, OpenskyApi

# Список стран для наполнения базы — замени на нужные тебе
countries = ["Russia", "Germany", "France", "Spain", "Italy"]


def create_database(dbname):
    # autocommit нужно включать ДО запросов DROP/CREATE:
    # эти команды нельзя выполнить внутри транзакции
    conn = psycopg2.connect(dbname="postgres", **db_config)
    conn.autocommit = True
    cursor = conn.cursor()

    cursor.execute(f"DROP DATABASE IF EXISTS {dbname}")
    cursor.execute(f"CREATE DATABASE {dbname}")

    cursor.close()
    conn.close()


def create_tables(dbname):
    with psycopg2.connect(dbname=dbname, **db_config) as conn:
        with conn.cursor() as cursor:
            # Порядок важен: сначала таблица с внешним ключом
            cursor.execute("DROP TABLE IF EXISTS airplanes")
            cursor.execute("DROP TABLE IF EXISTS countries")

            cursor.execute("""CREATE TABLE countries (
                country_id serial PRIMARY KEY,
                name varchar(100) NOT NULL UNIQUE
            )""")

            cursor.execute("""CREATE TABLE airplanes (
                ica varchar(100) PRIMARY KEY,
                country_id int,
                callsign varchar(100),
                altitude int,
                on_ground bool,
                velocity numeric
            )""")

            cursor.execute("""ALTER TABLE airplanes
                ADD CONSTRAINT fk_airplanes_countries
                FOREIGN KEY(country_id) REFERENCES countries(country_id)""")

    conn.close()


def insert_data(dbname):
    with psycopg2.connect(dbname=dbname, **db_config) as conn:
        with conn.cursor() as cursor:
            for country in countries:
                # ON CONFLICT — защита от дублей, если country уникальный
                cursor.execute(
                    """INSERT INTO countries (name)
                       VALUES (%s)
                       ON CONFLICT (name) DO NOTHING""",
                    (country,),
                )

                # Получаем id страны, чтобы записать его в airplanes
                cursor.execute(
                    "SELECT country_id FROM countries WHERE name = %s",
                    (country,),
                )
                country_id = cursor.fetchone()[0]

                # Координаты страны по её названию
                nm_api = NominationApi(country)
                coords = nm_api.get_data()

                # Самолёты в воздушном пространстве этой страны
                opensky_api = OpenskyApi(coords)
                airplanes = opensky_api.get_data()

                for airplane in airplanes:
                    cursor.execute(
                        """INSERT INTO airplanes
                           (ica, country_id, callsign, altitude, on_ground, velocity)
                           VALUES (%s, %s, %s, %s, %s, %s)
                           ON CONFLICT (ica) DO NOTHING""",
                        (
                            airplane["ica"],
                            country_id,
                            airplane["callsign"] if airplane["callsign"] else None,
                            airplane["altitude"],
                            airplane["on_ground"],
                            airplane["velocity"],
                        ),
                    )

    conn.close()


db_name = "postgres"
create_tables(db_name)
insert_data(db_name)
