import json
import hashlib
from unittest import TestCase
from datetime import datetime, timedelta

from faker import Faker
from faker.generator import random
from modelos import db, Usuario, Ingrediente, Proveedor, ProveedorIngrediente, MejorProveedorHistorico

from app import app


class TestHistorialPrecios(TestCase):

    def setUp(self):
        self.data_factory = Faker()
        self.client = app.test_client()

        nombre_usuario = "test_" + self.data_factory.name()
        contrasena = "T1$" + self.data_factory.word()
        contrasena_encriptada = hashlib.md5(contrasena.encode("utf-8")).hexdigest()

        # Se crea el usuario para identificarse en la aplicación
        usuario_nuevo = Usuario(
            usuario=nombre_usuario, contrasena=contrasena_encriptada
        )
        db.session.add(usuario_nuevo)
        db.session.commit()

        usuario_login = {"usuario": nombre_usuario, "contrasena": contrasena}

        solicitud_login = self.client.post(
            "/login",
            data=json.dumps(usuario_login),
            headers={"Content-Type": "application/json"},
        )

        respuesta_login = json.loads(solicitud_login.get_data())

        self.token = respuesta_login["token"]
        self.usuario_id = respuesta_login["id"]

        # Listas para cleanup
        self.ingredientes_creados = []
        self.proveedores_creados = []
        self.asociaciones_creadas = []
        self.historiales_creados = []

    def tearDown(self):
        # Limpiar historiales
        for historial in self.historiales_creados:
            historial_obj = MejorProveedorHistorico.query.get(historial.id)
            if historial_obj:
                db.session.delete(historial_obj)
        
        # Limpiar asociaciones
        for asociacion in self.asociaciones_creadas:
            asociacion_obj = ProveedorIngrediente.query.get(asociacion.id)
            if asociacion_obj:
                db.session.delete(asociacion_obj)
        
        # Limpiar ingredientes
        for ingrediente in self.ingredientes_creados:
            ingrediente_obj = Ingrediente.query.get(ingrediente.id)
            if ingrediente_obj:
                db.session.delete(ingrediente_obj)

        # Limpiar proveedores
        for proveedor in self.proveedores_creados:
            proveedor_obj = Proveedor.query.get(proveedor.id)
            if proveedor_obj:
                db.session.delete(proveedor_obj)

        # Limpiar usuario
        usuario_login = Usuario.query.get(self.usuario_id)
        if usuario_login:
            db.session.delete(usuario_login)
        
        db.session.commit()

    def crear_ingrediente_test(self):
        """Método auxiliar para crear un ingrediente de prueba"""
        nuevo_ingrediente = Ingrediente(
            nombre=f"Ingrediente_{self.data_factory.word()}_{self.data_factory.random_int(min=1000, max=9999)}",
            unidad="kg",
            costo=round(random.uniform(1000.0, 10000.0), 2),
            calorias=round(random.uniform(100.0, 500.0), 2),
            sitio=self.data_factory.url()
        )
        db.session.add(nuevo_ingrediente)
        db.session.commit()
        self.ingredientes_creados.append(nuevo_ingrediente)
        return nuevo_ingrediente

    def crear_proveedor_test(self):
        """Método auxiliar para crear un proveedor de prueba"""
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        
        nuevo_proveedor = Proveedor(
            nombre=f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}",
            identificacion=str(self.data_factory.random_int(min=10000000, max=999999999999)),
            telefono=str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            correo=self.data_factory.email(),
            direccion=self.data_factory.address(),
            puntuacion=round(random.uniform(1.0, 5.0), 2)
        )
        db.session.add(nuevo_proveedor)
        db.session.commit()
        self.proveedores_creados.append(nuevo_proveedor)
        return nuevo_proveedor

    def crear_asociacion_proveedor_ingrediente(self, proveedor, ingrediente, precio):
        """Método auxiliar para crear una asociación proveedor-ingrediente"""
        asociacion = ProveedorIngrediente(
            proveedor=proveedor.id,
            ingrediente=ingrediente.id,
            precio=precio,
            vigente_hasta=None
        )
        db.session.add(asociacion)
        db.session.commit()
        self.asociaciones_creadas.append(asociacion)
        return asociacion

    def crear_historial_test(self, ingrediente, proveedor, precio, fecha=None):
        """Método auxiliar para crear un registro histórico"""
        if fecha is None:
            fecha = datetime.now()
        
        historial = MejorProveedorHistorico(
            ingrediente=ingrediente.id,
            proveedor=proveedor.id,
            precio=precio,
            fecha=fecha
        )
        db.session.add(historial)
        db.session.commit()
        self.historiales_creados.append(historial)
        return historial

    def test_obtener_historial_ingrediente_sin_historial(self):
        """Prueba obtener historial de un ingrediente sin registros históricos"""
        ingrediente = self.crear_ingrediente_test()

        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(datos_respuesta["mensaje"], "Este ingrediente no tiene historial de precios registrado.")
        self.assertEqual(datos_respuesta["ingrediente"]["id"], str(ingrediente.id))
        self.assertEqual(datos_respuesta["ingrediente"]["nombre"], ingrediente.nombre)
        self.assertEqual(len(datos_respuesta["historial"]), 0)

    def test_obtener_historial_ingrediente_con_registros(self):
        """Prueba obtener historial de un ingrediente con registros históricos"""
        ingrediente = self.crear_ingrediente_test()
        proveedor1 = self.crear_proveedor_test()
        proveedor2 = self.crear_proveedor_test()

        # Crear asociaciones actuales
        self.crear_asociacion_proveedor_ingrediente(proveedor1, ingrediente, 5000.0)
        self.crear_asociacion_proveedor_ingrediente(proveedor2, ingrediente, 4500.0)

        # Crear registros históricos
        fecha_antigua = datetime.now() - timedelta(days=30)
        fecha_reciente = datetime.now() - timedelta(days=5)
        
        self.crear_historial_test(ingrediente, proveedor1, 6000.0, fecha_antigua)
        self.crear_historial_test(ingrediente, proveedor2, 4500.0, fecha_reciente)

        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(datos_respuesta["ingrediente"]["id"], str(ingrediente.id))
        self.assertEqual(len(datos_respuesta["historial"]), 2)
        
        # Verificar que están ordenados por fecha (más recientes primero)
        historial = datos_respuesta["historial"]
        self.assertEqual(historial[0]["proveedor"], proveedor2.nombre)
        self.assertEqual(historial[1]["proveedor"], proveedor1.nombre)
        
        # Verificar formato de fecha
        self.assertRegex(historial[0]["fecha"], r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}")
        
        # Verificar formato de precio
        self.assertIn("$4,500.00/kg", historial[0]["precio"])
        self.assertIn("$6,000.00/kg", historial[1]["precio"])

    def test_obtener_historial_ingrediente_inexistente(self):
        """Prueba obtener historial de un ingrediente que no existe"""
        endpoint = "/ingrediente/99999/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        
        self.assertEqual(resultado.status_code, 404)

    def test_obtener_historial_sin_token(self):
        """Prueba obtener historial sin token de autenticación"""
        ingrediente = self.crear_ingrediente_test()
        
        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {"Content-Type": "application/json"}

        resultado = self.client.get(endpoint, headers=headers)
        
        self.assertEqual(resultado.status_code, 401)

    def test_guardar_historial_post_mejor_proveedor(self):
        """Prueba que el POST a mejor_proveedor guarde correctamente el historial con fecha completa"""
        ingrediente = self.crear_ingrediente_test()
        proveedor = self.crear_proveedor_test()
        
        # Crear asociación actual
        self.crear_asociacion_proveedor_ingrediente(proveedor, ingrediente, 3000.0)

        # Ejecutar POST para guardar el historial
        endpoint = "/ingredientes/mejor_proveedor"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.post(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 201)
        self.assertEqual(datos_respuesta["message"], "Historial guardado exitosamente")

        # Verificar que se guardó en la base de datos
        historial_guardado = MejorProveedorHistorico.query.filter_by(
            ingrediente=ingrediente.id,
            proveedor=proveedor.id
        ).first()
        
        self.assertIsNotNone(historial_guardado)
        self.assertEqual(float(historial_guardado.precio), 3000.0)
        
        # Verificar que la fecha incluye hora, minutos y segundos
        self.assertIsInstance(historial_guardado.fecha, datetime)
        
        # Agregar a la lista para cleanup
        self.historiales_creados.append(historial_guardado)

        # Ahora verificar que el GET devuelve el historial correctamente
        endpoint_get = f"/ingrediente/{ingrediente.id}/historial_precios"
        resultado_get = self.client.get(endpoint_get, headers=headers)
        datos_get = json.loads(resultado_get.get_data())

        self.assertEqual(resultado_get.status_code, 200)
        self.assertEqual(len(datos_get["historial"]), 1)
        
        historial_item = datos_get["historial"][0]
        self.assertEqual(historial_item["proveedor"], proveedor.nombre)
        self.assertIn("$3,000.00/kg", historial_item["precio"])
        
        # Verificar formato de fecha completa
        self.assertRegex(historial_item["fecha"], r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}")

    def test_multiples_registros_historicos_ordenamiento(self):
        """Prueba que múltiples registros históricos se ordenen correctamente por fecha"""
        ingrediente = self.crear_ingrediente_test()
        proveedor1 = self.crear_proveedor_test()
        proveedor2 = self.crear_proveedor_test()
        proveedor3 = self.crear_proveedor_test()

        # Crear registros históricos en diferentes fechas
        fecha1 = datetime.now() - timedelta(days=20)
        fecha2 = datetime.now() - timedelta(days=10)  
        fecha3 = datetime.now() - timedelta(days=5)

        self.crear_historial_test(ingrediente, proveedor1, 4000.0, fecha1)
        self.crear_historial_test(ingrediente, proveedor3, 3500.0, fecha3)  # Más reciente
        self.crear_historial_test(ingrediente, proveedor2, 3800.0, fecha2)

        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(len(datos_respuesta["historial"]), 3)
        
        # Verificar orden: más reciente primero
        historial = datos_respuesta["historial"]
        self.assertEqual(historial[0]["proveedor"], proveedor3.nombre)  # fecha3 (más reciente)
        self.assertEqual(historial[1]["proveedor"], proveedor2.nombre)  # fecha2
        self.assertEqual(historial[2]["proveedor"], proveedor1.nombre)  # fecha1 (más antigua)

    def test_formato_precio_con_decimales(self):
        """Prueba que el formato de precio maneje correctamente los decimales"""
        ingrediente = self.crear_ingrediente_test()
        proveedor = self.crear_proveedor_test()

        # Crear historial con precio decimal
        precio_decimal = 1234.56
        self.crear_historial_test(ingrediente, proveedor, precio_decimal)

        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 200)
        historial_item = datos_respuesta["historial"][0]
        
        # Verificar formato de precio con comas y decimales
        self.assertIn("$1,234.56/kg", historial_item["precio"])

    def test_historial_con_proveedor_eliminado(self):
        """Prueba que el historial maneje correctamente proveedores eliminados"""
        ingrediente = self.crear_ingrediente_test()
        proveedor1 = self.crear_proveedor_test()
        proveedor2 = self.crear_proveedor_test()

        # Crear registros históricos
        self.crear_historial_test(ingrediente, proveedor1, 5000.0)
        self.crear_historial_test(ingrediente, proveedor2, 4500.0)

        # Simular eliminación del proveedor1
        db.session.delete(proveedor1)
        db.session.commit()
        # Removerlo de la lista para evitar error en tearDown
        self.proveedores_creados.remove(proveedor1)

        endpoint = f"/ingrediente/{ingrediente.id}/historial_precios"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

        resultado = self.client.get(endpoint, headers=headers)
        datos_respuesta = json.loads(resultado.get_data())

        self.assertEqual(resultado.status_code, 200)
        # Solo debe aparecer el registro del proveedor2 que no fue eliminado
        self.assertEqual(len(datos_respuesta["historial"]), 1)
        self.assertEqual(datos_respuesta["historial"][0]["proveedor"], proveedor2.nombre)