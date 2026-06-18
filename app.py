from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
import sqlite3, os, datetime

app = Flask(__name__)
app.secret_key = 'cloud-storage-secret-key-2024'
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# ── Database ─────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect('storage.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            upload_date DATETIME NOT NULL,
            file_size INTEGER,
            category TEXT DEFAULT 'general',
            FOREIGN KEY (owner_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            detail TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    # Create default admin account
    try:
        db.execute(
            "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ('admin', 'admin@cloud.com', generate_password_hash('admin123'), 'admin')
        )
        db.commit()
        print("✅ Default admin created: admin / admin123")
    except:
        pass
    db.close()

def log_action(user_id, action, detail=''):
    db = get_db()
    db.execute("INSERT INTO activity_log (user_id, action, detail) VALUES (?, ?, ?)",
               (user_id, action, detail))
    db.commit()
    db.close()

# ── Auth Decorators ──────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Access denied. Admins only.', 'danger')
            abort(403)
        return f(*args, **kwargs)
    return decorated

# ── Routes ───────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('admin_dashboard') if session.get('role') == 'admin' else url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password))
            )
            db.commit()
            flash('Account created successfully! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists.', 'danger')
        finally:
            db.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        db.close()
        if user and check_password_hash(user['password_hash'], password):
            if not user['is_active']:
                flash('Your account has been deactivated.', 'danger')
                return render_template('login.html')
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            log_action(user['id'], 'LOGIN', f"User {username} logged in")
            flash(f"Welcome back, {username}!", 'success')
            return redirect(url_for('admin_dashboard') if user['role'] == 'admin' else url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_action(session['user_id'], 'LOGOUT', f"User {session['username']} logged out")
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    db = get_db()
    if request.method == 'POST':
        file = request.files.get('file')
        category = request.form.get('category', 'general')
        if file and file.filename:
            filename = secure_filename(file.filename)
            unique_name = f"{session['user_id']}_{int(datetime.datetime.now().timestamp())}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
            file.save(filepath)
            size = os.path.getsize(filepath)
            db.execute(
                "INSERT INTO files (filename, filepath, owner_id, upload_date, file_size, category) VALUES (?, ?, ?, ?, ?, ?)",
                (filename, filepath, session['user_id'], datetime.datetime.now(), size, category)
            )
            db.commit()
            log_action(session['user_id'], 'UPLOAD', f"Uploaded {filename} ({size} bytes)")
            flash(f'File "{filename}" uploaded successfully!', 'success')
        else:
            flash('No file selected.', 'warning')

    files = db.execute(
        "SELECT * FROM files WHERE owner_id=? ORDER BY upload_date DESC",
        (session['user_id'],)
    ).fetchall()
    total_size = sum(f['file_size'] for f in files if f['file_size'])
    db.close()
    return render_template('dashboard.html', files=files, total_size=total_size)

@app.route('/download/<int:file_id>')
@login_required
def download(file_id):
    db = get_db()
    # Admin can download any file; users only their own
    if session.get('role') == 'admin':
        f = db.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()
    else:
        f = db.execute("SELECT * FROM files WHERE id=? AND owner_id=?", (file_id, session['user_id'])).fetchone()
    db.close()
    if not f:
        flash('File not found or access denied.', 'danger')
        abort(403)
    log_action(session['user_id'], 'DOWNLOAD', f"Downloaded {f['filename']}")
    directory = os.path.abspath(os.path.dirname(f['filepath']))
    return send_from_directory(directory, os.path.basename(f['filepath']),
                               as_attachment=True, download_name=f['filename'])

@app.route('/delete/<int:file_id>')
@login_required
def delete(file_id):
    db = get_db()
    f = db.execute("SELECT * FROM files WHERE id=? AND owner_id=?", (file_id, session['user_id'])).fetchone()
    if f:
        if os.path.exists(f['filepath']):
            os.remove(f['filepath'])
        db.execute("DELETE FROM files WHERE id=?", (file_id,))
        db.commit()
        log_action(session['user_id'], 'DELETE', f"Deleted {f['filename']}")
        flash(f'File "{f["filename"]}" deleted.', 'success')
    else:
        flash('File not found or access denied.', 'danger')
    db.close()
    return redirect(url_for('dashboard'))

# ── Admin Routes ─────────────────────────────────────────────
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    db = get_db()
    users = db.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    files = db.execute(
        "SELECT files.*, users.username FROM files JOIN users ON files.owner_id=users.id ORDER BY upload_date DESC"
    ).fetchall()
    logs = db.execute(
        "SELECT activity_log.*, users.username FROM activity_log LEFT JOIN users ON activity_log.user_id=users.id ORDER BY timestamp DESC LIMIT 20"
    ).fetchall()
    total_storage = sum(f['file_size'] for f in files if f['file_size'])
    db.close()
    return render_template('admin.html', users=users, files=files, logs=logs, total_storage=total_storage)

@app.route('/admin/delete_file/<int:file_id>')
@login_required
@admin_required
def admin_delete_file(file_id):
    db = get_db()
    f = db.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()
    if f:
        if os.path.exists(f['filepath']):
            os.remove(f['filepath'])
        db.execute("DELETE FROM files WHERE id=?", (file_id,))
        db.commit()
        log_action(session['user_id'], 'ADMIN_DELETE', f"Admin deleted {f['filename']}")
        flash(f'File "{f["filename"]}" deleted by admin.', 'success')
    db.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/toggle_user/<int:user_id>')
@login_required
@admin_required
def toggle_user(user_id):
    if user_id == session['user_id']:
        flash("You cannot deactivate your own account.", 'warning')
        return redirect(url_for('admin_dashboard'))
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if user:
        new_status = 0 if user['is_active'] else 1
        db.execute("UPDATE users SET is_active=? WHERE id=?", (new_status, user_id))
        db.commit()
        action = 'ACTIVATE' if new_status else 'DEACTIVATE'
        log_action(session['user_id'], action, f"Admin {action.lower()}d user {user['username']}")
        flash(f"User '{user['username']}' {'activated' if new_status else 'deactivated'}.", 'success')
    db.close()
    return redirect(url_for('admin_dashboard'))

# ── Error Handlers ────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', code=403, message="Access Denied. You don't have permission."), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message="Page not found."), 404

@app.template_filter('format_size')
def format_size(size):
    if not size:
        return '0 B'
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"

if __name__ == '__main__':
    init_db()
    print("🚀 Cloud Storage running at http://localhost:5000")
    print("   Admin login: admin / admin123")
    app.run(debug=True, host='0.0.0.0', port=5000)
