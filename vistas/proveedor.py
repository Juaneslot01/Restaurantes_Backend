from flask import request
from flask_jwt_extended import jwt_required, create_access_token
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError

from modelos import \
    db, \
    Ingrediente, IngredienteSchema, \
    RecetaIngrediente, RecetaIngredienteSchema, \
    Proveedor, ProveedorSchema, \
    ProveedorIngrediente, ProveedorIngredienteSchema
 
class VistaProveedores(Resource):
    @jwt_required()
    def get(self):
        proveedores = Proveedor.query.all()
        proveedor_schema = ProveedorSchema()
        return [proveedor_schema.dump(proveedor) for proveedor in proveedores]

    @jwt_required()
    def post(self):
        proveedor_schema = ProveedorSchema()
        
        # Validate required fields are not empty
        required_fields = ["nombre", "identificacion", "telefono", "correo", "direccion", "puntuacion"]
        for field in required_fields:
            if field not in request.json or request.json[field] is None or str(request.json[field]).strip() == "":
                return {"error": f"El campo {field} es obligatorio"}, 400
        
        # Validaciones de longitud y formato
        if not (8 <= len(str(request.json["identificacion"])) <= 12):
            return {"error": "La identificación debe tener entre 8 y 12 caracteres"}, 400
        
        if len(str(request.json["nombre"])) > 120:
            return {"error": "El nombre no debe superar los 120 caracteres"}, 400
        
        if len(str(request.json["telefono"])) != 10 or not str(request.json["telefono"]).isdigit():
            return {"error": "El teléfono debe tener exactamente 10 dígitos"}, 400
        
        # Validar que no exista otro proveedor con el mismo nombre
        proveedor_existente_nombre = Proveedor.query.filter_by(nombre=request.json["nombre"]).first()
        if proveedor_existente_nombre:
            return {"error": "Ya existe un proveedor con este nombre"}, 409
        
        # Validar que no exista otro proveedor con la misma identificación
        proveedor_existente_identificacion = Proveedor.query.filter_by(identificacion=request.json["identificacion"]).first()
        if proveedor_existente_identificacion:
            return {"error": "Ya existe un proveedor con esta identificación"}, 409
        
        # Validate puntuacion range
        try:
            puntuacion = float(request.json["puntuacion"])
            if puntuacion < 1 or puntuacion > 5:
                return {"error": "La puntuación debe estar entre 1 y 5"}, 400
        except (ValueError, TypeError):
            return {"error": "La puntuación debe ser un número válido"}, 400
        
        nuevo_proveedor = Proveedor(
            nombre=request.json["nombre"],
            identificacion=request.json["identificacion"],
            telefono=request.json["telefono"],
            correo=request.json["correo"],
            direccion=request.json["direccion"],
            puntuacion=puntuacion
        )
        
        db.session.add(nuevo_proveedor)
        db.session.commit()
        return proveedor_schema.dump(nuevo_proveedor)

