from flask import Flask, request
from flask_sqlalchemy  import SQLAlchemy
from marshmallow import Schema, fields, validate
from flask_marshmallow import Marshmallow
from marshmallow.exceptions import ValidationError
from marshmallow_enum import EnumField
from werkzeug.security import generate_password_hash, check_password_hash
#from sqlalchemy import Enum
from enum import Enum
from sqlalchemy import Enum as SqlEnum, and_

from datetime import date, datetime
import jwt 
import psycopg2
import os

                                                
app = Flask(__name__)
#credenciales de acceso
app.config['SQLALCHEMY_DATABASE_URI']= os.environ.get('DATABASE_URL')
##'postgresql://postgres:890273@localhost:5444/hotel'
app.config['JWT_SECRET']= 'DFB47fbswdml980SDklne6U45'

db=SQLAlchemy(app)
ma = Marshmallow(app)

#####MODELOS####
class TipoRol(Enum):
    empleado = 'empleado'
    cliente = 'cliente'

class Usuario(db.Model):
    __tablename__='usuario'
    id = db.Column(db.Integer, primary_key=True)
    nombre= db.Column(db.String(25), unique=True, nullable=False)
    clave = db.Column(db.String(260), nullable=False)
    #Enum desde SQLAlchemy
    rol = db.Column(SqlEnum(TipoRol,name="rol_enum"), nullable=False)

    def __init__(self, nombre, clave, rol):
        self.nombre = nombre
        self.clave = clave
        self.rol=rol 

class Estado(Enum):
    activo = 'activo'
    inactivo = 'inactivo'

class Habitacion(db.Model):
    __tablename__ = 'habitacion'
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.Integer, unique=True, nullable=False)
    precioDia = db.Column(db.Numeric, unique=False, nullable=False)
    estado = db.Column(SqlEnum(Estado, name="estado_hab"), nullable=False)
    reservas = db.relationship('RegistroReservas', backref='habitacion', lazy=True)

    def __init__(self,numero,precioDia,estado):
        self.numero = numero
        self.precioDia = precioDia
        self.estado = estado

class RegistroReservas(db.Model):
    __tablename__ = 'registroReservas'
    id = db.Column(db.Integer, primary_key=True)
    habitacion_numero = db.Column(db.Integer, db.ForeignKey('habitacion.numero'), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    ##funcion ue sume los dias que se reservo la habitacion o hacerlo que diga de que a que dia esta reservado 
    fecha_entrada = db.Column(db.Date, nullable=False)
    fecha_salida = db.Column(db.Date, nullable=False)
    precio_total = db.Column(db.Float, unique=False, nullable=False)
    # habitacion = db.relationship('Habitacion', backref='habitacion',
    #      primaryjoin='Habitacion.numero == RegistroReservas.habitacion_numero', lazy=True)

    def __init__(self,habitacion_numero, usuario_id,fecha_entrada, fecha_salida, precio_total):
        self.habitacion_numero = habitacion_numero
        self.usuario_id = usuario_id
        self.fecha_entrada = fecha_entrada
        self.fecha_salida = fecha_salida
        self.precio_total = precio_total

#####MODELOS SCHEMA######

class UsuarioSchema(ma.SQLAlchemyAutoSchema):
    class Meta():
         model = Usuario
         #fields = ("id", "nombre", "rol")
         #exclude = ("clave",)
         load_instance = True 
         include_fk = True
         load_only = ("clave",)

    nombre = fields.Str( required=True, validate= validate.Regexp(
            regex=r'^[A-Za-záéíóúÁÉÍÓÚñÑ\s]+$',
            error= "El nombre no debe contar ni con caracteres especiales ni numeros"),
            error_messages={"required":"Este campo debe estar completo", "invalid": "Debe ser un nombre"}
            )
    ##HASHEAR CLAVE
    clave = fields.Str(
        validate = validate.Regexp(
            regex=r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d].{8,}$',
            error= "La contraseña debe contener como minimo 8 caracteres, una mayuscula, minuscula y numero"
        ), required=True, error_messages={"required": "El campo clave tiene que estar completo"}
    )
    ##transforma el string a enum marshmallow
    rol = EnumField(
        TipoRol,required=True,
        by_value=True, 
        error_messages={"required": "El campo rol tiene que estar completo", "invalid": "Ese rol no se encunetra entre las opcioines"}
    )

