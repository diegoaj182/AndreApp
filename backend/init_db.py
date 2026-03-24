# backend/init_db.py
import sqlite3
import os

# Define la ruta donde se guardará la base de datos.
DB_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'movements.db')

def init_database():
    """Crea la carpeta instance y la tabla movements si no existen."""
    # 1. Asegurar que la carpeta 'instance' existe
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    print(f"📁 Carpeta de base de datos lista en: {os.path.dirname(DB_PATH)}")

    # 2. Conectar a la base de datos (la crea si no existe)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # 3. Ejecutar el comando SQL para crear la tabla
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL CHECK(type IN ('ingreso', 'egreso')),
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    date TEXT NOT NULL
                )
            ''')
            print("✅ Tabla 'movements' creada/verificada exitosamente.")
    except sqlite3.Error as e:
        print(f"❌ Error al inicializar la base de datos: {e}")

if __name__ == '__main__':
    init_database()