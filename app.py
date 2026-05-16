from flask import Flask, render_template, request, redirect, session, url_for
import pymysql

print("Aplikasi Task Management Berjalan...")
app = Flask(__name__)
app.secret_key = 'secretkey'

# KONEKSI DATABASE
def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="task_management"
    )

db = get_db_connection()            

@app.route('/')
def home():
    return redirect(url_for('login'))

# ================= LOGIN =================
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )

        user = cursor.fetchone()

        if user:

            session['user_id'] = user['id']
            session['role'] = user['role']

            print(user)
            print(session['role'])

            return redirect('/dashboard')

        else:
            return "Login gagal"

    return render_template('login.html')


# ================= REGISTER =================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        cursor = db.cursor()
        cursor.execute("INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                       (name, email, password))
        db.commit()

        return redirect('/login')

    return render_template('register.html')


# ================= DASHBOARD =================
@app.route('/dashboard')
def dashboard():

    cursor = db.cursor(pymysql.cursors.DictCursor)

    # ambil semua tugas
    cursor.execute("SELECT * FROM tasks")
    tasks = cursor.fetchall()

    # hitung total pengumpulan
    cursor.execute("SELECT COUNT(*) AS total_pengumpulan FROM submissions")
    total = cursor.fetchone()

    return render_template(
        'dashboard.html',
        tasks=tasks,
        total_pengumpulan=total['total_pengumpulan']
    )


# ================= TAMPIL TUGAS =================
@app.route('/tasks', methods=['GET', 'POST'])
def tasks():

    cursor = db.cursor(pymysql.cursors.DictCursor)

    if request.method == 'POST':

        if session.get('role') != 'admin':
            return "Akses ditolak"

        title = request.form['title']

        file = request.files['file_tugas']

        filename = ''

        if file and file.filename != '':

            filename = secure_filename(file.filename)

            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        sql = """
        INSERT INTO tasks (title, file_tugas)
        VALUES (%s, %s)
        """

        cursor.execute(sql, (title, filename))
        db.commit()

    cursor.execute("SELECT * FROM tasks")

    data = cursor.fetchall()

    return render_template('tasks.html', tasks=data)

# ================= TAMBAH TUGAS =================
@app.route('/add_tasks', methods=['GET', 'POST'])
def add_tasks():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        deadline = request.form['deadline']

        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO tasks (title,description,deadline,created_by) VALUES (%s,%s,%s,%s)",
            (title, description, deadline, session['user_id'])
        )
        db.commit()

        return redirect('/tasks')

    return render_template('add_tasks.html')


# ================= EDIT TUGAS =================
@app.route('/edit_task/<int:id>', methods=['GET', 'POST'])
def edit_tasks(id):

    cursor = db.cursor(pymysql.cursors.DictCursor)

    if request.method == 'POST':

        title = request.form['title']
        description = request.form['description']
        deadline = request.form['deadline']

        cursor.execute(
            "UPDATE tasks SET title=%s, description=%s, deadline=%s WHERE id=%s",
            (title, description, deadline, id)
        )

        db.commit()

        return redirect('/tasks')

    cursor.execute("SELECT * FROM tasks WHERE id=%s", (id,))
    task = cursor.fetchone()

    return render_template('edit_tasks.html', task=task)

# ================= HAPUS TUGAS =================
@app.route('/hapus_tugas/<int:id>')
def hapus_tugas(id):

    if session.get('role') != 'admin':
        return "Akses ditolak"

    cursor = db.cursor()

    sql = "DELETE FROM tasks WHERE id=%s"

    cursor.execute(sql, (id,))

    db.commit()

    return redirect('/tasks')


# ================= PENILAIAN =================
@app.route('/penilaian')
def penilaian():
    cursor = db.cursor(pymysql.cursors.DictCursor)
    cursor.execute("""
        SELECT submissions.*, users.name, tasks.title
        FROM submissions
        JOIN users ON submissions.user_id = users.id
        JOIN tasks ON submissions.task_id = tasks.id
    """)
    data = cursor.fetchall()

    return render_template('penilaian.html', data=data)

# ================= BERI NILAI =================
@app.route('/beri_nilai/<int:id_pengumpulan>', methods=['POST'])
def beri_nilai(id_pengumpulan):
    if session.get('role') != 'admin':
        return "Akses ditolak"

    nilai = request.form['nilai']

    cursor = db.cursor()
    cursor.execute("UPDATE pengumpulan SET nilai=%s WHERE id_pengumpulan=%s", (nilai, id_pengumpulan))
    db.commit()

    return redirect('/penilaian')


# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ================= RUN =================
if __name__ == '__main__':
    app.run(debug=True)