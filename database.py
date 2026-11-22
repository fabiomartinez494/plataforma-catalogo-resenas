import sqlite3

def get_connection():
    conn = sqlite3.connect("catalogo.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    with open("schema.sql", "r", encoding="utf-8") as archivo:
        conn.executescript(archivo.read())
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Listo: base de datos creada con los 3 registros.")