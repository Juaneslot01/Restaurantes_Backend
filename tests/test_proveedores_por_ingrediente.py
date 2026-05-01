from datetime import date
import json
import unittest
from unittest.mock import patch

from app import create_app
from modelos import db, Proveedor, Ingrediente, ProveedorIngrediente


class ProveedoresPorIngredienteTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _crear_ingrediente(self, nombre="Ingrediente Test", unidad="kg", costo=1000, calorias=100, sitio="Bodega"):
        ing = Ingrediente(
            nombre=nombre,
            unidad=unidad,
            costo=costo,
            calorias=calorias,
            sitio=sitio,
        )
        db.session.add(ing)
        db.session.commit()
        return ing

    def _crear_proveedor(self, nombre="Proveedor X", ident="111", tel="3000000000", correo="x@prov.com", dir_="Calle X", punt=4.5):
        prov = Proveedor(
            nombre=nombre,
            identificacion=ident,
            telefono=tel,
            correo=correo,
            direccion=dir_,
            puntuacion=punt
        )
        db.session.add(prov)
        db.session.commit()
        return prov

    def _asociar(self, prov_id, ing_id, precio, vigente_hasta=None):
        rel = ProveedorIngrediente(
            proveedor=prov_id,
            ingrediente=ing_id,
            precio=precio,
            vigente_hasta=vigente_hasta
        )
        db.session.add(rel)
        db.session.commit()
        return rel

    # ----------------------
    # Tests
    # ----------------------

    def test_requiere_jwt(self):
        """Debe exigir autenticación si no se envía el token."""
        ing = self._crear_ingrediente()
        resp = self.client.get(f"/ingrediente/{ing.id}/proveedores")
        # Dependiendo de la config de JWT puede responder 401 o 422
        self.assertIn(resp.status_code, (401, 422))

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_404_si_ingrediente_no_existe(self, mock_jwt):
        """get_or_404 debe responder 404 si el ingrediente no existe."""
        mock_jwt.return_value = True
        resp = self.client.get("/ingrediente/999999/proveedores")
        self.assertEqual(resp.status_code, 404)

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_solo_vigentes_y_ordenados_por_precio(self, mock_jwt):
        """
        Debe devolver SOLO asociaciones vigentes (vigente_hasta IS NULL)
        y ordenadas ascendente por precio. Shape: [{'id', 'nombre', 'precio'}]
        """
        mock_jwt.return_value = True

        ing = self._crear_ingrediente(nombre="Harina")
        pa = self._crear_proveedor(nombre="Proveedor A", ident="111", correo="a@prov.com")
        pb = self._crear_proveedor(nombre="Proveedor B", ident="222", correo="b@prov.com")
        pc = self._crear_proveedor(nombre="Proveedor C", ident="333", correo="c@prov.com")

        # Dos vigentes, uno no vigente
        self._asociar(pb.id, ing.id, 1500, vigente_hasta=None)                # vigente (más barato)
        self._asociar(pa.id, ing.id, 2000, vigente_hasta=None)                # vigente
        self._asociar(pc.id, ing.id, 2100, vigente_hasta=date(2024, 1, 1))    # NO vigente

        resp = self.client.get(f"/ingrediente/{ing.id}/proveedores")
        self.assertEqual(resp.status_code, 200)

        data = json.loads(resp.data)
        # Solo 2 vigentes
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 2)

        # Orden ascendente por precio
        self.assertEqual(float(data[0]["precio"]), 1500.0)
        self.assertEqual(float(data[1]["precio"]), 2000.0)
        self.assertEqual(data[0]["nombre"], "Proveedor B")
        self.assertEqual(data[1]["nombre"], "Proveedor A")

        # Tipos y shape exacto
        for item in data:
            self.assertEqual(set(item.keys()), {"id", "nombre", "precio"})
            self.assertIsInstance(item["id"], str)
            self.assertIsInstance(item["nombre"], str)
            self.assertIsInstance(item["precio"], float)

        # IDs como string correctos
        self.assertEqual(data[0]["id"], str(pb.id))
        self.assertEqual(data[1]["id"], str(pa.id))

    @patch('flask_jwt_extended.view_decorators.verify_jwt_in_request')
    def test_sin_vigentes_devuelve_lista_vacia(self, mock_jwt):
        """Si no hay precios vigentes, el endpoint devuelve []."""
        mock_jwt.return_value = True

        ing = self._crear_ingrediente(nombre="Azúcar")
        pa = self._crear_proveedor(nombre="Proveedor A", ident="111", correo="a@prov.com")
        pb = self._crear_proveedor(nombre="Proveedor B", ident="222", correo="b@prov.com")

        # Todas NO vigentes
        self._asociar(pa.id, ing.id, 1800, vigente_hasta=date(2024, 1, 1))
        self._asociar(pb.id, ing.id, 1700, vigente_hasta=date(2024, 2, 1))

        resp = self.client.get(f"/ingrediente/{ing.id}/proveedores")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data, [])

