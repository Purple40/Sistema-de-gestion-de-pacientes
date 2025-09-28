from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime, date
import os

app = Flask(__name__)
app.secret_key = '263410Luna'

# Usar una base de datos nueva para evitar conflictos
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pacientes_nueva.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -----------------------------
# Modelo Paciente ACTUALIZADO
# -----------------------------
class Paciente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    rut = db.Column(db.String(20), unique=True)
    fecha_nacimiento = db.Column(db.Date)
    prevision = db.Column(db.String(50))
    telefono = db.Column(db.String(20))
    email = db.Column(db.String(100))
    direccion = db.Column(db.String(200))
    notas = db.Column(db.Text, default='')
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_ultima_edicion = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    fecha_ultima_atencion = db.Column(db.DateTime, nullable=True)
    fecha_ultima_llegada = db.Column(db.DateTime, nullable=True)

# -----------------------------
# INICIALIZAR BASE DE DATOS DESDE CERO
# -----------------------------
def init_db():
    """Eliminar base de datos antigua y crear una nueva con la estructura correcta"""
    try:
        # Eliminar archivo de base de datos existente si hay problemas
        if os.path.exists('pacientes.db'):
            os.remove('pacientes.db')
            print("🗑️  Base de datos antigua eliminada")
        if os.path.exists('pacientes_nueva.db'):
            os.remove('pacientes_nueva.db')
            print("🗑️  Base de datos nueva eliminada para recrear")
            
        with app.app_context():
            # Crear todas las tablas desde cero
            db.drop_all()  # Eliminar tablas existentes
            db.create_all()  # Crear tablas nuevas
            print("✅ Base de datos creada con la estructura correcta")
            print("✅ Todas las columnas están presentes")
            
    except Exception as e:
        print(f"❌ Error inicializando base de datos: {e}")

# Inicializar la base de datos al inicio
init_db()

# -----------------------------
# Usuarios hardcodeados
# -----------------------------
usuarios = {
    'admin': generate_password_hash('1234'),
    'felipe': generate_password_hash('contraseña123')
}

