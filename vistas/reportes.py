from flask import request
from flask_jwt_extended import jwt_required, create_access_token
from flask_restful import Resource

from modelos import \
    db, \
    Ingrediente, IngredienteSchema, \
    Proveedor, ProveedorSchema, \
    MejorProveedorHistorico, MejorProveedorHistoricoSchema

class VistaHistorialPreciosIngrediente(Resource):
    @jwt_required()
    def get(self, id_ingrediente):
        """Obtener el historial de precios de un ingrediente específico"""
        # Verificar que el ingrediente existe
        ingrediente = Ingrediente.query.get_or_404(id_ingrediente)
        
        # Obtener el historial de precios para este ingrediente
        historial_query = (
            MejorProveedorHistorico.query
            .filter_by(ingrediente=id_ingrediente)
            .order_by(MejorProveedorHistorico.fecha.desc())
            .all()
        )
        
        if not historial_query:
            return {
                "mensaje": "Este ingrediente no tiene historial de precios registrado.",
                "ingrediente": {
                    "id": str(ingrediente.id),
                    "nombre": ingrediente.nombre,
                    "unidad": ingrediente.unidad
                },
                "historial": []
            }
        
        resultados = []
        for registro in historial_query:
            # Obtener información del proveedor
            proveedor = Proveedor.query.get(registro.proveedor)
            if not proveedor:
                continue
                
            resultado = {
                "fecha": registro.fecha.strftime("%d-%m-%Y %H:%M:%S"),
                "proveedor": proveedor.nombre,
                "precio": f"${float(registro.precio):,.2f}/{ingrediente.unidad}"
            }
            resultados.append(resultado)
        
        return {
            "ingrediente": {
                "id": str(ingrediente.id),
                "nombre": ingrediente.nombre,
                "unidad": ingrediente.unidad
            },
            "historial": resultados
        }
    