class HabitacionConReservasSchema(ma.SQLAlchemyAutoSchema):
    class Meta():
        model = Habitacion
        load_instance = True
        include_fk = True

    numero = fields.Int(
        required=True, 
        validate= validate.Range(min= 0, error="La habitacion no puede ser de numeros negativos"), 
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
        )
    precioDia = fields.Float(
        required=True, 
        validate= validate.Range(min =0, error= "El precio tiene que ser con numeros positivos"), 
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
        )
    estado = EnumField(
        Estado, 
        required=True, 
        by_value=True,
        error_messages={"required": "El campo rol tiene que estar completo", "invalid": "Ese rol no se encunetra entre las opcioines"}
        )
    reservas = ma.Nested( lambda: ReservaSchema(many=True) )
    
class HabitacionSchema(ma.SQLAlchemyAutoSchema):
    class Meta():
        model = Habitacion
        load_instance = True
        include_fk = True

    numero = fields.Int(
        required=True, 
        validate= validate.Range(min= 0, error="La habitacion no puede ser de numeros negativos"), 
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
        )
    precioDia = fields.Float(
        required=True, 
        validate= validate.Range(min =0, error= "El precio tiene que ser con numeros positivos"), 
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
        )
    estado = EnumField(
        Estado, 
        required=True, 
        by_value=True,
        error_messages={"required": "El campo rol tiene que estar completo", "invalid": "Ese rol no se encunetra entre las opcioines"}
        )
    
class ReservaSchema(ma.SQLAlchemyAutoSchema):
    class Meta():
        model = RegistroReservas
        load_instance = True
        include_fk = True
    
    usuario_id = fields.Int(
        required=True,
        validate= validate.Range(min= 0, error="El ID del usuario no puede ser de numeros negativos"),
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
    )
    habitacion_numero = fields.Int(
        required=True,
        validate= validate.Range(min= 0, error="El numero de la habitacion no puede ser de numeros negativos"),
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
    )
    fecha_entrada = fields.Date(
        '%Y-%m-%d',
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener fechas"}
    )
    fecha_salida = fields.Date(
        '%Y-%m-%d',
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener fechas"}
    )
    precio_total = fields.Float(
        required=True, 
        validate= validate.Range(min =0, error= "El precio tiene que ser con numeros positivos"), 
        error_messages={"required":"Este campo debe ser completado", "invalid":"Este campo debe contener numeros"}
        
    )

class BusquedaSchema(Schema):
    fecha=fields.Date('%Y-%m-%d') 
    fecha_entrada = fields.Date('%Y-%m-%d')
    fecha_salida = fields.Date('%Y-%m-%d')
    precio_max = fields.Float()                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 
#####DECORADORES#######

def error_middleware(route):
    def inner_error(*args, **kwargs):
        try:
            return route(*args, **kwargs)
        except Exception as e:
            return respuesta(404, str(e))
    inner_error.__name__ = route.__name__ 
    return inner_error

def autenticated(route):
    def inner(*args, **kwargs):
        try:
            token = request.headers['Authorization'][7:]
            auth = validar_token(token)
        except KeyError:
            return respuesta(400, "token inexistente")
        except jwt.InvalidTokenError:
            return respuesta(400, "token invalido")
            
        return route(auth, *args, **kwargs)
    #mantiene el nombre original y retorna comportamineto nuevo 
    inner.__name__  = route.__name__
    return inner


#####FUNCIONES#######

##Crea respuesta
def respuesta(status,mensaje='',results='',**kwargs):
    respuesta  = kwargs
    respuesta['status'] = status
    if mensaje !='':
        respuesta['mensaje'] = mensaje
    if results != '':
        respuesta['results'] = results
        #Si es lista devulve cuantos elementos tine, sino devuleve uno solo 
        if isinstance(results, list):
            respuesta['count'] = len(results)
        else: 
            respuesta['count'] = 1

    return respuesta
 

##Verificar que habitaciones estan disponibles
def verificar_fechas(hab,entrada, salida):
    ocupado = RegistroReservas.query.filter(
            RegistroReservas.habitacion_numero == hab["numero"],
            RegistroReservas.fecha_entrada < salida,
            RegistroReservas.fecha_salida > entrada
        ).first()

    return not ocupado
            
##Verificar si en una fecha esta disponible
def dia_disponible(hab,fecha):
    ocupadas = RegistroReservas.query.filter(
            RegistroReservas.habitacion_numero == hab["numero"],
            RegistroReservas.fecha_entrada < fecha,
            RegistroReservas.fecha_salida > fecha).first()

    return not ocupadas

##Verificar precio
def precioMax_habitaciones( hab, precio_max):
    precio = hab["precioDia"]
    return precio <= precio_max

