import mysql.connector
import json

def Create_values(path, db):
    try:
        conn = mysql.connector.connect(
            host="127.0.0.1",
            user="root",
            password="123",
            database="api_parking"
        )
        cursor = conn.cursor()

        # Leer archivo JSON
        with open(path, 'r', encoding='utf-8') as file:
            data = json.load(file)

        if "rows" not in data:
            print(f"⚠️ El archivo {path} no tiene la clave 'rows'.")
            return

        insert_query = f"""
            INSERT INTO {db} (code, name)
            VALUES (%s, %s)
        """

        count = 0
        for row in data["rows"]:
            try:
                code = row.get("id")
                name = row.get("name")

                if not code or not name:
                    print(f"⚠️ Registro inválido en {path}: {row}")
                    continue

                cursor.execute(insert_query, (code, name))
                count += 1
                print(f"✅ Insertado en {db}: {code} - {name}")

            except Exception as e:
                print(f"❌ Error insertando {row} en {db}: {e}")

        conn.commit()
        print(f"🔹 {count} filas insertadas en {db} desde {path}\n")

    except Exception as e:
        print(f"❌ Error general en {db}: {e}")

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


#Ejemplos de uso:
# Create_values('municipalities.json','setting_municipality')
# Create_values('liabilities.json','setting_type_liability')
# Create_values('tdi.json','setting_type_document_identification')
# Create_values('tr.json','setting_type_regime')
# Create_values('to.json','setting_type_organization')
# Create_values('td.json','setting_type_document')
# Create_values('tw.json','setting_type_worker')
# Create_values('tct.json','setting_type_contract')
# Create_values('stw.json','setting_sub_type_worker')
# Create_values('pf.json','setting_paymenth_form')
# Create_values('pm.json','setting_paymenth_method')
# Create_values('um.json','setting_unit_measures')
# Create_values('bank.json','setting_bank')
Create_values('rol.json','employee_role')

