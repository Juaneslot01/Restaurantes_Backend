from flask import request
from flask_jwt_extended import jwt_required, create_access_token
from flask_restful import Resource
from datetime import date, datetime


from modelos import \
    db, \
    Ingrediente, IngredienteSchema, \
    RecetaIngrediente, RecetaIngredienteSchema, \
    Proveedor, ProveedorSchema, \
    ProveedorIngrediente, ProveedorIngredienteSchema, \
    MejorProveedorHistorico, MejorProveedorHistoricoSchema

ingrediente_schema = IngredienteSchema()
  
class VistaIngredienteProveedores(Resource):
    @jwt_required()
    def get(self, id_ingrediente):
        """Obtener proveedores activos para un ingrediente ordenados por precio."""
        Ingrediente.query.get_or_404(id_ingrediente)

        proveedores_activos = (
            ProveedorIngrediente.query
            .join(Proveedor, Proveedor.id == ProveedorIngrediente.proveedor)
            .filter(
                ProveedorIngrediente.ingrediente == id_ingrediente,
                ProveedorIngrediente.vigente_hasta.is_(None)
            )
            .order_by(ProveedorIngrediente.precio.asc())
            .all()
        )

        resultados = []
        for proveedor_ingrediente in proveedores_activos:
            proveedor = proveedor_ingrediente.proveedor_obj
            resultados.append({
                "id": str(proveedor.id),
                "nombre": proveedor.nombre,
                "precio": float(proveedor_ingrediente.precio)
            })

        return resultados

class VistaProveedorIngredientes(Resource):
    @jwt_required()
    def get(self, id_proveedor, id_ingrediente=None):
        """Obtener todos los ingredientes asociados a un proveedor con sus precios"""
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        proveedor_ingredientes = ProveedorIngrediente.query.filter_by(
            proveedor=id_proveedor,
            vigente_hasta=None
        ).all()
        
        proveedor_ingrediente_schema = ProveedorIngredienteSchema()
        ingrediente_schema = IngredienteSchema()
        
        resultados = []
        for pi in proveedor_ingredientes:
            ingrediente = Ingrediente.query.get(pi.ingrediente)
            resultado = proveedor_ingrediente_schema.dump(pi)
            resultado['ingrediente'] = ingrediente_schema.dump(ingrediente)
            resultados.append(resultado)
        
        return resultados

    @jwt_required()
    def post(self, id_proveedor, id_ingrediente=None):
        """Asociar un ingrediente a un proveedor con su precio"""
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        proveedor_ingrediente_schema = ProveedorIngredienteSchema()
        
        # Validar campos obligatorios
        required_fields = ["ingrediente", "precio"]
        for field in required_fields:
            if field not in request.json or request.json[field] is None:
                return {"error": f"El campo {field} es obligatorio"}, 400
        
        # Validar que el ingrediente existe
        ingrediente_id = request.json["ingrediente"]
        ingrediente = Ingrediente.query.get(ingrediente_id)
        if not ingrediente:
            return {"error": "El ingrediente especificado no existe"}, 404
        
        # Validar precio
        try:
            precio = float(request.json["precio"])
            if precio <= 0:
                return {"error": "El precio debe ser un número positivo"}, 400
        except (ValueError, TypeError):
            return {"error": "El precio debe ser un número válido"}, 400
        
        # Verificar si ya existe una asociación activa para este proveedor e ingrediente
        asociacion_existente = ProveedorIngrediente.query.filter_by(
            proveedor=id_proveedor,
            ingrediente=ingrediente_id,
            vigente_hasta=None
        ).first()
        
        if asociacion_existente:
            return {"error": "Ya existe una asociación activa entre este proveedor e ingrediente"}, 409
        
        # Crear la nueva asociación
        nueva_asociacion = ProveedorIngrediente(
            proveedor=id_proveedor,
            ingrediente=ingrediente_id,
            precio=precio,
            vigente_hasta=None
        )
        
        db.session.add(nueva_asociacion)
        db.session.commit()
        
        # Preparar respuesta con información del ingrediente
        resultado = proveedor_ingrediente_schema.dump(nueva_asociacion)
        ingrediente_schema = IngredienteSchema()
        resultado['ingrediente'] = ingrediente_schema.dump(ingrediente)
        
        return resultado

    @jwt_required()
    def put(self, id_proveedor, id_ingrediente=None):
        """Actualizar el precio de un ingrediente asociado a un proveedor"""
        if id_ingrediente is None:
            return {"error": "Se requiere especificar el ID del ingrediente para actualizar"}, 400
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        ingrediente = Ingrediente.query.get_or_404(id_ingrediente)
        proveedor_ingrediente_schema = ProveedorIngredienteSchema()
        
        # Validar que el precio es obligatorio
        if "precio" not in request.json or request.json["precio"] is None:
            return {"error": "El campo precio es obligatorio"}, 400
        
        # Validar precio
        try:
            nuevo_precio = float(request.json["precio"])
            if nuevo_precio <= 0:
                return {"error": "El precio debe ser un número positivo"}, 400
        except (ValueError, TypeError):
            return {"error": "El precio debe ser un número válido"}, 400
        
        # Buscar la asociación activa actual
        asociacion_actual = ProveedorIngrediente.query.filter_by(
            proveedor=id_proveedor,
            ingrediente=id_ingrediente,
            vigente_hasta=None
        ).first()
        
        if not asociacion_actual:
            return {"error": "No existe una asociación activa entre este proveedor e ingrediente"}, 404
        
        # Verificar si el precio es diferente al actual
        if float(asociacion_actual.precio) == nuevo_precio:
            return {"error": "El nuevo precio debe ser diferente al precio actual"}, 400
        
        # Marcar la asociación actual como no vigente
        asociacion_actual.vigente_hasta = datetime.now()
        
        # Crear nueva asociación con el precio actualizado
        nueva_asociacion = ProveedorIngrediente(
            proveedor=id_proveedor,
            ingrediente=id_ingrediente,
            precio=nuevo_precio,
            vigente_hasta=None
        )
        
        db.session.add(nueva_asociacion)
        db.session.commit()
        
        # Preparar respuesta con información del ingrediente
        resultado = proveedor_ingrediente_schema.dump(nueva_asociacion)
        ingrediente_schema = IngredienteSchema()
        resultado['ingrediente'] = ingrediente_schema.dump(ingrediente)
        
        return resultado
    
    def delete(self, id_proveedor, id_ingrediente=None):
        """Eliminar un ingrediente asociado a un proveedor"""
        if id_ingrediente is None:
            return {"error": "Se requiere especificar el ID del ingrediente para eliminar"}, 400
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        proveedor_ingrediente = ProveedorIngrediente.query.filter_by(
            proveedor=id_proveedor,
            ingrediente=id_ingrediente,
            vigente_hasta=None
        ).first()

        if not proveedor_ingrediente:
            return {"error": "No existe una asociación activa entre este proveedor e ingrediente"}, 404
        
        # Verificar que no es el único proveedor del ingrediente
        otros_proveedores = ProveedorIngrediente.query.filter(
            ProveedorIngrediente.ingrediente == id_ingrediente,
            ProveedorIngrediente.proveedor != id_proveedor,
            ProveedorIngrediente.vigente_hasta.is_(None)
        ).all()
        
        # Verificar que el ingrediente no está asociado a ninguna receta
        recetas_ingrediente = RecetaIngrediente.query.filter_by(ingrediente=id_ingrediente).all()
        if recetas_ingrediente and not otros_proveedores:
            return {"error": "No se puede eliminar la asociación porque es el único proveedor de un ingrediente que está siendo usado en una receta"}, 409

        # Eliminar la asociación de ingrediente y proveedor
        db.session.delete(proveedor_ingrediente)
        db.session.commit()
        
        return {"message": "Asociación eliminada exitosamente"}, 200