def lista_habs():
    sHabitaciones = HabitacionSchema(many=True)
    habs = Habitacion.query.order_by(Habitacion.numero).all()
        #usa el schema para convertir c/objeto en un dict
    habitaciones = sHabitaciones.dump(habs)
    return habitaciones

def lista_reservas():
    sReservas = ReservaSchema(many=True)
    res = RegistroReservas.query.order_by(RegistroReservas.id).all()
    reservas = sReservas.dump(res)
    return reservas

def lista_usus():
    sUsuarios = UsuarioSchema(many=True)
    usus =Usuario.query.order_by(Usuario.id).all()
    usuarios = sUsuarios.dump(usus)
    return usuarios

#Busca habitacion por su numero
def buscar_habxNum(numero):
    hab = Habitacion.query.filter_by(numero = numero).first()
    id = hab.id
    return id

def crear_token(payload):
    #payload = info guardado en el token
    return jwt.encode(payload = payload, key = app.config['JWT_SECRET'])

def validar_token(token):
    return jwt.decode(
        jwt  = token,
        key = app.config['JWT_SECRET'],
        algorithms = ['HS256']
    )

#####RUTAS#####
@app.route('/init')
def iniciar():
    db.create_all()
    return 'ok'


#HACER LOGIN 
@app.route('/login', methods=['POST'])
def login():
    data = request.json

    result = Usuario.query.filter(
        and_(
            Usuario.nombre == data["nombre"]
        )  
    ).first()
    if not result:
        return respuesta(500, mensaje = "No se encontro ese nombre en el sistema")

    if check_password_hash(result.clave, data["clave"]):
        payload = {
                "id": result.id,
                "nombre": result.nombre,
                "rol": result.rol.value
        }
        token = crear_token(payload)
        return respuesta(200, mensaje="Te logueaste correctamente", token = token)
    elif  Usuario.query.filter_by(nombre=data["nombre"]).first():
        return respuesta(401, "Credenciales invalidas")
    else:
        return respuesta(401, "Antes de loguearse, debe de registrarse")
        
    

@app.route('/registrarse', methods=['POST'])
@error_middleware
def resgistro(): 
    data = request.json
    sUsuario = UsuarioSchema()
    try:
        clave = data["clave"]
        errores = sUsuario.validate(data)
        if errores:
            return respuesta(500, "Los datos no son correctos", errores)
        
        data["clave"] = generate_password_hash(clave)
        usu = sUsuario.load(data)

        if not usu:
            return respuesta(500, "No se puedieron cargar los datos")  
        
        db.session.add(usu)
        db.session.commit()
        return respuesta(201,"Se agrego correctamente el usuario al sistema")
    except ValidationError as err:
        return respuesta(err.messages, 400)

@app.route('/crear/habitacion', methods=['POST'])
@autenticated
@error_middleware
def crear_habitacion(auth):
    if auth["rol"] == "cliente":
        return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        data = request.json
        data["estado"] = "activo"
        try:
            sHabitacion = HabitacionSchema()
            errores = sHabitacion.validate(data)
            if errores:
                return respuesta(500, "Error con los datos", errores)
            
            hab = sHabitacion.load(data)

            habDuplicada  = Habitacion.query.filter(
                Habitacion.numero == hab.numero
            ).first()

            if habDuplicada:
                return respuesta(409, "Esa habitacion ya se encuentra cargada")
               
            db.session.add(hab)
            db.session.commit()
            return respuesta(201,"Se cargo correctamente la habitacion")
        except Exception as e:
            return respuesta(500, "Ocurrio un error", str(e))
    

@app.route('/listar/habitaciones')
@autenticated
@error_middleware
def listar_habitaciones(auth):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        results = lista_habs()

        if not results:
            return respuesta(500, "No se encontraron habitaciones que listar")
        
        return respuesta(200, results = results)

@app.route('/listar/usuarios')
@autenticated
@error_middleware
def listar_Usuarios(auth):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        results = lista_usus()
        if not results:
            return respuesta(500, "No se encontraron usuarios que listar")
        
        return respuesta(200, results = results)
    

