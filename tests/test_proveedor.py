import json
import hashlib
from unittest import TestCase

from faker import Faker
from faker.generator import random
from modelos import db, Usuario, Proveedor

from app import app


class BaseTestProveedor(TestCase):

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

        self.proveedores_creados = []

    def tearDown(self):
        for proveedor_creado in self.proveedores_creados:
            proveedor = Proveedor.query.get(proveedor_creado.id)
            if proveedor:
                db.session.delete(proveedor)
                db.session.commit()

        usuario_login = Usuario.query.get(self.usuario_id)
        db.session.delete(usuario_login)
        db.session.commit()

    def _crear_proveedor_util(self):
        # Generar nombre único con máximo 120 caracteres
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        # Generar identificación única de 8-12 caracteres
        identificacion_unica = str(self.data_factory.random_int(min=10000000, max=999999999999))
        
        # Generar teléfono de exactamente 10 dígitos
        telefono_valido = str(self.data_factory.random_int(min=1000000000, max=9999999999))
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": identificacion_unica,
            "telefono": telefono_valido,
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2)
        }
        endpoint_proveedores = "/proveedores"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        resp = self.client.post(endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers)
        self.assertEqual(resp.status_code, 200)
        datos = json.loads(resp.get_data())
        proveedor = Proveedor.query.get(datos['id'])
        self.proveedores_creados.append(proveedor)
        return proveedor
        endpoint_proveedores = "/proveedores"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        resp = self.client.post(endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers)
        self.assertEqual(resp.status_code, 200)
        datos = json.loads(resp.get_data())
        proveedor = Proveedor.query.get(datos['id'])
        self.proveedores_creados.append(proveedor)
        return proveedor

    def _generar_datos_proveedor_validos(self):
        """Generar datos válidos para un proveedor sin crearlo en la BD"""
        # Generar nombre único con máximo 120 caracteres
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        # Generar identificación única de 8-12 caracteres
        identificacion_unica = str(self.data_factory.random_int(min=10000000, max=999999999999))
        
        # Generar teléfono de exactamente 10 dígitos
        telefono_valido = str(self.data_factory.random_int(min=1000000000, max=9999999999))
        
        return {
            "nombre": nombre_unico,
            "identificacion": identificacion_unica,
            "telefono": telefono_valido,
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2)
        }