class VistaMejorProveedorIngrediente(Resource):
    def _get_mejor_proveedor_ingrediente(self, id_ingrediente):
        """Obtener el proveedor más económico para un ingrediente específico que esté vigente se desempata con la puntuación"""

        ingrediente = Ingrediente.query.get(id_ingrediente)
        if not ingrediente:
            return {"error": f"Ingrediente con id {id_ingrediente} no existe"}, 404
    
        proveedor_ingrediente = ProveedorIngrediente.query.filter_by(
            ingrediente=id_ingrediente,
            vigente_hasta=None
        ).order_by(ProveedorIngrediente.precio.asc()).first()

        # Comprobar si hay empate en el precio
        if proveedor_ingrediente:
            precio_minimo = proveedor_ingrediente.precio
            proveedores_empate = ProveedorIngrediente.query.filter_by(
                ingrediente=id_ingrediente,
                vigente_hasta=None,
                precio=precio_minimo
            ).all()
            
            if len(proveedores_empate) > 1:
                # Desempatar por puntuación del proveedor
                proveedor_ids = [pi.proveedor for pi in proveedores_empate]
                proveedor_mejor_puntuacion = Proveedor.query.filter(
                    Proveedor.id.in_(proveedor_ids)
                ).order_by(Proveedor.puntuacion.desc()).first()
                
                if proveedor_mejor_puntuacion:
                    proveedor_ingrediente = ProveedorIngrediente.query.filter_by(
                        proveedor=proveedor_mejor_puntuacion.id,
                        ingrediente=id_ingrediente,
                        vigente_hasta=None
                    ).first()
        
        if not proveedor_ingrediente:
            return {
            "ingrediente": {
                "id": ingrediente.id,
                "nombre": ingrediente.nombre
            },
            "proveedor": "No disponible",
            "precio": None
        }
        
        schema = ProveedorIngredienteSchema()
        return schema.dump(proveedor_ingrediente)
    
    def get(self, id_ingrediente=None):
        """Si se pasa id_ingrediente: devuelve el mejor proveedor de ese ingrediente.
        Si no, devuelve el mejor proveedor de todos los ingredientes.
        """
        if id_ingrediente is not None:
            return self._get_mejor_proveedor_ingrediente(id_ingrediente)
        
        ingredientes = Ingrediente.query.all()
        resultados = []
        
        for ingrediente in ingredientes:
            resultado = self._get_mejor_proveedor_ingrediente(ingrediente.id)
            resultados.append(resultado)
        
        return resultados
    
    def post(self):
        """Guardar el mejor proveedor por ingrediente en la fecha que es invocado en una tabla de historial"""

        # Llama a al método get para obtener los mejores proveedores por ingrediente
        mejores_proveedores_ingredientes = self.get()

        for proveedor in mejores_proveedores_ingredientes:

            if proveedor['proveedor'] == "No disponible":
                continue
            
            id_ingrediente = proveedor['ingrediente']['id']
            id_proveedor = proveedor['proveedor']['id']
            precio = proveedor['precio']

            if id_ingrediente is None or id_proveedor is None or precio is None:
                return {"error": "Parece que hay inconsistencias"}, 400
            
            nuevo_historial = MejorProveedorHistorico(
                ingrediente=id_ingrediente,
                proveedor=id_proveedor,
                precio=precio,
                fecha=datetime.now()
            )
            db.session.add(nuevo_historial)
        db.session.commit()

        return {"message": "Historial guardado exitosamente"}, 201