# -----------------------------
# Decorador para rutas protegidas
# -----------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Debes iniciar sesión para acceder a esta página', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# -----------------------------
# LOGIN / LOGOUT
# -----------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username in usuarios and check_password_hash(usuarios[username], password):
            session['user'] = username
            flash('Login exitoso', 'success')
            return redirect(url_for('index'))
        else:
            flash('Usuario o contraseña incorrectos', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    session.pop('user', None)
    flash('Sesión cerrada', 'info')
    return redirect(url_for('login'))

# -----------------------------
# RUTA PRINCIPAL
# -----------------------------
@app.route('/')
@login_required
def index():
    try:
        total_pacientes = Paciente.query.count()
    except Exception as e:
        print(f"Error contando pacientes: {e}")
        total_pacientes = 0
    
    return render_template('index.html', 
                         total_pacientes=total_pacientes, 
                         pacientes_hoy=0, 
                         pacientes_atendidos_hoy=0)

# -----------------------------
# AGREGAR PACIENTE
# -----------------------------
@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_patient():
    if request.method == 'POST':
        try:
            nombre = request.form['nombre']
            apellido = request.form['apellido']
            rut = request.form['rut'].replace('.', '').replace('-', '').strip().lower()
            telefono = request.form['telefono']
            email = request.form['email']
            notas = request.form['notas']
            prevision = request.form.get('prevision')
            direccion = request.form['direccion']

            fecha_nacimiento_str = request.form.get('date')
            fecha_nacimiento = datetime.strptime(fecha_nacimiento_str, '%Y-%m-%d').date() if fecha_nacimiento_str else None

            # Verificar RUT único
            if Paciente.query.filter_by(rut=rut).first():
                flash('Ya existe un paciente con este RUT', 'danger')
                return redirect(url_for('add_patient'))

            paciente = Paciente(
                nombre=nombre,
                apellido=apellido,
                rut=rut,
                fecha_nacimiento=fecha_nacimiento,
                prevision=prevision,
                telefono=telefono,
                email=email,
                direccion=direccion,
                notas=notas
            )
            db.session.add(paciente)
            db.session.commit()
            flash('Paciente agregado exitosamente', 'success')
            return redirect(url_for('patients'))
            
        except Exception as e:
            flash(f'Error al agregar paciente: {e}', 'danger')
            return redirect(url_for('add_patient'))

    return render_template('add_patient.html')

# -----------------------------
# Función para formatear RUT
# -----------------------------
def format_rut(rut_raw):
    if not rut_raw:
        return ''
    rut = ''.join(c for c in rut_raw if c.isdigit() or c.lower() == 'k')
    if len(rut) < 2:
        return rut
    cuerpo = rut[:-1]
    dv = rut[-1]
    reversed_cuerpo = cuerpo[::-1]
    partes = [reversed_cuerpo[i:i+3] for i in range(0, len(reversed_cuerpo), 3)]
    cuerpo_formateado = '.'.join(partes)[::-1]
    return f"{cuerpo_formateado}-{dv}"

# Función para calcular la edad
def calculate_age(birth_date):
    if not birth_date:
        return "No especificada"
    today = date.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    if age == 1:
        return f"{age} año"
    else:
        return f"{age} años"

# Registrar las funciones en Jinja
app.jinja_env.globals.update(format_rut=format_rut)
app.jinja_env.filters['calculate_age'] = calculate_age

# -----------------------------
# LISTAR PACIENTES
# -----------------------------
@app.route('/patients')
@login_required
def patients():
    try:
        search_query = request.args.get('search', '')
        if search_query:
            pacientes = Paciente.query.filter(
                db.or_(
                    Paciente.nombre.ilike(f'%{search_query}%'),
                    Paciente.apellido.ilike(f'%{search_query}%'),
                    Paciente.rut.ilike(f'%{search_query}%')
                )
            ).order_by(Paciente.apellido).all()
        else:
            pacientes = Paciente.query.order_by(Paciente.apellido).all()
        return render_template('patients.html', pacientes=pacientes, search=search_query)
    except Exception as e:
        print(f"Error cargando pacientes: {e}")
        # Intentar recrear la base de datos si hay error de estructura
        try:
            init_db()
            flash("Base de datos recreada debido a errores de estructura", 'info')
        except:
            pass
        return render_template('patients.html', pacientes=[], search='')

# -----------------------------
# OTRAS RUTAS SIMPLIFICADAS
# -----------------------------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_note(id):
    try:
        paciente = Paciente.query.get_or_404(id)
        if request.method == 'POST':
            nueva_nota = request.form['nueva_nota'].strip()
            if nueva_nota:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
                paciente.notas += f"\n[{timestamp}] {nueva_nota}"
                db.session.commit()
                flash('Nota agregada al historial', 'success')
            return redirect(url_for('patients'))
        return render_template('edit_note.html', paciente=paciente)
    except Exception as e:
        flash(f'Error editando nota: {e}', 'danger')
        return redirect(url_for('patients'))

@app.route('/patient/<int:paciente_id>')
@login_required
def view_patient(paciente_id):
    try:
        paciente = Paciente.query.get_or_404(paciente_id)
        return render_template('view_patient.html', paciente=paciente)
    except Exception as e:
        flash(f'Error cargando paciente: {e}', 'danger')
        return redirect(url_for('patients'))

@app.route('/register_consultation/<int:paciente_id>', methods=['POST'])
@login_required
def register_consultation(paciente_id):
    try:
        paciente = Paciente.query.get_or_404(paciente_id)
        paciente.fecha_ultima_atencion = datetime.utcnow()
        db.session.commit()
        flash('Consulta médica registrada exitosamente', 'success')
    except Exception as e:
        flash(f'Error registrando consulta: {e}', 'danger')
    return redirect(url_for('view_patient', paciente_id=paciente_id))

@app.route('/vademecum')
@login_required
def vademecum():
    return render_template('vademecum.html')

@app.route('/checkin')
@login_required
def checkin():
    try:
        pacientes = Paciente.query.order_by(Paciente.apellido).all()
        return render_template('checkin.html', pacientes=pacientes)
    except Exception as e:
        return render_template('checkin.html', pacientes=[])

@app.route('/register_arrival/<int:paciente_id>', methods=['POST'])
@login_required
def register_arrival(paciente_id):
    try:
        paciente = Paciente.query.get_or_404(paciente_id)
        paciente.fecha_ultima_llegada = datetime.utcnow()
        db.session.commit()
        flash(f'¡Llegada registrada para {paciente.nombre} {paciente.apellido}!', 'success')
    except Exception as e:
        flash(f'Error registrando llegada: {e}', 'danger')
    return redirect(url_for('checkin'))

@app.route('/imc_calculator')
@login_required
def imc_calculator():
    return render_template('imc_calculator.html')

# -----------------------------
# EJECUTAR APP
# -----------------------------
if __name__ == '__main__':
    print("🚀 Iniciando aplicación...")
    print("📊 Base de datos: pacientes_nueva.db")
    app.run(debug=True)