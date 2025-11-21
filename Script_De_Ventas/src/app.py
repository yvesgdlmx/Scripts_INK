import csv
import re
import mysql.connector
from datetime import datetime
# Definir el archivo de entrada y salida
input_file = 'I:/VISION/A_INKREC.TXT'
output_file = 'C:/Users/Administrador/OneDrive - optimex.mx/Escritorio/TemporalesTab/A_INKREC_modificado.tab'
# Lista para almacenar los datos procesados
data = []
# Diccionario para almacenar los pacientes y sus fechas de envío
processed_patients = {}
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
                    # Remover el campo que siempre es "55555" (índice 1) para ajustar los índices
                    row.pop(1)
                    # Después de eliminar el índice 1, los campos quedan de la siguiente forma:
                    # 0: Patient
                    # 1: Lens Style
                    # 2: Lens Material
                    # 3: Lens Color
                    # 4: Lens Ordered
                    # 5: Lens Supplied
                    # 6: Lens Price
                    # 7: AR Coating
                    # 8: Mirror
                    # 9: Coatings Price
                    # 10: Tint
                    # 11: Tint Ordered
                    # 12: Tint Price
                    # 13: Job Type
                    # 14: Ship Date
                    # 15: TAT
                    # 16: Redo
                    # 17: Poder
                    # 18: Click Fee
                    # Procesar la fecha de envío (columna 14: Ship Date)
                    ship_date_str = row[14]
                    if re.match(r'\d{2}/\d{2}/\d{2}$', ship_date_str):
                        # Formato corto MM/DD/YY
                        ship_date = datetime.strptime(ship_date_str, '%m/%d/%y')
                        ship_date = ship_date.replace(year=datetime.now().year)
                    elif re.match(r'\d{2}/\d{2}/\d{4}$', ship_date_str):
                        # Formato largo MM/DD/YYYY
                        ship_date = datetime.strptime(ship_date_str, '%m/%d/%Y')
                    elif re.match(r'\d{2}-\d{2}-\d{4}$', ship_date_str):
                        # Formato largo con guiones MM-DD-YYYY
                        ship_date = datetime.strptime(ship_date_str, '%m-%d-%Y')
                    elif re.match(r'\d{2}-\d{2}-\d{2}$', ship_date_str):
                        # Formato corto con guiones MM-DD-YY
                        ship_date = datetime.strptime(ship_date_str, '%m-%d-%y')
                        ship_date = ship_date.replace(year=datetime.now().year)
                    else:
                        raise ValueError(f"Formato de fecha inválido: {ship_date_str}")
                    
                    ship_date_str = ship_date.strftime('%Y-%m-%d')
                    row[14] = ship_date_str
                    
                    patient_id = row[0]
                    tat = float(row[15])
                    poder = float(row[17])
                    
                    # Definir una variable booleana para determinar si se deben aplicar los descuentos (poner en 0)
                    # Si el valor absoluto de "poder" es mayor o igual a 12, no se aplican los descuentos.
                    apply_discount = True
                    if abs(poder) >= 12:
                        apply_discount = False
                    
                    # Si aplica descuento según el poder, se aplican las demás reglas
                    if apply_discount:
                        # Regla por TAT
                        if tat >= 5:
                            row[6] = '0'    # Lens Price
                            row[9] = '0'    # Coatings Price
                            row[12] = '0'   # Tint Price
                            row[18] = '0'   # Click Fee
                        
                        # Regla de paciente duplicado con fechas de envío diferentes
                        if patient_id in processed_patients:
                            if ship_date_str not in processed_patients[patient_id]:
                                # Establecer en 0 los precios para el nuevo registro
                                row[6] = '0'    # Lens Price
                                row[9] = '0'    # Coatings Price
                                row[12] = '0'   # Tint Price
                                row[18] = '0'   # Click Fee
                                # También se marca el registro anterior
                                for previous_row in data:
                                    if previous_row[0] == patient_id and previous_row[14] in processed_patients[patient_id]:
                                        previous_row[6] = '0'
                                        previous_row[9] = '0'
                                        previous_row[12] = '0'
                                        previous_row[18] = '0'
                        else:
                            processed_patients[patient_id] = set()
                    
                    # Añadir la fecha de envío al set de fechas procesadas para este paciente
                    processed_patients.setdefault(patient_id, set()).add(ship_date_str)
                    # Añadir el registro a la lista final
                    data.append(row)
                    
                except ValueError as e:
                    print(f"Formato de fecha inválido en la fila: {row}. Error: {e}")
    
    # Escribir los datos procesados en el archivo de salida
    with open(output_file, 'w', newline='', encoding='utf-8') as new_file:
        writer = csv.writer(new_file, delimiter='\t')
        for row in data:
            writer.writerow(row)
    
    # Insertar los datos en MySQL
    try:
        for row in data:
            insert_command = """
            INSERT INTO orders (Patient, LensStyle, LensMaterial, LensColor, LensOrdered, LensSupplied, LensPrice, ARCoating, Mirror, CoatingsPrice, Tint, TintOrdered, TintPrice, JobType, ShipDate, TAT, Redo, Poder, click_fee)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_command, row)
        connection.commit()
    except mysql.connector.Error as err:
        print("Error al ejecutar el comando SQL:", err)
        connection.rollback()  # Revertir la transacción en caso de error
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