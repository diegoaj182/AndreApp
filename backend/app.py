# backend/app.py
import os
import sqlite3
import json
import gzip
import shutil
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3
from botocore.exceptions import NoCredentialsError, ClientError
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Inicializar la aplicación Flask
app = Flask(__name__)

# Permitir peticiones desde cualquier frontend (importante para desarrollo local y EC2)
CORS(app)

# --- Configuración de la Base de Datos ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'instance', 'movements.db')

# --- Configuración de AWS S3 ---
AWS_BUCKET_NAME = os.getenv('AWS_BUCKET_NAME')
AWS_REGION = os.getenv('AWS_DEFAULT_REGION')

def get_db_connection():
    """Abre una conexión segura a la base de datos SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acceder a las columnas por nombre
    return conn

def backup_to_s3():
    """
    Comprime el archivo movements.db y lo sube al bucket S3.
    Retorna True si fue exitoso, False en caso contrario.
    """
    try:
        # 1. Definir rutas de archivos
        db_file_path = DB_PATH
        # Nombre del archivo comprimido: backups/movements_YYYYMMDD_HHMMSS.db.gz
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        gz_file_name = f"backups/movements_{timestamp}.db.gz"
        gz_file_path = os.path.join(BASE_DIR, gz_file_name)

        # 2. Crear la carpeta backups si no existe
        os.makedirs(os.path.join(BASE_DIR, 'backups'), exist_ok=True)

        # 3. Comprimir el archivo .db a .db.gz
        with open(db_file_path, 'rb') as f_in:
            with gzip.open(gz_file_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)

        print(f"📦 Backup comprimido creado: {gz_file_path}")

        # 4. Conectar a S3 y subir el archivo
        s3_client = boto3.client(
            's3',
            region_name=AWS_REGION
            # Las credenciales se toman automáticamente de las variables de entorno
        )

        s3_client.upload_file(gz_file_path, AWS_BUCKET_NAME, gz_file_name)
        print(f"✅ Backup subido exitosamente a S3: s3://{AWS_BUCKET_NAME}/{gz_file_name}")

        # 5. Limpiar: eliminar el archivo comprimido local
        os.remove(gz_file_path)

        return True

    except (NoCredentialsError, ClientError) as e:
        print(f"❌ Error de credenciales o cliente S3: {e}")
        return False
    except FileNotFoundError:
        print(f"❌ Archivo de base de datos no encontrado para backup: {DB_PATH}")
        return False
    except Exception as e:
        print(f"❌ Error inesperado durante el backup a S3: {e}")
        return False

# --- ENDPOINTS DE LA API ---

@app.route('/movements', methods=['POST'])
def add_movement():
    """
    Registra un nuevo gasto o ingreso.
    Espera un JSON: {"type": "ingreso/egreso", "category": "...", "amount": 100.0, "date": "YYYY-MM-DD"}
    """
    try:
        # Obtener los datos del cuerpo de la petición (JSON)
        data = request.get_json()

        # Validaciones básicas
        if not data:
            return jsonify({"status": "error", "message": "No se recibieron datos"}), 400

        required_fields = ['type', 'category', 'amount', 'date']
        for field in required_fields:
            if field not in data:
                return jsonify({"status": "error", "message": f"Falta el campo: {field}"}), 400

        # Validar que 'type' sea correcto
        if data['type'] not in ['ingreso', 'egreso']:
            return jsonify({"status": "error", "message": "El tipo debe ser 'ingreso' o 'egreso'"}), 400

        # Validar que el monto sea un número positivo
        try:
            amount = float(data['amount'])
            if amount <= 0:
                return jsonify({"status": "error", "message": "El monto debe ser un número positivo"}), 400
        except ValueError:
            return jsonify({"status": "error", "message": "El monto debe ser un número válido"}), 400

        # Insertar en la base de datos
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO movements (type, category, amount, date)
            VALUES (?, ?, ?, ?)
        ''', (data['type'], data['category'], amount, data['date']))
        conn.commit()

        # Obtener el ID del nuevo movimiento
        new_id = cursor.lastrowid
        conn.close()

        return jsonify({
            "status": "success",
            "message": "Movimiento agregado correctamente",
            "data": {"id": new_id}
        }), 201

    except sqlite3.Error as e:
        return jsonify({"status": "error", "message": f"Error de base de datos: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error inesperado: {str(e)}"}), 500

@app.route('/movements', methods=['GET'])
def get_movements():
    """
    Retorna todos los movimientos. Soporta filtro opcional por mes con ?month=YYYY-MM
    """
    try:
        month_filter = request.args.get('month')
        conn = get_db_connection()
        cursor = conn.cursor()

        if month_filter:
            # Filtra movimientos que empiecen con el año-mes dado (YYYY-MM)
            cursor.execute('''
                SELECT * FROM movements WHERE date LIKE ? ORDER BY date DESC, id DESC
            ''', (f"{month_filter}%",))
        else:
            cursor.execute('SELECT * FROM movements ORDER BY date DESC, id DESC')

        movements = cursor.fetchall()
        conn.close()

        # Convertir los resultados (objetos Row) a una lista de diccionarios
        movements_list = [dict(movement) for movement in movements]

        return jsonify({
            "status": "success",
            "data": movements_list
        }), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/movements/last', methods=['DELETE'])
def delete_last_movement():
    """Elimina el último movimiento registrado (el de mayor ID)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Primero, obtener el ID del último movimiento
        cursor.execute('SELECT MAX(id) as last_id FROM movements')
        result = cursor.fetchone()
        last_id = result['last_id']

        if last_id is None:
            conn.close()
            return jsonify({"status": "error", "message": "No hay movimientos para eliminar"}), 404

        # Eliminar el movimiento con ese ID
        cursor.execute('DELETE FROM movements WHERE id = ?', (last_id,))
        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": f"Último movimiento (ID: {last_id}) eliminado correctamente"
        }), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/movements', methods=['DELETE'])
def delete_all_movements():
    """Elimina TODOS los movimientos. Primero hace un backup en S3."""
    try:
        # --- LLAMAR AL BACKUP ANTES DE BORRAR ---
        backup_success = backup_to_s3()
        if not backup_success:
            # No fallamos el endpoint si el backup falla, solo advertimos
            print("⚠️ Advertencia: No se pudo crear el backup en S3, pero se continuará con el borrado.")

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM movements')
        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": "Todos los movimientos han sido eliminados. Backup creado en S3."
        }), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/balance', methods=['GET'])
def get_balance():
    """Retorna el saldo total (suma de ingresos menos suma de egresos)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Sumar todos los ingresos
        cursor.execute('SELECT SUM(amount) as total FROM movements WHERE type = "ingreso"')
        ingresos = cursor.fetchone()['total'] or 0.0

        # Sumar todos los egresos
        cursor.execute('SELECT SUM(amount) as total FROM movements WHERE type = "egreso"')
        egresos = cursor.fetchone()['total'] or 0.0

        conn.close()

        balance = ingresos - egresos

        return jsonify({
            "status": "success",
            "data": {
                "balance": balance,
                "ingresos": ingresos,
                "egresos": egresos
            }
        }), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Punto de entrada para ejecutar la aplicación directamente
if __name__ == '__main__':
    # Ejecuta el servidor en el puerto 5000, con debug=True para ver errores fácilmente
    # host='0.0.0.0' permite conexiones desde cualquier IP (necesario para EC2)
    app.run(debug=True, host='0.0.0.0', port=5000)