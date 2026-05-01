from flask_sqlalchemy import SQLAlchemy
from marshmallow import fields
from marshmallow_sqlalchemy.fields import Nested
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

db = SQLAlchemy()

class Ingrediente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(128))
    unidad = db.Column(db.String(128))
    costo = db.Column(db.Numeric)
    calorias = db.Column(db.Numeric)
    sitio = db.Column(db.String(128))

class RecetaIngrediente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cantidad = db.Column(db.Numeric)
    ingrediente = db.Column(db.Integer, db.ForeignKey('ingrediente.id'))
    receta = db.Column(db.Integer, db.ForeignKey('receta.id'))

class Receta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(128))
    duracion = db.Column(db.Numeric)
    porcion = db.Column(db.Numeric)
    preparacion = db.Column(db.String)
    ingredientes = db.relationship('RecetaIngrediente', cascade='all, delete, delete-orphan')
    usuario = db.Column(db.Integer, db.ForeignKey('usuario.id'))

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(50))
    contrasena = db.Column(db.String(50))
    recetas = db.relationship('Receta', cascade='all, delete, delete-orphan')

class IngredienteSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Ingrediente
        load_instance = True
        
    id = fields.String()
    costo = fields.String()
    calorias = fields.String()

class RecetaIngredienteSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = RecetaIngrediente
        include_relationships = True
        include_fk = True
        load_instance = True
        
    id = fields.String()
    cantidad = fields.String()
    ingrediente = fields.String()

class RecetaSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Receta
        include_relationships = True
        include_fk = True
        load_instance = True
        
    id = fields.String()
    duracion = fields.String()
    porcion = fields.String()
    ingredientes = fields.List(fields.Nested(RecetaIngredienteSchema()))

class UsuarioSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Usuario
        include_relationships = True
        load_instance = True
        
    id = fields.String()

class Proveedor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(128))
    identificacion = db.Column(db.String(128))
    telefono = db.Column(db.String(128))
    correo = db.Column(db.String(128))
    direccion = db.Column(db.String(128))
    puntuacion = db.Column(db.Numeric)
    ingredientes = db.relationship('ProveedorIngrediente', back_populates='proveedor_obj', cascade='all, delete, delete-orphan')


class ProveedorIngrediente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    proveedor = db.Column(db.Integer, db.ForeignKey('proveedor.id'))
    ingrediente = db.Column(db.Integer, db.ForeignKey('ingrediente.id'))
    precio = db.Column(db.Numeric)
    vigente_hasta = db.Column(db.DateTime, nullable=True)
    
    # Relaciones para acceso fácil a los objetos
    proveedor_obj = db.relationship('Proveedor', back_populates='ingredientes')
    ingrediente_obj = db.relationship('Ingrediente')


class ProveedorSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Proveedor
        load_instance = True
        include_relationships = True
        
    id = fields.String()
    puntuacion = fields.String()


class ProveedorIngredienteSchema(SQLAlchemyAutoSchema):

    proveedor = fields.Nested(ProveedorSchema, attribute="proveedor_obj")
    ingrediente = fields.Nested(IngredienteSchema, attribute="ingrediente_obj")
    class Meta:
        model = ProveedorIngrediente
        include_relationships = True
        include_fk = True
        load_instance = True
        exclude = ("proveedor_obj", "ingrediente_obj")
        
    id = fields.String()
    precio = fields.String()

class MejorProveedorHistorico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ingrediente = db.Column(db.Integer, db.ForeignKey('ingrediente.id'))
    proveedor = db.Column(db.Integer, db.ForeignKey('proveedor.id'))
    precio = db.Column(db.Numeric)
    fecha = db.Column(db.DateTime)
    
    # Relaciones para acceso fácil a los objetos
    ingrediente_obj = db.relationship('Ingrediente')
    proveedor_obj = db.relationship('Proveedor')

class MejorProveedorHistoricoSchema(SQLAlchemyAutoSchema):
    proveedor = fields.Nested(ProveedorSchema, attribute="proveedor_obj")
    ingrediente = fields.Nested(IngredienteSchema, attribute="ingrediente_obj")
    
    class Meta:
        model = MejorProveedorHistorico
        include_fk = True
        load_instance = True
        exclude = ("proveedor_obj", "ingrediente_obj")
        
    id = fields.String()
    precio = fields.String()
    fecha = fields.String()