class TestProveedorCrear(BaseTestProveedor):

    def test_crear_proveedor(self):
        # Crear los datos del proveedor con validaciones
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_nuevo_proveedor = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        # Identificación de 8-12 caracteres
        identificacion_nuevo_proveedor = str(self.data_factory.random_int(min=10000000, max=999999999999))
        
        # Teléfono de exactamente 10 dígitos
        telefono_nuevo_proveedor = str(self.data_factory.random_int(min=1000000000, max=9999999999))
        
        correo_nuevo_proveedor = self.data_factory.email()
        direccion_nuevo_proveedor = self.data_factory.address()
        puntuacion_nuevo_proveedor = round(random.uniform(1.0, 5.0), 2)

        # Crear el json con el proveedor a crear
        nuevo_proveedor = {
            "nombre": nombre_nuevo_proveedor,
            "identificacion": identificacion_nuevo_proveedor,
            "telefono": telefono_nuevo_proveedor,
            "correo": correo_nuevo_proveedor,
            "direccion": direccion_nuevo_proveedor,
            "puntuacion": puntuacion_nuevo_proveedor,
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json y en el objeto a comparar
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())
        proveedor = Proveedor.query.get(datos_respuesta["id"])
        self.proveedores_creados.append(proveedor)

        # Verificar que el llamado fue exitoso y que el objeto recibido tiene los datos iguales a los creados
        self.assertEqual(resultado_nuevo_proveedor.status_code, 200)
        self.assertEqual(datos_respuesta["nombre"], proveedor.nombre)
        self.assertEqual(datos_respuesta["identificacion"], proveedor.identificacion)
        self.assertEqual(datos_respuesta["telefono"], proveedor.telefono)
        self.assertEqual(datos_respuesta["correo"], proveedor.correo)
        self.assertEqual(datos_respuesta["direccion"], proveedor.direccion)
        self.assertEqual(
            float(datos_respuesta["puntuacion"]), float(proveedor.puntuacion)
        )
        self.assertIsNotNone(datos_respuesta["id"])

    def test_crear_proveedor_sin_token(self):
        # Crear los datos del proveedor con validaciones
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_nuevo_proveedor = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        # Identificación de 8-12 caracteres
        identificacion_nuevo_proveedor = str(self.data_factory.random_int(min=10000000, max=999999999999))
        
        # Teléfono de exactamente 10 dígitos
        telefono_nuevo_proveedor = str(self.data_factory.random_int(min=1000000000, max=9999999999))
        
        correo_nuevo_proveedor = self.data_factory.email()
        direccion_nuevo_proveedor = self.data_factory.address()
        puntuacion_nuevo_proveedor = round(random.uniform(1.0, 5.0), 2)

        # Crear el json con el proveedor a crear
        nuevo_proveedor = {
            "nombre": nombre_nuevo_proveedor,
            "identificacion": identificacion_nuevo_proveedor,
            "telefono": telefono_nuevo_proveedor,
            "correo": correo_nuevo_proveedor,
            "direccion": direccion_nuevo_proveedor,
            "puntuacion": puntuacion_nuevo_proveedor,
        }

        # Definir endpoint, encabezados sin token y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {"Content-Type": "application/json"}

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Verificar que el llamado falla por falta de autorización
        self.assertEqual(resultado_nuevo_proveedor.status_code, 401)

    def test_crear_proveedor_puntuacion_fuera_de_rango(self):
        # Crear el json con puntuación fuera del rango típico (mayor a 5)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": 10.0,
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        # Verificar que el llamado falla por puntuación fuera de rango
        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("puntuación debe estar entre 1 y 5", datos_respuesta["error"])

    def test_crear_proveedor_campos_vacios(self):
        # Crear el json con campos vacíos pero presentes
        nuevo_proveedor = {
            "nombre": "",
            "identificacion": "",
            "telefono": "",
            "correo": "",
            "direccion": "",
            "puntuacion": 0.0,
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        # Verificar que el llamado falla por campos vacíos
        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("obligatorio", datos_respuesta["error"])

    def test_crear_proveedor_datos_faltantes(self):
        # Crear el json con datos incompletos (falta nombre)
        nuevo_proveedor = {
            "identificacion": self.data_factory.ssn(),
            "telefono": self.data_factory.phone_number(),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        # Verificar que el llamado falla por datos faltantes
        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("nombre", datos_respuesta["error"])
        self.assertIn("obligatorio", datos_respuesta["error"])

    def test_crear_proveedor_puntuacion_invalida(self):
        # Crear el json con puntuación inválida (string en lugar de número)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": "puntuacion_invalida",
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        # Verificar que el llamado falla por puntuación inválida
        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("número válido", datos_respuesta["error"])

    def test_crear_proveedor_identificacion_corta(self):
        # Crear el json con identificación muy corta (menor a 8 caracteres)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": "1234567",  # 7 caracteres
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("entre 8 y 12 caracteres", datos_respuesta["error"])

    def test_crear_proveedor_identificacion_larga(self):
        # Crear el json con identificación muy larga (mayor a 12 caracteres)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": "1234567890123",  # 13 caracteres
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("entre 8 y 12 caracteres", datos_respuesta["error"])

    def test_crear_proveedor_nombre_largo(self):
        # Crear el json con nombre muy largo (mayor a 120 caracteres)
        nombre_largo = "A" * 121  # 121 caracteres
        
        nuevo_proveedor = {
            "nombre": nombre_largo,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("120 caracteres", datos_respuesta["error"])

    def test_crear_proveedor_telefono_incorrecto(self):
        # Crear el json con teléfono que no tiene exactamente 10 dígitos
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": "123456789",  # 9 dígitos
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("10 dígitos", datos_respuesta["error"])

    def test_crear_proveedor_telefono_no_numerico(self):
        # Crear el json con teléfono que contiene caracteres no numéricos
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": "123-456-789",  # Contiene guiones
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": round(random.uniform(1.0, 5.0), 2),
        }

        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())

        self.assertEqual(resultado_nuevo_proveedor.status_code, 400)
        self.assertIn("error", datos_respuesta)
        self.assertIn("10 dígitos", datos_respuesta["error"])

    def test_crear_proveedor_nombre_duplicado(self):
        # Crear primer proveedor
        proveedor1_data = self._generar_datos_proveedor_validos()
        endpoint_proveedores = "/proveedores"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        resp1 = self.client.post(endpoint_proveedores, data=json.dumps(proveedor1_data), headers=headers)
        self.assertEqual(resp1.status_code, 200)
        datos1 = json.loads(resp1.get_data())
        proveedor_creado = Proveedor.query.get(datos1['id'])
        self.proveedores_creados.append(proveedor_creado)

        # Intentar crear segundo proveedor con el mismo nombre
        proveedor2_data = self._generar_datos_proveedor_validos()
        proveedor2_data["nombre"] = proveedor1_data["nombre"]  # Usar el mismo nombre

        resp2 = self.client.post(endpoint_proveedores, data=json.dumps(proveedor2_data), headers=headers)
        self.assertEqual(resp2.status_code, 409)
        datos2 = json.loads(resp2.get_data())
        self.assertIn("error", datos2)
        self.assertIn("nombre", datos2["error"])

    def test_crear_proveedor_identificacion_duplicada(self):
        # Crear primer proveedor
        proveedor1_data = self._generar_datos_proveedor_validos()
        endpoint_proveedores = "/proveedores"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        resp1 = self.client.post(endpoint_proveedores, data=json.dumps(proveedor1_data), headers=headers)
        self.assertEqual(resp1.status_code, 200)
        datos1 = json.loads(resp1.get_data())
        proveedor_creado = Proveedor.query.get(datos1['id'])
        self.proveedores_creados.append(proveedor_creado)

        # Intentar crear segundo proveedor con la misma identificación
        proveedor2_data = self._generar_datos_proveedor_validos()
        proveedor2_data["identificacion"] = proveedor1_data["identificacion"]  # Usar la misma identificación

        resp2 = self.client.post(endpoint_proveedores, data=json.dumps(proveedor2_data), headers=headers)
        self.assertEqual(resp2.status_code, 409)
        datos2 = json.loads(resp2.get_data())
        self.assertIn("error", datos2)
        self.assertIn("identificación", datos2["error"])

    def test_crear_proveedor_puntuacion_minima_valida(self):
        # Crear el json con puntuación mínima válida (1.0)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": 1.0,
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json y en el objeto a comparar
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())
        proveedor = Proveedor.query.get(datos_respuesta["id"])
        self.proveedores_creados.append(proveedor)

        # Verificar que el llamado fue exitoso
        self.assertEqual(resultado_nuevo_proveedor.status_code, 200)
        self.assertEqual(float(datos_respuesta["puntuacion"]), 1.0)

    def test_crear_proveedor_puntuacion_maxima_valida(self):
        # Crear el json con puntuación máxima válida (5.0)
        nombre_base = self.data_factory.company()
        if len(nombre_base) > 115:
            nombre_base = nombre_base[:115]
        nombre_unico = f"{nombre_base}_{self.data_factory.random_int(min=1000, max=9999)}"
        
        nuevo_proveedor = {
            "nombre": nombre_unico,
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address(),
            "puntuacion": 5.0,
        }

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_nuevo_proveedor = self.client.post(
            endpoint_proveedores, data=json.dumps(nuevo_proveedor), headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json y en el objeto a comparar
        datos_respuesta = json.loads(resultado_nuevo_proveedor.get_data())
        proveedor = Proveedor.query.get(datos_respuesta["id"])
        self.proveedores_creados.append(proveedor)

        # Verificar que el llamado fue exitoso
        self.assertEqual(resultado_nuevo_proveedor.status_code, 200)
        self.assertEqual(float(datos_respuesta['puntuacion']), 5.0)


class TestProveedorEditar(BaseTestProveedor):

    def test_editar_proveedor_exitoso(self):
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        datos_edicion = {
            "nombre": proveedor.nombre + " Actualizado",
            "identificacion": proveedor.identificacion,
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address()
        }

        resp = self.client.put(endpoint, data=json.dumps(datos_edicion), headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.get_data())
        self.assertEqual(data['nombre'], datos_edicion['nombre'])
        self.assertEqual(data['correo'], datos_edicion['correo'])
        self.assertEqual(data['direccion'], datos_edicion['direccion'])

    def test_editar_proveedor_campos_obligatorios_faltantes(self):
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        datos_incompletos = {
            "nombre": proveedor.nombre,
            "identificacion": proveedor.identificacion
            # faltan telefono, correo, direccion
        }

        resp = self.client.put(endpoint, data=json.dumps(datos_incompletos), headers=headers)
        self.assertEqual(resp.status_code, 400)
        data = json.loads(resp.get_data())
        self.assertIn("error", data)

    def test_editar_proveedor_campos_vacios(self):
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        datos_vacios = {
            "nombre": "",
            "identificacion": proveedor.identificacion,
            "telefono": proveedor.telefono,
            "correo": "",
            "direccion": proveedor.direccion
        }

        resp = self.client.put(endpoint, data=json.dumps(datos_vacios), headers=headers)
        self.assertEqual(resp.status_code, 400)
        data = json.loads(resp.get_data())
        self.assertIn("error", data)

    def test_editar_proveedor_duplicado(self):
        proveedor1 = self._crear_proveedor_util()
        proveedor2 = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor1.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        datos_duplicados = {
            "nombre": proveedor2.nombre,
            "identificacion": proveedor2.identificacion,
            "telefono": proveedor2.telefono,
            "correo": proveedor2.correo,
            "direccion": proveedor2.direccion
        }

        resp = self.client.put(endpoint, data=json.dumps(datos_duplicados), headers=headers)
        self.assertEqual(resp.status_code, 409)
        data = json.loads(resp.get_data())
        self.assertIn("error", data)

    def test_editar_proveedor_no_existe(self):
        endpoint = "/proveedor/999999"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        datos_validos = {
            "nombre": self.data_factory.company()[:50],  # Nombre más corto
            "identificacion": str(self.data_factory.random_int(min=10000000, max=999999999999)),
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address()
        }
        resp = self.client.put(endpoint, data=json.dumps(datos_validos), headers=headers)
        self.assertEqual(resp.status_code, 404)

    def test_editar_proveedor_sin_token(self):
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json'}
        datos_validos = {
            "nombre": self.data_factory.company()[:50],  # Nombre más corto
            "identificacion": proveedor.identificacion,
            "telefono": str(self.data_factory.random_int(min=1000000000, max=9999999999)),
            "correo": self.data_factory.email(),
            "direccion": self.data_factory.address()
        }
        resp = self.client.put(endpoint, data=json.dumps(datos_validos), headers=headers)
        self.assertEqual(resp.status_code, 401)

class TestProveedorListar(BaseTestProveedor):

    def test_listar_proveedores(self):
        # Generar 5 proveedores con datos aleatorios
        for i in range(0, 5):
            # Crear los datos del proveedor con validaciones
            nombre_base = self.data_factory.sentence()[:115]  # Limitar a 115 chars
            nombre_nuevo_proveedor = f"{nombre_base}_{i}_{self.data_factory.random_int(min=100, max=999)}"
            
            identificacion_nuevo_proveedor = str(self.data_factory.random_int(min=10000000, max=999999999999))
            telefono_nuevo_proveedor = str(self.data_factory.random_int(min=1000000000, max=9999999999))
            correo_nuevo_proveedor = self.data_factory.email()
            direccion_nuevo_proveedor = self.data_factory.address()
            puntuacion_nuevo_proveedor = round(random.uniform(1.0, 5.0), 2)

            # Crear el proveedor con los datos originales para obtener su id
            proveedor = Proveedor(
                nombre=nombre_nuevo_proveedor,
                identificacion=identificacion_nuevo_proveedor,
                telefono=telefono_nuevo_proveedor,
                correo=correo_nuevo_proveedor,
                direccion=direccion_nuevo_proveedor,
                puntuacion=puntuacion_nuevo_proveedor,
            )

            db.session.add(proveedor)
            db.session.commit()
            self.proveedores_creados.append(proveedor)

        # Definir endpoint, encabezados y hacer el llamado
        endpoint_proveedores = "/proveedores"
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.token),
        }

        resultado_listar_proveedores = self.client.get(
            endpoint_proveedores, headers=headers
        )

        # Obtener los datos de respuesta y dejarlos un objeto json
        datos_respuesta = json.loads(resultado_listar_proveedores.get_data())

        # Verificar que el llamado fue exitoso
        self.assertEqual(resultado_listar_proveedores.status_code, 200)
        self.assertIsInstance(datos_respuesta, list)

        # Verificar los proveedores creados con sus datos
        for proveedor in datos_respuesta:
            for proveedor_creado in self.proveedores_creados:
                if proveedor["id"] == str(proveedor_creado.id):
                    self.assertEqual(proveedor["nombre"], proveedor_creado.nombre)
                    self.assertEqual(
                        proveedor["identificacion"], proveedor_creado.identificacion
                    )
                    self.assertEqual(proveedor["telefono"], proveedor_creado.telefono)
                    self.assertEqual(proveedor["correo"], proveedor_creado.correo)
                    self.assertEqual(proveedor["direccion"], proveedor_creado.direccion)
                    self.assertEqual(
                        float(proveedor["puntuacion"]),
                        float(proveedor_creado.puntuacion),
                    )