class VistaProveedor(Resource):
    @jwt_required()
    def get(self, id_proveedor):
        """Obtener un proveedor específico por ID para editar"""
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        proveedor_schema = ProveedorSchema()
        return proveedor_schema.dump(proveedor)
        
    @jwt_required()
    def put(self, id_proveedor):
        """Editar un proveedor existente con validaciones"""
        proveedor = Proveedor.query.get_or_404(id_proveedor)
        proveedor_schema = ProveedorSchema()
        
        # Validar campos obligatorios
        campos_obligatorios = ['nombre', 'identificacion', 'telefono', 'correo', 'direccion']
        campos_faltantes = []
        
        for campo in campos_obligatorios:
            if not request.json.get(campo) or request.json[campo].strip() == '':
                campos_faltantes.append(campo)
        
        if campos_faltantes:
            return {
                "error": "Campos obligatorios faltantes",
                "campos_faltantes": campos_faltantes
            }, 400
        
        if not (8 <= len(str(request.json["identificacion"])) <= 12):
            return {"error": "La identificación debe tener entre 8 y 12 caracteres"}, 400
        
        if len(str(request.json["nombre"])) > 120:
            return {"error": "El nombre no debe superar los 120 caracteres"}, 400
        
        if len(str(request.json["telefono"])) != 10 or not str(request.json["telefono"]).isdigit():
            return {"error": "El teléfono debe tener exactamente 10 dígitos"}, 400
        
        proveedor_duplicado_nombre = Proveedor.query.filter(
        Proveedor.nombre == request.json["nombre"],
            Proveedor.id != id_proveedor
        ).first()
        if proveedor_duplicado_nombre:
            return {
                "error": "Ya existe otro proveedor con el mismo nombre",
                "proveedor_duplicado": proveedor_duplicado_nombre.nombre
            }, 409
        proveedor_duplicado_identificacion = Proveedor.query.filter(
        Proveedor.identificacion == request.json["identificacion"],
            Proveedor.id != id_proveedor
        ).first()
        if proveedor_duplicado_identificacion:
            return {
                "error": "Ya existe otro proveedor con la misma identificación",
                "proveedor_duplicado": proveedor_duplicado_identificacion.identificacion
            }, 409
        
        # Actualizar los datos del proveedor (solo información básica y de contacto)
        proveedor.nombre = request.json["nombre"]
        proveedor.identificacion = request.json["identificacion"]
        proveedor.telefono = request.json["telefono"]
        proveedor.correo = request.json["correo"]
        proveedor.direccion = request.json["direccion"]
        
        # La puntuación no se edita según los criterios de aceptación
        
        try:
            db.session.commit()
            return proveedor_schema.dump(proveedor)
        except IntegrityError:
            db.session.rollback()
            return {"error": "Error al actualizar el proveedor"}, 500

    @jwt_required()
    def delete(self, id_proveedor):
        """Eliminar un proveedor (delete físico)"""
        proveedor = Proveedor.query.get(id_proveedor)
        
        if not proveedor:
            return {"error": "Proveedor no encontrado"}, 404
        
        # Verificar si el proveedor es el más económico para algún ingrediente en recetas
        from sqlalchemy import func
        
        # Buscar ingredientes que están en recetas
        ingredientes_en_recetas = db.session.query(RecetaIngrediente.ingrediente).distinct().all()
        
        # Para cada ingrediente en recetas, verificar si este proveedor es el más económico
        for ingrediente_tuple in ingredientes_en_recetas:
            ingrediente_id = ingrediente_tuple[0]
            
            # Verificar si este proveedor tiene asociado este ingrediente
            proveedor_ingrediente = ProveedorIngrediente.query.filter(
                ProveedorIngrediente.proveedor == id_proveedor,
                ProveedorIngrediente.ingrediente == ingrediente_id,
                ProveedorIngrediente.vigente_hasta.is_(None)
            ).first()
            
            # Si el proveedor no tiene este ingrediente asociado, continuar con el siguiente
            if not proveedor_ingrediente:
                continue
            
            # Obtener el precio mínimo para este ingrediente
            precio_minimo = db.session.query(func.min(ProveedorIngrediente.precio)).filter(
                ProveedorIngrediente.ingrediente == ingrediente_id,
                ProveedorIngrediente.vigente_hasta.is_(None)
            ).scalar()
            
            # Verificar si este proveedor tiene el precio mínimo
            if proveedor_ingrediente.precio == precio_minimo:
                # Obtener nombre del ingrediente para el mensaje de error
                ingrediente = Ingrediente.query.get(ingrediente_id)
                ingrediente_nombre = ingrediente.nombre if ingrediente else f"ingrediente {ingrediente_id}"
                
                return {
                    "error": f"No se puede eliminar el proveedor porque es el más económico para el ingrediente '{ingrediente_nombre}' que se está usando en una receta"
                }, 409
        
        # Si no es el más económico, eliminar físicamente
        db.session.delete(proveedor)
        db.session.commit()
        
        return {"mensaje": "Proveedor eliminado exitosamente"}, 200
