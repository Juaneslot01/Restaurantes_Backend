from datetime import date
import unittest
import json
from unittest.mock import patch
from app import create_app
from modelos import db, Proveedor, Ingrediente, ProveedorIngrediente, Receta, RecetaIngrediente, MejorProveedorHistorico


class ProveedorIngredienteBaseTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()
        
        # Crear datos de prueba
        self.proveedor_test = Proveedor(
            nombre="Proveedor Test",
            identificacion="123456789",
            telefono="3001234567",
            correo="test@proveedor.com",
            direccion="Calle Test 123",
            puntuacion=4.5
        )
        
        self.ingrediente_test = Ingrediente(
            nombre="Ingrediente Test",
            unidad="kg",
            costo=1000,
            calorias=100,
            sitio="Supermercado Test"
        )

        self.ingrediente_test2 = Ingrediente(
            nombre="Ingrediente Test 2",
            unidad="kg",
            costo=1200,
            calorias=150,
            sitio="Supermercado Test 2"
        )

        self.proveedor_test2 = Proveedor(
            nombre="Proveedor Test 2",
            identificacion="987654321",
            telefono="3007654321",
            correo="test2@proveedor.com",
            direccion="Calle Test 456",
            puntuacion=4.0
        )


        self.receta = Receta(
            duracion=120,
            porcion=2,
            usuario=1,
            preparacion="Mezclar todos los ingredientes"
        )


        db.session.add(self.proveedor_test)
        db.session.add(self.proveedor_test2)
        db.session.add(self.ingrediente_test)
        db.session.add(self.ingrediente_test2)
        db.session.add(self.receta)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

