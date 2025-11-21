import csv
import mysql.connector
from datetime import datetime, date
from collections import defaultdict

# Definir el archivo de entrada
input_file = 'I:/VISION/A_USEIK.TXT'

# Lista para almacenar los datos procesados
data = []

# Diccionario para agrupar los datos por SKU
grouped_data = defaultdict(lambda: {
    'material': '',
    'capa': '',
    'base': 0.0,
    'tipo': '',
    'cantidad_total': 0.0,
    'costo_total': 0.0
})

# Conectar a la base de datos
try:
    connection = mysql.connector.connect(
        host='autorack.proxy.rlwy.net',
        port=22723,
        user='root',
        password='zsulNCCrYFSfBqIxwwIXIKqLQKFJWwbw',
        database='railway'
    )
    cursor = connection.cursor()
    
    with open(input_file, 'r', newline='', encoding='utf-8') as original_file:
        reader = csv.reader(original_file, delimiter='\t')
        next(reader, None)  # Omitir la primera fila (encabezados)
        
        # Leer cada línea del archivo
        for row in reader:
            if row and row[0].strip():
                try:
                    # Extraer datos de cada columna
                    material = row[0].strip() if row[0].strip() else None
                    capa = row[1].strip() if row[1].strip() else None
                    sku = row[3].strip()
                    base = float(row[4]) if row[4].strip() else 0.0
                    tipo_original = row[7].strip()
                    cantidad = float(row[9]) if row[9].strip() else 0.0
                    costo = float(row[6]) if row[6].strip() else 0.0
                    
                    # Ignorar registros con material H67 sin SKU
                    if not sku and material == 'H67':
                        continue
                    
                    # Asignar SKU específico si está vacío y cumple condiciones
                    if not sku and material == 'H53':
                        if base == 3.25:
                            sku = '0011476876'
                        elif base == 1.25:
                            sku = '0011476850'
                    
                    # Procesar tipo: ST28 se mantiene, todo lo demás se convierte a SV
                    tipo = 'ST28' if tipo_original == 'ST28' else 'SV'
                    
                    # Agrupar por SKU
                    if sku in grouped_data:
                        # Sumar cantidad y costo
                        grouped_data[sku]['cantidad_total'] += cantidad
                        grouped_data[sku]['costo_total'] += costo
                    else:
                        # Primer registro para este SKU
                        grouped_data[sku] = {
                            'material': material,
                            'capa': capa,
                            'base': base,
                            'tipo': tipo,
                            'cantidad_total': cantidad,
                            'costo_total': costo
                        }
                    
                except ValueError as e:
                    print(f"Error procesando la fila: {row}. Error: {e}")
    
    # Calcular fecha del último día del mes anterior
    today = date.today()
    if today.month == 1:
        last_month_year = today.year - 1
        last_month = 12
    else:
        last_month_year = today.year
        last_month = today.month - 1
    
    # Obtener el último día del mes anterior
    if last_month in [1, 3, 5, 7, 8, 10, 12]:
        last_day = 31
    elif last_month in [4, 6, 9, 11]:
        last_day = 30
    else:  # Febrero
        if last_month_year % 4 == 0 and (last_month_year % 100 != 0 or last_month_year % 400 == 0):
            last_day = 29
        else:
            last_day = 28
    
    fecha = date(last_month_year, last_month, last_day)
    
    # Insertar los datos en MySQL
    try:
        for sku, data_item in grouped_data.items():
            insert_command = """
            INSERT INTO consumo_materiales (Material, Capa, SKU, Base, Tipo, Cantidad, Costo, Fecha)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_command, (
                data_item['material'],
                data_item['capa'],
                sku,
                data_item['base'],
                data_item['tipo'],
                round(data_item['cantidad_total'], 2),
                round(data_item['costo_total'], 2),
                fecha
            ))
        connection.commit()
    except mysql.connector.Error as err:
        print("Error al ejecutar el comando SQL:", err)
        connection.rollback()
    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'connection' in locals() and connection.is_connected():
            connection.close()
    
    print("Carga de datos completada.")
    
except mysql.connector.Error as err:
    print("Error al conectar a la base de datos:", err)

finally:
    if 'cursor' in locals() and cursor:
        cursor.close()
    if 'connection' in locals() and connection.is_connected():
        connection.close()