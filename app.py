from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_restful import Api
from flask_migrate import Migrate

from modelos import db
from vistas.autenticacion import VistaSignIn, VistaLogIn
from vistas.ingrediente import VistaIngrediente, VistaIngredientes
from vistas.proveedor import VistaProveedores, VistaProveedor
from vistas.proveedor_ingrediente import VistaIngredienteProveedores, VistaProveedorIngredientes, VistaMejorProveedorIngrediente
from vistas.receta import VistaReceta, VistaRecetas
from vistas.reportes import VistaHistorialPreciosIngrediente

migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///dbapp.sqlite'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = 'frase-secreta'
    app.config['PROPAGATE_EXCEPTIONS'] = True

    app_context = app.app_context()
    app_context.push()

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, resources={r"/*": {"origins": "*"}})
    JWTManager(app)

    # Crear todas las tablas si no existen
    db.create_all()

    # Registrar recursos
    api = Api(app)
    api.add_resource(VistaSignIn, '/signin')
    api.add_resource(VistaLogIn, '/login')
    api.add_resource(VistaIngredientes, '/ingredientes')
    api.add_resource(VistaIngrediente, '/ingrediente/<int:id_ingrediente>')
    api.add_resource(VistaRecetas, '/recetas/<int:id_usuario>')
    api.add_resource(VistaReceta, '/receta/<int:id_receta>')
    api.add_resource(VistaProveedores, '/proveedores')
    api.add_resource(VistaProveedor, '/proveedor/<int:id_proveedor>')
    api.add_resource(VistaIngredienteProveedores, '/ingrediente/<int:id_ingrediente>/proveedores')
    api.add_resource(VistaProveedorIngredientes, '/proveedor/<int:id_proveedor>/ingredientes', '/proveedor/<int:id_proveedor>/ingredientes/<int:id_ingrediente>')
    api.add_resource(VistaMejorProveedorIngrediente, '/ingredientes/mejor_proveedor', '/ingrediente/<int:id_ingrediente>/mejor_proveedor')
    api.add_resource(VistaHistorialPreciosIngrediente, '/ingrediente/<int:id_ingrediente>/historial_precios')


    return app

app = create_app()