@app.route('/modificar/habitacion/<int:numero>', methods=['PUT'])
@autenticated
@error_middleware
def modificar_precioXdia(auth, numero):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        data = request.json
        try:
            hab = Habitacion.query.filter(
            Habitacion.numero == numero
            ).first()

            sHabitacion = HabitacionSchema()
            if not hab:
                return respuesta(404, "No se encontro la habitacion")
            
            if hab.estado == Estado.inactivo:
                #porq es un enum
                return respuesta(409, mensaje="La habitacion se encuentra inactiva y no se puede modificar")
            # hab:Habitacion= Habitacion.query.get(habId)
            errores = sHabitacion.validate(data, partial=True)
            if errores:
                return respuesta(500, "Error con los datos", errores)
            #carga los datos en la instancia de hab
            sHabitacion.load(data,instance=hab, partial=True)
            db.session.commit()
            return respuesta(204,"Se modifico correctamente la habitacion")
        except Exception as e:
            return respuesta(500, "Ocurrio un error", str(e))
    
@app.route('/modificar/usuario/<int:id>', methods=['PUT'])
@autenticated
@error_middleware
def modificar_usuario(auth, id):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        data = request.json
        try:
            sUsuario = UsuarioSchema()
            clave = data["clave"]
            usu:Usuario = Usuario.query.get(id)
            if usu:
                if check_password_hash(usu.clave, data["clave"]):
                    return respuesta(409, "La clave ingresada es igual a la anterior")
                
                errores = sUsuario.validate(data, partial=True)
                if errores:
                    return respuesta(400, "Ocurrio un error con los datos", errores)
                
                data["clave"] = generate_password_hash(clave)
                
                usu.clave = data["clave"]
                db.session.commit()
                return respuesta(204,"Se modifico correctamente el usuario")
            else:
                return respuesta(404, "No se encontro el usuario a modificar")
            
        except Exception as e:
            return respuesta(500, "Ocurrio un error", str(e))

#dar de baja habitacion == inactiva  tendria que poner DELETE?
@app.route('/habitacion/estado/<int:numero>', methods=['DELETE']) ## PUT
@autenticated
@error_middleware
def cambiar_estado(auth,numero):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        try:
            hab = Habitacion.query.filter(
            Habitacion.numero == numero
            ).first()
            sHabitacion = HabitacionConReservasSchema()
            dia = datetime.now().date()
            reservas = hab.reservas
            fechas = []
            for r in reservas:
                fechas.append(r.fecha_salida)
            #si la fecha es mayor o igual a hoy no puede ser desactivada 
            invalido = [f for f in fechas if f >= dia]
            if invalido:
                return respuesta(409, mensaje="La habitacion aun tiene reservas no se puede inactivar")

            if not hab :
                return respuesta(404, "No se pudo cambiar el estado de la habitacion")

            if hab.estado == Estado.activo:
                hab.estado = Estado.inactivo
                db.session.commit()
                return respuesta(204,"Se cambio el estado de la habitacion a INACTIVO")
            else:
                hab.estado = Estado.activo
                db.session.commit()
                return respuesta(204,"Se cambio el estado de la habitacion a ACTIVO")
            
        except Exception as e:
            return respuesta(500, "Ocurrio un error", str(e))
    


@app.route('/reservar/<int:usuario_id>/<int:habitacion_numero>', methods=['POST'])
# @autenticated
@error_middleware
def reservar_habitacion( usuario_id, habitacion_numero):
        data = request.json

        try:
            hab = Habitacion.query.filter(
            Habitacion.numero == habitacion_numero
            ).first()

            if hab.estado == Estado.inactivo:
                return respuesta(404, mensaje="La habiatcion elegida no se encuentra disponible para reservar")
            
            #si en la bdd el rango en el que quiere reservar la habitacion esta libre, que deje continuar con la operacion
            if RegistroReservas.query.filter(
                RegistroReservas.habitacion_numero == habitacion_numero,
                    RegistroReservas.fecha_entrada < data["fecha_salida"],
                    RegistroReservas.fecha_salida > data["fecha_entrada"]
                ).first() is None:

                    sReserva = ReservaSchema()
                    try:
                        busqueda = BusquedaSchema()
                        validos = busqueda.load(data, partial=True)
                    except ValidationError as er:
                        return respuesta(400, mensaje="Los datos enviados no son correctos", error= er.messages)
                    
                    if validos.get("fecha_salida")< validos.get("fecha_entrada"):
                        return respuesta(409, mensaje="La fecha de salida debe ser mayor a la de entrada")
           
                    data["usuario_id"] = usuario_id
                    data["habitacion_numero"] = habitacion_numero
                    habId = buscar_habxNum(habitacion_numero)
                    hab = Habitacion.query.get(habId)
                    if not hab:
                        return respuesta(404, mensaje="No se encontro la habitacion deseada")
                    entrada = validos.get("fecha_entrada")
                    salida = validos.get("fecha_salida")
                    dias = (salida - entrada).days
                    data["precio_total"] = float(hab.precioDia) * dias
                    reserva = sReserva.load(data)
                    db.session.add(reserva)
                    db.session.commit()
                    return respuesta(201,"Se reservo con exito la habitacion")
            else:
                #sino retorna una respuesta
                return respuesta(409,"La habitacion se encuentra reservada en esas fechas")
            
        except Exception as e:
            return respuesta(500, str(e))
    
