import csv
from datetime import datetime, timedelta
import mysql.connector
# Función para conectarse a la base de datos
def connect_to_database():
    try:
        connection = mysql.connector.connect(
            host='autorack.proxy.rlwy.net',
            port=22723,
            user='root',
            password='zsulNCCrYFSfBqIxwwIXIKqLQKFJWwbw',
            database='railway'
        )
        connection.autocommit = True
        print("Conexión exitosa a la base de datos.")
        return connection
    except mysql.connector.Error as err:
        print(f"Error al conectar a la base de datos: {err}")
        return None
# Función para calcular la fecha del último día del mes anterior
def get_last_day_previous_month():
    today = datetime.today()
    first_day_this_month = today.replace(day=1)
    last_day_previous_month = first_day_this_month - timedelta(days=1)
    return last_day_previous_month.date()
# Función para insertar los totales en la tabla "costos_mensuales"
def insert_totals(cursor, fecha, suma_cost, suma_cost_merm):
    try:
        sql_insert = """
        INSERT INTO costos_mensuales (fecha, suma_cost, suma_cost_merm)
        VALUES (%s, %s, %s)
        """
        cursor.execute(sql_insert, (fecha, suma_cost, suma_cost_merm))
        print("Datos de totales insertados correctamente.")
    except mysql.connector.Error as err:
        print(f"Error al insertar datos en la base de datos: {err}")
# Función para procesar el archivo y calcular las sumas
def process_file(input_file):
    suma_cost = 0.0
    suma_cost_merm = 0.0
    try:
        with open(input_file, 'r', encoding='utf-8') as file:
            reader = csv.reader(file, delimiter='\t')
            # Saltar el encabezado
            next(reader)
            for row in reader:
                # Validar que la fila tenga al menos 3 columnas (MAT, COST, COST+MARMA)
                if len(row) >= 3:
                    try:
                        # Convertir los valores numéricos (se asume que COST y COST+MARMA son numéricos)
                        cost = float(row[1])
                        cost_merm = float(row[2])
                        suma_cost += cost
                        suma_cost_merm += cost_merm
                    except ValueError as e:
                        print(f"Error al convertir a número en la fila: {row} - {e}")
                else:
                    print(f"Fila inválida (columnas insuficientes): {row}")
        return suma_cost, suma_cost_merm
    except Exception as e:
        print(f"Error al procesar el archivo: {e}")
        return None, None
# Función principal
def main():
    input_file = 'I:/VISION/A_INKMAT.TXT'
    # Procesar el archivo para calcular las sumas
    suma_cost, suma_cost_merm = process_file(input_file)
    
    if suma_cost is None or suma_cost_merm is None:
        print("No se pudieron procesar los datos del archivo.")
        return
    # Obtener la fecha del último día del mes anterior
    fecha = get_last_day_previous_month()
    print(f"Fecha a insertar: {fecha}")
    print(f"Suma de COST: {suma_cost}")
    print(f"Suma de COST+MARMA: {suma_cost_merm}")
    # Conectar a la base de datos
    connection = connect_to_database()
    if connection:
        cursor = connection.cursor()
        insert_totals(cursor, fecha, suma_cost, suma_cost_merm)
        cursor.close()
        connection.close()
        print("Conexión cerrada.")
if __name__ == "__main__":
    main()