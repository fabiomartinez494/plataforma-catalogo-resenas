from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session
from database import get_connection

app = Flask(__name__)
app.secret_key = "clave_secreta_desarrollo_hu04"  # Necesaria para manejar sesiones en Flask

# Decorador @login_required exigido por el DoD de la HU-04
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "id_usuario" not in session:
            return redirect(url_for("detalle_item", id_item=kwargs.get("id_item", 1)))
        return f(*args, **kwargs)
    return decorated_function

# Rutas temporales para simular sesión mientras se integran HU-01 y HU-02
@app.route("/simular-login")
def simular_login():
    session["id_usuario"] = 1
    session["nombre_usuario"] = "Fabio"
    return redirect(request.referrer or url_for("catalogo"))

@app.route("/simular-logout")
def simular_logout():
    session.clear()
    return redirect(request.referrer or url_for("catalogo"))

@app.route("/")
@app.route("/catalogo")
def catalogo():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_item, titulo, descripcion, categoria, imagen_url
        FROM items
        ORDER BY id_item ASC
    """)
    items = cursor.fetchall()
    conn.close()
    return render_template("catalogo.html", items=items)

# Vista de lectura (pública)
@app.route("/item/<int:id_item>", methods=["GET"])
def detalle_item(id_item):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM items WHERE id_item = ?", (id_item,))
    item = cursor.fetchone()

    if item is None:
        conn.close()
        return "Ítem no encontrado", 404

    # Hacemos JOIN con usuarios para obtener el nombre del autor desde su ID
    cursor.execute("""
        SELECT r.id_resena, r.id_usuario, u.nombre AS autor, r.calificacion, r.comentario, r.fecha
        FROM resenas r
        JOIN usuarios u ON r.id_usuario = u.id_usuario
        WHERE r.id_item = ?
        ORDER BY r.fecha DESC
    """, (id_item,))
    resenas = cursor.fetchall()
    conn.close()

    return render_template("detalle.html", item=item, resenas=resenas)

# Ruta protegida con @login_required exclusivamente para escribir y calificar (HU-04)
@app.route("/item/<int:id_item>/resenar", methods=["POST"])
@login_required
def crear_resena(id_item):
    calificacion = int(request.form.get("calificacion", 5))
    comentario = request.form.get("comentario", "").strip()
    id_usuario = session["id_usuario"]

    if comentario and 1 <= calificacion <= 5:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO resenas (id_usuario, id_item, calificacion, comentario)
            VALUES (?, ?, ?, ?)
        """, (id_usuario, id_item, calificacion, comentario))
        conn.commit()
        conn.close()

    return redirect(url_for("detalle_item", id_item=id_item))

# Ruta protegida para eliminar una reseña propia (HU-08)
@app.route("/item/<int:id_item>/resena/<int:id_resena>/eliminar", methods=["POST"])
@login_required
def eliminar_resena(id_item, id_resena):
    id_usuario = session["id_usuario"]

    conn = get_connection()
    cursor = conn.cursor()

    # Verifica que la reseña exista y pertenezca al usuario en sesión
    cursor.execute("""
        SELECT id_resena
        FROM resenas
        WHERE id_resena = ? AND id_item = ? AND id_usuario = ?
    """, (id_resena, id_item, id_usuario))
    resena = cursor.fetchone()

    if resena:
        cursor.execute("""
            DELETE FROM resenas
            WHERE id_resena = ? AND id_item = ? AND id_usuario = ?
        """, (id_resena, id_item, id_usuario))
        conn.commit()

    conn.close()
    return redirect(url_for("detalle_item", id_item=id_item))


if __name__ == "__main__":
    app.run(debug=True)