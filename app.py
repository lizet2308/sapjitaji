from flask import Flask, render_template, request, redirect, url_for, flash, session
app = Flask(__name__)
app.secret_key = "clave_secreta"

from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText

app.config['MYSQL_HOST']= 'localhost'
app.config['MYSQL_USER']= 'root'
app.config['MYSQL_PASSWORD']= ''
app.config['MYSQL_DB']= 'sapja'

mysql=MySQL(app)

def generate_token(email):
    token = secrets.token_urlsafe(32)
    expiry = datetime.now() + timedelta(hours=1)
    cur = mysql.connection.cursor()
    cur.execute("UPDATE usuarios SET reset_token = %s, token_expiry = %s WHERE correo = %s", (token, expiry, email))
    mysql.connection.commit()
    cur.close()
    return token

def enviar_correo_resete(email, token):
    enlace = url_for('reset', token=token, _external=True)
    cuerpo=(f"""Para restablecer su contraseña, haga clic en el siguiente enlace:
            {enlace}
            Si no solicitó este cambio, ignore este correo electrónico.
            Este enlace es válido por 1 hora""")
    remitente = 'elotakuquelevalevergatodo@gmail.com'
    clave = 'vbpd adre bres hxcc'
    mensaje = MIMEText(cuerpo)
    mensaje['Subject'] = 'Restablecimiento de contraseña'
    mensaje['From'] = remitente
    mensaje['To'] = email

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(remitente, clave)
    server.sendmail(remitente, email, mensaje.as_string())
    server.quit()

@app.route("/")
def index():
    return render_template("index.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password_ingresada = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT id_usuario, nombres, password FROM usuarios WHERE correo = %s", (username,))
        usuario = cur.fetchone()
        cur.close()

        if usuario and check_password_hash(usuario[2], password_ingresada):
            session['usuario'] = usuario[1]
            flash(f"Bienvenido, {usuario[1]}!")
            return redirect(url_for('index'))
        else:
            flash("Usuario o contraseña incorrectos")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Has cerrado sesión exitosamente")
    return redirect(url_for('login'))

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombres = request.form['nombres']
        apellidos = request.form['apellidos']
        correo = request.form['correo']
        password = request.form['password']
        hash_pw = generate_password_hash(password)

        cur = mysql.connection.cursor()
        try:
            cur.execute("""INSERT INTO usuarios (nombres, apellidos, correo, password) VALUES (%s, %s, %s, %s)""",
                        (nombres, apellidos, correo, hash_pw))
            mysql.connection.commit()
            flash ("su usuario ha sido registrado exitosamente")
            return redirect(url_for('login'))
        except:
            flash("este correo ya esta registrado")
        finally:
            cur.close()
    return render_template('registro.html')

@app.route('/olvidarc', methods=['GET', 'POST'])
def olvidarc():
    if request.method == 'POST':
        email = request.form['email']
        cur = mysql.connection.cursor()
        cur.execute("SELECT id_usuario FROM usuarios WHERE correo= %s", (email,))
        existe = cur.fetchone()
        cur.close()

        if not existe:
            flash("El correo electrónico no está registrado")
            return redirect(url_for('olvidarc'))

        token = generate_token(email)
        enviar_correo_resete(email, token)
        flash("Se ha enviado un enlace de restablecimiento de contraseña a su correo electrónico")
        return redirect(url_for('login'))
    return render_template('olvidarc.html')

@app.route('/reset/<token>', methods=['GET', 'POST'])
def reset(token):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id_usuario, token_expiry FROM usuarios WHERE reset_token = %s", (token,))
    usuario = cur.fetchone()
    cur.close()

    if not usuario or datetime.now() > usuario[1]:
        flash("El enlace de restablecimiento de contraseña es inválido o ha expirado")
        return redirect(url_for('olvidarc'))

    if request.method == 'POST':
        nueva_password = request.form.get('nueva_password')
        if not nueva_password:
            flash("Debes ingresar la nueva contraseña")
            return render_template('reiniciar.html', token=token)
        hash_nueva_password = generate_password_hash(nueva_password)

        cur = mysql.connection.cursor()
        cur.execute("UPDATE usuarios SET password = %s, reset_token = NULL, token_expiry = NULL WHERE id_usuario = %s",
                    (hash_nueva_password, usuario[0]))
        mysql.connection.commit()
        cur.close()

        flash("Su contraseña ha sido restablecida exitosamente")
        return redirect(url_for('login'))

    return render_template('reiniciar.html', token=token)

@app.route('/crud')
def crud():
    cur = mysql.connection.cursor()
    cur.execute('SELECT * FROM usuarios')
    myresult = cur.fetchall()
    insertObject = []
    columnNames = [column[0] for column in cur.description]
    for record in myresult:
        insertObject.append(dict(zip(columnNames, record)))
    cur.close()

    return render_template('crud.html', data=insertObject)

@app.route('/user', methods=['POST'])
def addUser():
    nombres = request.form['nombres']
    apellidos = request.form['apellidos']
    cedula = request.form['cedula']
    direccion = request.form['direccion']
    telefono = request.form['telefono']
    correo = request.form['correo']
    password = request.form['password']
    if nombres and apellidos and cedula and direccion and telefono and correo and password:
        cur = mysql.connection.cursor()
        sql = "INSERT INTO usuarios (nombres, apellidos, cedula, direccion, telefono, correo, password) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        data = (nombres, apellidos, cedula, direccion, telefono, correo, password)
        cur.execute(sql, data)
        mysql.connection.commit()
        cur.close()
    return redirect(url_for('crud'))

@app.route('/delete/<string:id_usuario>')
def delete(id_usuario):
    cur = mysql.connection.cursor()
    cur.execute('DELETE FROM usuarios WHERE id_usuario = %s', (id_usuario,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('crud'))

@app.route('/edit/<string:id_usuario>', methods=['POST'])
def edit(id_usuario):
    nombres = request.form['nombres']
    apellidos = request.form['apellidos']
    cedula = request.form['cedula']
    direccion = request.form['direccion']
    telefono = request.form['telefono']
    correo = request.form['correo']
    password = request.form['password']

    if [nombres, apellidos, cedula, direccion, telefono, correo, password]:
        cur = mysql.connection.cursor()
        sql = """
            UPDATE usuarios SET 
                nombres=%s, apellidos=%s, cedula=%s, direccion=%s, 
                telefono=%s, correo=%s, password=%s 
            WHERE id_usuario=%s
        """
        data = (nombres, apellidos, cedula, direccion, telefono, correo, password, id_usuario)
        cur.execute(sql, data)
        mysql.connection.commit()
        cur.close()

    return redirect(url_for('crud'))

if __name__ == "__main__":
    app.run(port=5000, debug=True)