import mysql.connector
from mysql.connector import Error
import json 


class Arreglo:
    def __init__(self, host, user, psswd, port=3306):
        self.conexiones = {}
        self.host = host
        self.user = user
        self.psswd = psswd
        self.port = port

    def active_conection(self):
        return self.conexiones

    def conection(self, db):
        if db in self.conexiones and self.conexiones[db].is_connected():
            return self.conexiones[db]

        config = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.psswd,
            "database": db,
        }

        try:
            conexion = mysql.connector.connect(**config)
            self.conexiones[db] = conexion
            print(f"Conexión abierta y guardada para: {db}")
            return conexion
        except Error as err:
            print(f"Error al conectar con {db}:", err)
            return None

    def consultar(self, db, sql, params=None):
        """Ejecuta consultas SELECT y devuelve una lista de diccionarios."""
        conexion = self.conection(db)
        if not conexion:
            return []

        try:
            with conexion.cursor(dictionary=True) as cursor:
                cursor.execute(sql, params or ())
                return cursor.fetchall()
        except Error as err:
            print(f"Error en consulta ({db}):", err)
            return []

    def actualizar(self, db, sql, params=None):
        """Ejecuta UPDATE, INSERT o DELETE, guarda los cambios y devuelve filas afectadas."""
        conexion = self.conection(db)
        if not conexion:
            return 0

        try:
            with conexion.cursor() as cursor:
                cursor.execute(sql, params or ())
                conexion.commit()
                return cursor.rowcount
        except Error as err:
            conexion.rollback()
            print(f"Error al actualizar ({db}):", err)
            return 0

    def cerrar_todas(self):
        for db, conexion in self.conexiones.items():
            if conexion.is_connected():
                conexion.close()
                print(f"Conexión cerrada: {db}")
        self.conexiones.clear()


# --- Ejecución ---
host = "evansoft.co"
user = "apidian"
psswd = "uZ78R"

datos = Arreglo(host, user, psswd)
datos.conection("evansoft")
datos.conection("apidian")

for consecutive in range(7, 31):
    # 1. Consultar datos en 'apidian'
    sql_apidian = "SELECT cune, pdf, xml FROM document_payrolls WHERE consecutive = %s"
    res_apidian = datos.consultar("apidian", sql_apidian, (consecutive,))

    # 2. Consultar el registro actual en 'evansoft' por 'number'
    sql_evansoft = "SELECT id, payroll, urlpayrollattached FROM employee_payroll WHERE number = %s"
    res_evansoft = datos.consultar("evansoft", sql_evansoft, (consecutive,))

    if res_apidian and res_evansoft:
        a = res_apidian[0]
        registro_ev = res_evansoft[0]

        payload_dict = (
            json.loads(registro_ev["payroll"])
            if isinstance(registro_ev["payroll"], str)
            else (registro_ev["payroll"] or {})
        )

        # Generar el nombre de urlpayrollattached ajustado al consecutivo actual
        attached_actual = payload_dict.get("urlpayrollattached") or registro_ev.get("urlpayrollattached")
        if attached_actual and len(attached_actual) > 12:
            attached_nuevo = f"{attached_actual[:-12]}{consecutive:08d}.xml"
        else:
            attached_nuevo = attached_actual

        # Actualizar claves principales del JSON
        payload_dict["number"] = consecutive
        payload_dict["cune"] = a["cune"]
        payload_dict["urlpayrollpdf"] = a["pdf"]
        payload_dict["urlpayrollxml"] = a["xml"]
        payload_dict["urlpayrollattached"] = attached_nuevo
        payload_dict["state"] = "Procesado Correctamente."

        if "payroll" in payload_dict and isinstance(payload_dict["payroll"], dict):
            payload_dict["payroll"]["consecutive"] = consecutive


        # 3. Actualizar columnas y JSON en 'evansoft'
        sql_update = """
            UPDATE employee_payroll
            SET number = %s,
                cune = %s,
                urlpayrollpdf = %s,
                urlpayrollxml = %s,
                urlpayrollattached = %s,
                state = %s,
                payroll = %s
            WHERE id = %s
        """
        print(payload_dict)
        filas = datos.actualizar(
            "evansoft",
            sql_update,
            (
                consecutive,
                a["cune"],
                a["pdf"],
                a["xml"],
                attached_nuevo,
                "Procesado Correctamente.",
                json.dumps(payload_dict['payroll'], ensure_ascii=False),
                registro_ev["id"],
            ),
        )
        print(f"Consecutivo {consecutive} (id={registro_ev['id']}): {filas} fila(s) actualizada(s).")
    else:
        print(f"Consecutivo {consecutive}: faltan datos en apidian o evansoft.")

datos.cerrar_todas()