class AsociacionesTestCase(ProveedorIngredienteBaseTestCase):

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_asociar_ingrediente_proveedor_exitoso(self, mock_jwt):
        """Prueba asociar un ingrediente a un proveedor exitosamente"""
        mock_jwt.return_value = True
        
        data = {
            "ingrediente": self.ingrediente_test.id,
            "precio": 1500.00
        }
        
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(float(data['precio']), 1500.00)
        self.assertEqual(data['ingrediente']['nombre'], 'Ingrediente Test')

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_asociar_ingrediente_campos_obligatorios(self, mock_jwt):
        """Prueba validación de campos obligatorios"""
        mock_jwt.return_value = True
        
        # Sin ingrediente
        data = {"precio": 1500.00}
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('ingrediente es obligatorio', json.loads(response.data)['error'])
        
        # Sin precio
        data = {"ingrediente": self.ingrediente_test.id}
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('precio es obligatorio', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_precio_numerico_positivo(self, mock_jwt):
        """Prueba validación de precio numérico positivo"""
        mock_jwt.return_value = True
        
        # Precio negativo
        data = {
            "ingrediente": self.ingrediente_test.id,
            "precio": -100
        }
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número positivo', json.loads(response.data)['error'])
        
        # Precio cero
        data = {
            "ingrediente": self.ingrediente_test.id,
            "precio": 0
        }
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número positivo', json.loads(response.data)['error'])
        
        # Precio no numérico
        data = {
            "ingrediente": self.ingrediente_test.id,
            "precio": "abc"
        }
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número válido', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_asociacion_duplicada(self, mock_jwt):
        """Prueba que no se permitan asociaciones duplicadas"""
        mock_jwt.return_value = True
        
        # Crear primera asociación
        data = {
            "ingrediente": self.ingrediente_test.id,
            "precio": 1500.00
        }
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        
        # Intentar crear asociación duplicada
        response = self.client.post(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn('Ya existe una asociación activa', json.loads(response.data)['error'])

    def test_eliminar_asociacion_exitoso(self):
        
        asociacion_proveedor_ingrediente = ProveedorIngrediente(
            proveedor_obj=self.proveedor_test,
            ingrediente_obj=self.ingrediente_test,
        )

        db.session.add(asociacion_proveedor_ingrediente)
        db.session.commit()

        """Prueba eliminar una asociación exitosamente"""      
        response = self.client.delete(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('Asociación eliminada exitosamente', data['message'])

    def test_eliminar_unico_proveedor_ingrediente(self):

        asociacion_proveedor_ingrediente2 = ProveedorIngrediente(
            proveedor_obj=self.proveedor_test2,
            ingrediente_obj=self.ingrediente_test2,
        )

        asociacion_receta_ingrediente = RecetaIngrediente(
            receta=self.receta.id,
            ingrediente=self.ingrediente_test2.id,
            cantidad=5
        )
        
        db.session.add(asociacion_proveedor_ingrediente2)
        db.session.add(asociacion_receta_ingrediente)
        db.session.commit()

        """Prueba que no se pueda eliminar la única asociación activa"""
                
        response = self.client.delete(
            f'/proveedor/{self.proveedor_test2.id}/ingredientes/{self.ingrediente_test2.id}'
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn('No se puede eliminar la asociación porque es el único proveedor de un ingrediente que está siendo usado en una receta', json.loads(response.data)['error'])

class ActualizarPrecioTestCase(ProveedorIngredienteBaseTestCase):

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_actualizar_precio_exitoso(self, mock_jwt):
        """Prueba actualizar el precio de un ingrediente exitosamente"""
        mock_jwt.return_value = True
        
        # Crear asociación inicial
        asociacion_inicial = ProveedorIngrediente(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            precio=1500.00,
            vigente_hasta=None
        )
        db.session.add(asociacion_inicial)
        db.session.commit()
        
        # Actualizar precio
        data = {"precio": 1800.00}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        response_data = json.loads(response.data)
        self.assertEqual(float(response_data['precio']), 1800.00)
        
        # Verificar que la asociación anterior fue marcada como no vigente
        asociacion_anterior = ProveedorIngrediente.query.get(asociacion_inicial.id)
        self.assertIsNotNone(asociacion_anterior.vigente_hasta)
        
        # Verificar que existe una nueva asociación vigente
        nueva_asociacion = ProveedorIngrediente.query.filter_by(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            vigente_hasta=None
        ).first()
        self.assertIsNotNone(nueva_asociacion)
        self.assertEqual(float(nueva_asociacion.precio), 1800.00)

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_actualizar_precio_validaciones(self, mock_jwt):
        """Prueba validaciones al actualizar precio"""
        mock_jwt.return_value = True
        
        # Crear asociación inicial
        asociacion_inicial = ProveedorIngrediente(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            precio=1500.00,
            vigente_hasta=None
        )
        db.session.add(asociacion_inicial)
        db.session.commit()
        
        # Test: Sin campo precio
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps({}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('precio es obligatorio', json.loads(response.data)['error'])
        
        # Test: Precio negativo
        data = {"precio": -100}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número positivo', json.loads(response.data)['error'])
        
        # Test: Precio cero
        data = {"precio": 0}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número positivo', json.loads(response.data)['error'])
        
        # Test: Precio no numérico
        data = {"precio": "abc"}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('número válido', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_actualizar_precio_mismo_valor(self, mock_jwt):
        """Prueba que no se permita actualizar con el mismo precio"""
        mock_jwt.return_value = True
        
        # Crear asociación inicial
        asociacion_inicial = ProveedorIngrediente(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            precio=1500.00,
            vigente_hasta=None
        )
        db.session.add(asociacion_inicial)
        db.session.commit()
        
        # Intentar actualizar con el mismo precio
        data = {"precio": 1500.00}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('nuevo precio debe ser diferente', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_actualizar_precio_asociacion_inexistente(self, mock_jwt):
        """Prueba actualizar precio de asociación que no existe"""
        mock_jwt.return_value = True
        
        data = {"precio": 1800.00}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 404)
        self.assertIn('No existe una asociación activa', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_actualizar_precio_sin_id_ingrediente(self, mock_jwt):
        """Prueba actualizar precio sin especificar ID de ingrediente"""
        mock_jwt.return_value = True
        
        data = {"precio": 1800.00}
        response = self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes',
            data=json.dumps(data),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('Se requiere especificar el ID del ingrediente', json.loads(response.data)['error'])

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_consulta_solo_precios_vigentes(self, mock_jwt):
        """Prueba que GET solo retorne asociaciones con precios vigentes"""
        mock_jwt.return_value = True
        
        # Crear asociación inicial
        asociacion_inicial = ProveedorIngrediente(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            precio=1500.00,
            vigente_hasta=None
        )
        db.session.add(asociacion_inicial)
        db.session.commit()
        
        # Actualizar precio (esto creará una nueva asociación y marcará la anterior como no vigente)
        data = {"precio": 1800.00}
        self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        # Consultar ingredientes del proveedor
        response = self.client.get(f'/proveedor/{self.proveedor_test.id}/ingredientes')
        self.assertEqual(response.status_code, 200)
        response_data = json.loads(response.data)
        
        # Debe haber solo una asociación vigente
        self.assertEqual(len(response_data), 1)
        self.assertEqual(float(response_data[0]['precio']), 1800.00)

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_historial_precios_conservado(self, mock_jwt):
        """Prueba que el historial de precios se conserve en la base de datos"""
        mock_jwt.return_value = True
        
        # Crear asociación inicial
        asociacion_inicial = ProveedorIngrediente(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            precio=1500.00,
            vigente_hasta=None
        )
        db.session.add(asociacion_inicial)
        db.session.commit()
        id_inicial = asociacion_inicial.id
        
        # Actualizar precio
        data = {"precio": 1800.00}
        self.client.put(
            f'/proveedor/{self.proveedor_test.id}/ingredientes/{self.ingrediente_test.id}',
            data=json.dumps(data),
            content_type='application/json'
        )
        
        # Verificar que todas las asociaciones (vigentes y no vigentes) están en la BD
        todas_asociaciones = ProveedorIngrediente.query.filter_by(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id
        ).all()
        
        self.assertEqual(len(todas_asociaciones), 2)
        
        # Verificar que la asociación inicial existe y tiene vigente_hasta
        asociacion_anterior = ProveedorIngrediente.query.get(id_inicial)
        self.assertIsNotNone(asociacion_anterior)
        self.assertIsNotNone(asociacion_anterior.vigente_hasta)
        self.assertEqual(float(asociacion_anterior.precio), 1500.00)
        
        # Verificar que hay una nueva asociación vigente
        asociacion_vigente = ProveedorIngrediente.query.filter_by(
            proveedor=self.proveedor_test.id,
            ingrediente=self.ingrediente_test.id,
            vigente_hasta=None
        ).first()
        self.assertIsNotNone(asociacion_vigente)
        self.assertEqual(float(asociacion_vigente.precio), 1800.00)
        self.assertNotEqual(asociacion_vigente.id, id_inicial)

class MejorProveedorTestCase(ProveedorIngredienteBaseTestCase):

    def test_traer_mejor_proveedor_ingrediente(self):
       """Prueba que se puede obtener el mejor proveedor para un ingrediente"""

       # Asociar dos proveedores con diferentes precios
       asociacion1 = ProveedorIngrediente(
           proveedor=self.proveedor_test.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )
       asociacion2 = ProveedorIngrediente(
           proveedor=self.proveedor_test2.id,
           ingrediente=self.ingrediente_test.id,
           precio=1800,
           vigente_hasta=None
       )
       db.session.add(asociacion1)
       db.session.add(asociacion2)
       db.session.commit()

       response = self.client.get(f'/ingrediente/{self.ingrediente_test.id}/mejor_proveedor')
       self.assertEqual(response.status_code, 200)
       self.assertIn(json.loads(response.data)['proveedor']['id'], [str(self.proveedor_test.id)])

    def test_traer_mejor_proveedor_todos_ingredientes(self):
       """Prueba que se puede obtener el mejor proveedor para todos los ingredientes"""
       response = self.client.get('/ingredientes/mejor_proveedor')
       self.assertEqual(response.status_code, 200)
       self.assertIsInstance(json.loads(response.data), list)
       self.assertGreater(len(json.loads(response.data)), 1)
    
    def test_traer_mejor_proveedor_ingrediente_inexistente(self):
       """Prueba que no se puede obtener el mejor proveedor para un ingrediente inexistente"""
       response = self.client.get('/ingrediente/9999/mejor_proveedor')
       self.assertEqual(response.status_code, 404)
       self.assertIn('Ingrediente con id 9999 no existe', json.loads(response.data)['error'])

    def test_traer_mejor_proveedor_ingrediente_sin_proveedores(self):
       """Prueba que no se puede obtener el mejor proveedor para un ingrediente sin proveedores"""
       response = self.client.get(f'/ingrediente/{self.ingrediente_test.id}/mejor_proveedor')
       self.assertEqual(response.status_code, 200)
       self.assertIn('No disponible', json.loads(response.data)['proveedor'])

    def test_traer_mejor_proveedor_empate(self):
       """Prueba que se puede obtener el mejor proveedor en caso de empate"""
       
       # Asociar dos proveedores con el mismo precio
       # Proveedor tiene puntuacion 4.5
       asociacion1 = ProveedorIngrediente(
           proveedor=self.proveedor_test.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )

       # Proveedor2 tiene puntuacion 4.0
       asociacion2 = ProveedorIngrediente(
           proveedor=self.proveedor_test2.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )
       db.session.add(asociacion1)
       db.session.add(asociacion2)
       db.session.commit()
       
       response = self.client.get(f'/ingrediente/{self.ingrediente_test.id}/mejor_proveedor')
       self.assertEqual(response.status_code, 200)
       data = json.loads(response.data)

        # El mejor proveedor debe ser el de mayor puntuación
       self.assertIn(data['proveedor']['id'], [str(self.proveedor_test.id)])
       self.assertNotIn(data['proveedor']['id'], [str(self.proveedor_test2.id)])

class MejorProveedorHistoricoTestCase(ProveedorIngredienteBaseTestCase):

    def test_guardado_historico_exitoso(self):
       """Prueba que se guarde el histórico de mejor proveedor exitosamente"""
       
       # Asociar dos proveedores con diferentes precios
       asociacion1 = ProveedorIngrediente(
           proveedor=self.proveedor_test.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )
       asociacion2 = ProveedorIngrediente(
           proveedor=self.proveedor_test2.id,
           ingrediente=self.ingrediente_test.id,
           precio=1800,
           vigente_hasta=None
       )
       db.session.add(asociacion1)
       db.session.add(asociacion2)
       db.session.commit()

       response = self.client.post(f'/ingredientes/mejor_proveedor')
       self.assertEqual(response.status_code, 201)

       historico = MejorProveedorHistorico.query.filter_by(
           ingrediente=self.ingrediente_test.id,
           proveedor=self.proveedor_test.id
       ).first()

       self.assertIsNotNone(historico)

       # verificar que la fecha si es del mismo día
       self.assertEqual(historico.fecha.date(), date.today())

    def test_guardado_historico_sin_proveedor(self):
         """Prueba que no se guarde el registro de un ingrediente que no tiene proveedor"""

         response = self.client.post(f'/ingredientes/mejor_proveedor')
         self.assertEqual(response.status_code, 201)

         historico = MejorProveedorHistorico.query.filter_by(
             ingrediente=self.ingrediente_test.id
         ).first()

         self.assertIsNone(historico)

    def test_guardado_historico_empate(self):
       """Prueba que se guarde el histórico del mejor proveedor en caso de empate"""
       
       # Asociar dos proveedores con el mismo precio
       # Proveedor tiene puntuacion 4.5
       asociacion1 = ProveedorIngrediente(
           proveedor=self.proveedor_test.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )

       # Proveedor2 tiene puntuacion 4.0
       asociacion2 = ProveedorIngrediente(
           proveedor=self.proveedor_test2.id,
           ingrediente=self.ingrediente_test.id,
           precio=1500,
           vigente_hasta=None
       )
       db.session.add(asociacion1)
       db.session.add(asociacion2)
       db.session.commit()
       
       response = self.client.post(f'/ingredientes/mejor_proveedor')
       self.assertEqual(response.status_code, 201)

       # Verificar que el histórico se guardó con el proveedor de mayor puntuación
       historico = MejorProveedorHistorico.query.filter_by(
           ingrediente=self.ingrediente_test.id,
           proveedor=self.proveedor_test.id
       ).first()
       
       self.assertIsNotNone(historico)
       # verificar que la fecha no es nula
       self.assertIsNotNone(historico.fecha)