class TestProveedorEliminar(BaseTestProveedor):
    
    # ---- PRUEBAS DELETE /proveedor/<id> ----
    def test_eliminar_proveedor_exitoso(self):
        """Prueba eliminar un proveedor exitosamente"""
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        resp = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp.status_code, 200)
        
        # Verificar que el proveedor fue eliminado físicamente de la base de datos
        proveedor_eliminado = Proveedor.query.get(proveedor.id)
        self.assertIsNone(proveedor_eliminado)
        
        # Verificar que no aparece en la lista de proveedores
        resp_lista = self.client.get("/proveedores", headers=headers)
        self.assertEqual(resp_lista.status_code, 200)
        lista_proveedores = json.loads(resp_lista.get_data())
        proveedor_ids = [p["id"] for p in lista_proveedores]
        self.assertNotIn(str(proveedor.id), proveedor_ids)

    def test_eliminar_proveedor_no_existe(self):
        """Prueba eliminar un proveedor que no existe"""
        endpoint = "/proveedor/999999"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        resp = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp.status_code, 404)

    def test_eliminar_proveedor_sin_token(self):
        """Prueba eliminar un proveedor sin token de autorización"""
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json'}

        resp = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp.status_code, 401)

    def test_eliminar_proveedor_ya_eliminado(self):
        """Prueba eliminar un proveedor que ya fue eliminado"""
        proveedor = self._crear_proveedor_util()
        endpoint = f"/proveedor/{proveedor.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}

        # Primera eliminación
        resp1 = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp1.status_code, 200)
        
        # Segunda eliminación (debería fallar porque ya no existe)
        resp2 = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp2.status_code, 404)

    def test_eliminar_proveedor_mas_economico_en_receta(self):
        """Prueba que no se puede eliminar un proveedor si es el más económico para un ingrediente en receta"""
        from modelos import Ingrediente, Receta, RecetaIngrediente, ProveedorIngrediente
        
        # Crear ingrediente
        ingrediente = Ingrediente(
            nombre="Tomate",
            unidad="kg",
            costo=1000,
            calorias=20,
            sitio="Verduras"
        )
        db.session.add(ingrediente)
        db.session.commit()
        
        # Crear receta
        receta = Receta(
            nombre="Ensalada",
            duracion=30,
            porcion=2,
            preparacion="Mezclar ingredientes",
            usuario=self.usuario_id
        )
        db.session.add(receta)
        db.session.commit()
        
        # Asociar ingrediente a receta
        receta_ingrediente = RecetaIngrediente(
            cantidad=1,
            ingrediente=ingrediente.id,
            receta=receta.id
        )
        db.session.add(receta_ingrediente)
        db.session.commit()
        
        # Crear proveedor más económico
        proveedor_economico = self._crear_proveedor_util()
        proveedor_caro = self._crear_proveedor_util()
        
        # Asociar ingrediente a proveedores con diferentes precios
        proveedor_ingrediente_economico = ProveedorIngrediente(
            proveedor=proveedor_economico.id,
            ingrediente=ingrediente.id,
            precio=500  # Precio más bajo
        )
        proveedor_ingrediente_caro = ProveedorIngrediente(
            proveedor=proveedor_caro.id,
            ingrediente=ingrediente.id,
            precio=1500  # Precio más alto
        )
        
        db.session.add(proveedor_ingrediente_economico)
        db.session.add(proveedor_ingrediente_caro)
        db.session.commit()
        
        # Intentar eliminar el proveedor más económico
        endpoint = f"/proveedor/{proveedor_economico.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        
        resp = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp.status_code, 409)
        
        data = json.loads(resp.get_data())
        self.assertIn("error", data)
        self.assertIn("más económico", data["error"])
        
        # Verificar que el proveedor no fue eliminado
        proveedor_no_eliminado = Proveedor.query.get(proveedor_economico.id)
        self.assertIsNotNone(proveedor_no_eliminado)
        
        # Limpiar datos de prueba
        db.session.delete(receta_ingrediente)
        db.session.delete(receta)
        db.session.delete(ingrediente)
        db.session.delete(proveedor_ingrediente_economico)
        db.session.delete(proveedor_ingrediente_caro)
        db.session.commit()

    def test_eliminar_proveedor_no_mas_economico(self):
        """Prueba que se puede eliminar un proveedor si no es el más económico"""
        from modelos import Ingrediente, Receta, RecetaIngrediente, ProveedorIngrediente
        
        # Crear ingrediente
        ingrediente = Ingrediente(
            nombre="Lechuga",
            unidad="unidad",
            costo=500,
            calorias=10,
            sitio="Verduras"
        )
        db.session.add(ingrediente)
        db.session.commit()
        
        # Crear receta
        receta = Receta(
            nombre="Ensalada Verde",
            duracion=15,
            porcion=1,
            preparacion="Lavar y servir",
            usuario=self.usuario_id
        )
        db.session.add(receta)
        db.session.commit()
        
        # Asociar ingrediente a receta
        receta_ingrediente = RecetaIngrediente(
            cantidad=1,
            ingrediente=ingrediente.id,
            receta=receta.id
        )
        db.session.add(receta_ingrediente)
        db.session.commit()
        
        # Crear proveedores
        proveedor_caro = self._crear_proveedor_util()
        proveedor_economico = self._crear_proveedor_util()
        
        # Asociar ingrediente a proveedores con diferentes precios
        proveedor_ingrediente_caro = ProveedorIngrediente(
            proveedor=proveedor_caro.id,
            ingrediente=ingrediente.id,
            precio=1000  # Precio más alto
        )
        proveedor_ingrediente_economico = ProveedorIngrediente(
            proveedor=proveedor_economico.id,
            ingrediente=ingrediente.id,
            precio=300  # Precio más bajo
        )
        
        db.session.add(proveedor_ingrediente_caro)
        db.session.add(proveedor_ingrediente_economico)
        db.session.commit()
        
        # Intentar eliminar el proveedor más caro (debería ser exitoso)
        endpoint = f"/proveedor/{proveedor_caro.id}"
        headers = {'Content-Type': 'application/json', "Authorization": "Bearer {}".format(self.token)}
        
        resp = self.client.delete(endpoint, headers=headers)
        self.assertEqual(resp.status_code, 200)
        
        # Verificar que el proveedor fue eliminado
        proveedor_eliminado = Proveedor.query.get(proveedor_caro.id)
        self.assertIsNone(proveedor_eliminado)
        
        # Limpiar datos de prueba
        db.session.delete(receta_ingrediente)
        db.session.delete(receta)
        db.session.delete(ingrediente)
        db.session.delete(proveedor_ingrediente_caro)
        db.session.delete(proveedor_ingrediente_economico)
        db.session.commit()