#HACER UNA BUSQUEDA DE HABITACIONES
@app.route('/buscar/habitacion', methods=['POST'])
@error_middleware
def buscar_habitacion():
    data = request.json
    if not data:
        return respuesta(400, mensaje="No se recibieron datos validos")
    
    disponibles = []
    try:
        #lista de habitaciones donde buscar
        habitaciones = lista_habs()
        #valido lo datos del Json con schema de busqueda y luego los levanto 
        try:
            busqueda = BusquedaSchema()
            validos = busqueda.load(data)
        except ValidationError as er:
            return respuesta(400, mensaje="Los datos enviados no son correctos", error= er.messages)
        
        if validos.get("fecha_salida")< validos.get("fecha_entrada"):
                return respuesta(409, mensaje="La fecha de salida debe ser mayor a la de entrada")
            
        fecha = validos.get("fecha")
        fecha_entrada = validos.get("fecha_entrada")
        fecha_salida = validos.get("fecha_salida")
        precio_maximo = validos.get("precio_max")

        #creo lista de los filtros que necesito
        listaPrecio=[]
        listaFecha = []
        listaRangoFechas=[]
    
        for hab in habitaciones:
            #si esta activa
            if hab["estado"] == "activo":
                #si el precio maximo es none o tiene valor, verifica en la base si la hab tiene el precio <=
                #agrega los id porq al convertirlos en set sea mas facil eliminar los duplicados 
                if (precio_maximo is None or precioMax_habitaciones(hab, precio_maximo)):
                    #agrega el id de la hab a la lista de precio
                    listaPrecio.append(hab["id"])

                if((fecha_entrada is None or fecha_salida is None) or verificar_fechas(hab, fecha_entrada, fecha_salida)):
                    #si cumple con el rango disponible agrega el id
                    listaRangoFechas.append(hab["id"])

                if (fecha is None or dia_disponible(hab, fecha)):
                    #si en esa fecha esta libre agrega el id 
                    listaFecha.append(hab["id"])
        #transforma las listas en set
        precio= set(listaPrecio)
        fechaDis= set(listaFecha)
        fechas= set(listaRangoFechas)
        #crea lista de filtros
        filtros = []
        #si las variables no son none es porq se mandaron x json
        if precio_maximo :
            filtros.append(precio)
        if fecha_entrada or fecha_salida:
            filtros.append(fechas)
        if fecha:
            filtros.append(fechaDis)

        #si los filtros no estan vacios    
        if filtros:
            #crea un set entre las habs comunes de filtros
            comunes = set.intersection(*filtros)
            #recorre y agrega a disponible si el id de la hab esa en comunes
            disponibles = [hab for hab in habitaciones if hab["id"] in comunes]
        else:
            disponibles=[]

        if not disponibles :
            return respuesta(404, mensaje="No se encontraron habitaciones disponibles con esas caracteristica")
        
        return respuesta(200, results = disponibles)
    except Exception as e:
        return respuesta(500, mensaje="Error al obtener habitaciones", error=str(e))
    


#REGISTRO DE RESERVAS
@app.route('/registro/reservas', methods=["GET"])
@autenticated
@error_middleware
def registro_reservas(auth):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        results = lista_reservas()

        if not results :
            return respuesta(404, "No se encontraron reservas")
        
        return respuesta(201, results= results)
    

##BUSCAR HAB EN PARTICULAR EMPLEADO
@app.route('/buscar/habitacion/particular/<int:numero>', methods=["GET"])
@autenticated
@error_middleware
def buscar_hab_particular(auth, numero):
    if auth["rol"] == "cliente":
            return respuesta(403, "No contas con la autorizacion necesaria para realizar esta accion")
    else:
        hab = Habitacion.query.filter(
            Habitacion.numero == numero
        ).first()
        if hab:
            result = HabitacionConReservasSchema().dump(hab)
            return respuesta(200, results= result)
        
        return respuesta(404, "No se encontro esa habitacion en particular")
        
    

@app.route('/')
def index():
    return "hola gunicorn"

if __name__ == '__main__':
    #host='0.0.0.0',
    app.run( port=5000, host='0.0.0.0', debug=True)
 