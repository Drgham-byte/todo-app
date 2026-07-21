import io
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, url_for, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import openpyxl

app = Flask(__name__)
app.config['SECRET_KEY'] = 'my-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo_app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- 1. قواعد البيانات ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    tasks = db.relationship('Task', backref='owner', lazy=True)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.String(50))
    updated_at = db.Column(db.String(50))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %I:%M %p")

# --- 2. التصميم الواجهات (HTML/CSS) ---

AUTH_TEMPLATE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>{{ title }}</title>
    <style>
        body { font-family: sans-serif; background-color: #f0f2f5; display:flex; justify-content:center; align-items:center; height:100vh; margin:0; }
        .auth-card { background:white; padding:30px; border-radius:10px; box-shadow:0 4px 10px rgba(0,0,0,0.1); width:320px; text-align:center; }
        input { width:100%; padding:10px; margin:8px 0; border:1px solid #ccc; border-radius:6px; box-sizing:border-box; }
        button { width:100%; padding:10px; background:#1a73e8; color:white; border:none; border-radius:6px; font-weight:bold; cursor:pointer; }
        .link { margin-top:15px; display:block; font-size:0.85rem; color:#1a73e8; text-decoration:none; }
        .alert { color:red; font-size:0.85rem; margin-bottom:10px; }
    </style>
</head>
<body>
<div class="auth-card">
    <h2>{{ title }}</h2>
    {% with messages = get_flashed_messages() %}
      {% if messages %}<div class="alert">{{ messages[0] }}</div>{% endif %}
    {% endwith %}
    <form method="POST">
        <input type="text" name="username" placeholder="اسم المستخدم" required autocomplete="off">
        <input type="password" name="password" placeholder="كلمة المرور" required>
        <button type="submit">{{ title }}</button>
    </form>
    {% if title == 'تسجيل الدخول' %}
        <a href="/register" class="link">إنشاء حساب جديد</a>
    {% else %}
        <a href="/login" class="link">لديك حساب بالفعل؟ تسجيل الدخول</a>
    {% endif %}
</div>
</body>
</html>"""

MAIN_TEMPLATE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>مدير المهام التفاعلي</title>
    <style>
        :root {
            --bg-color: #f0f2f5;
            --card-bg: #ffffff;
            --text-color: #333333;
            --border-color: #ccc;
            --todo-border: #333;
            --completed-bg: #eef9f1;
            --uncompleted-bg: #fff8ee;
        }

        body.dark-mode {
            --bg-color: #121212;
            --card-bg: #1e1e1e;
            --text-color: #e0e0e0;
            --border-color: #444;
            --todo-border: #666;
            --completed-bg: #1b2e23;
            --uncompleted-bg: #332314;
        }

        * { box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background-color: var(--bg-color); 
            color: var(--text-color);
            display: flex; 
            flex-direction: column;
            align-items: center;
            padding: 20px 15px; 
            margin: 0;
            gap: 20px;
            transition: background 0.3s, color 0.3s;
        }

        .header-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            width: 100%;
            max-width: 950px;
        }

        .clock-card {
            background: var(--card-bg);
            border: 2px solid #1a73e8;
            border-radius: 12px;
            padding: 8px 20px;
            text-align: center;
        }
        .clock-time { font-size: 1.2rem; font-weight: bold; color: #1a73e8; direction: ltr; font-family: monospace; }
        .clock-date { font-size: 0.75rem; color: #888; }

        .btn-theme, .btn-logout {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            color: var(--text-color);
            padding: 8px 12px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            text-decoration: none;
            font-size: 0.85rem;
        }

        .todolist-card {
            background: var(--card-bg);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            width: 100%;
            max-width: 950px;
            border: 2px solid var(--todo-border);
        }

        .search-box {
            width: 100%;
            padding: 10px;
            margin-bottom: 15px;
            border: 1px solid var(--border-color);
            border-radius: 6px;
            background: var(--card-bg);
            color: var(--text-color);
        }

        ul.task-list { list-style: none; padding: 0; margin: 0; }
        ul.task-list li { 
            background: var(--card-bg); 
            padding: 10px; 
            border: 1px solid var(--border-color);
            border-radius: 8px; 
            margin-bottom: 8px; 
            display: flex; 
            justify-content: space-between; 
            align-items: center; 
        }
        
        .task-details { display: flex; flex-direction: column; gap: 4px; }
        .task-title { font-weight: bold; font-size: 0.95rem; }
        .task-time { font-size: 0.72rem; color: #888; direction: ltr; text-align: right; }

        .action-buttons { display: flex; gap: 4px; }
        .btn-sm { border: none; padding: 5px 8px; border-radius: 4px; cursor: pointer; font-size: 11px; font-weight: bold; color: white; }
        .btn-complete { background-color: #28a745; }
        .btn-uncomplete { background-color: #e67e22; }
        .btn-edit { background-color: #17a2b8; }
        .btn-delete { background-color: #dc3545; }
        .btn-restore { background-color: #6c757d; }

        .bottom-grid {
            display: flex;
            justify-content: space-between;
            gap: 20px;
            width: 100%;
            max-width: 950px;
            flex-wrap: wrap;
        }

        .grid-box {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            flex: 1;
            min-width: 280px;
            border: 2px solid var(--border-color);
        }

        .insert-card { border-color: #1a73e8; }
        .form-group-vertical { display: flex; flex-direction: column; gap: 10px; }
        input[type="text"] { padding: 10px; border: 1px solid var(--border-color); border-radius: 6px; background: var(--card-bg); color: var(--text-color); }
        .btn-add { background-color: #1a73e8; color: white; border: none; padding: 10px; border-radius: 6px; cursor: pointer; font-weight: bold; }

        .completed-card { background: var(--completed-bg); border-color: #28a745; }
        .uncompleted-card { background: var(--uncompleted-bg); border-color: #dc3545; }

        .item-box {
            background: var(--card-bg);
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 0.85rem;
            display: flex;
            flex-direction: column;
            gap: 4px;
            border: 1px solid var(--border-color);
        }
        .completed-item .task-title { color: #28a745; text-decoration: line-through; }
        .uncompleted-item .task-title { color: #dc3545; text-decoration: line-through; }

        .btn-excel { display: block; width: 100%; text-align: center; background-color: #107c41; color: white; text-decoration: none; padding: 10px 0; border-radius: 6px; font-weight: bold; margin-top: 10px; }
    </style>
</head>
<body>

<div class="header-bar">
    <button class="btn-theme" onclick="toggleTheme()">🌙 / ☀️</button>
    
    <div class="clock-card">
        <div id="live-time" class="clock-time">--:--:-- --</div>
        <div id="live-date" class="clock-date">----/--/--</div>
    </div>

    <div>
        <span>مرحباً {{ current_user.username }}</span>
        <a href="/logout" class="btn-logout">خروج 🚪</a>
    </div>
</div>

<div class="todolist-card">
    <h2>قائمة المهام 📝</h2>
    <input type="text" id="searchInput" class="search-box" onkeyup="filterTasks()" placeholder="🔍 بحث سريع في المهام الحالية...">
    
    <ul class="task-list" id="taskList">
        {% for task in pending_tasks %}
            <li class="task-item">
                <div class="task-details">
                    <span class="task-title">📌 {{ task.title }}</span>
                    <span class="task-time">🕒 الإضافة: {{ task.created_at }}</span>
                </div>
                <div class="action-buttons">
                    <form action="/complete/{{ task.id }}" method="POST" style="margin: 0;"><button class="btn-sm btn-complete">تم ✔</button></form>
                    <form action="/uncomplete/{{ task.id }}" method="POST" style="margin: 0;"><button class="btn-sm btn-uncomplete">لم تكتمل ⚠️</button></form>
                    <button class="btn-sm btn-edit" onclick="editTask({{ task.id }}, '{{ task.title }}')">تعديل ✏️</button>
                    <form action="/delete/{{ task.id }}" method="POST" style="margin: 0;"><button class="btn-sm btn-delete">إزالة ✘</button></form>
                </div>
            </li>
        {% else %}
            <p style="text-align: center; color: #888;">لا توجد مهام قيد التنفيذ! 🎉</p>
        {% endfor %}
    </ul>
</div>

<div class="bottom-grid">

    <div class="grid-box insert-card">
        <h3>إضافة مهمة جديدة ➕</h3>
        <form action="/add" method="POST" class="form-group-vertical">
            <input type="text" name="task_input" placeholder="اكتب المهمة هنا..." required>
            <button type="submit" class="btn-add">إضافة للقائمة</button>
        </form>
        <a href="/export/excel" class="btn-excel">📊 تصدير إلى Excel</a>
    </div>

    <div class="grid-box completed-card">
        <h3>المكتملة ✔ ({{ completed_tasks|length }})</h3>
        {% for item in completed_tasks %}
            <div class="item-box completed-item">
                <span class="task-title">✅ {{ item.title }}</span>
                <span style="font-size:0.7rem; color:#888;">✔ {{ item.updated_at }}</span>
                <form action="/restore/{{ item.id }}" method="POST" style="margin-top:4px;">
                    <button class="btn-sm btn-restore">إعادة للقائمة ↩</button>
                </form>
            </div>
        {% else %}
            <p style="text-align: center; color: #888;">لا توجد مهام مكتملة</p>
        {% endfor %}
    </div>

    <div class="grid-box uncompleted-card">
        <h3>غير المنجزة ✘ ({{ uncompleted_tasks|length }})</h3>
        {% for item in uncompleted_tasks %}
            <div class="item-box uncompleted-item">
                <span class="task-title">⚠️ {{ item.title }}</span>
                <span style="font-size:0.7rem; color:#888;">⚠️ {{ item.updated_at }}</span>
                <form action="/restore/{{ item.id }}" method="POST" style="margin-top:4px;">
                    <button class="btn-sm btn-restore">إعادة للقائمة ↩</button>
                </form>
            </div>
        {% else %}
            <p style="text-align: center; color: #888;">لا توجد مهام ملغاة</p>
        {% endfor %}
    </div>

</div>

<script>
    function updateClock() {
        const now = new Date();
        let hours = now.getHours();
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const seconds = String(now.getSeconds()).padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12 || 12;
        document.getElementById('live-time').textContent = `${String(hours).padStart(2, '0')}:${minutes}:${seconds}${ampm}`;
        document.getElementById('live-date').textContent = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    }
    setInterval(updateClock, 1000); updateClock();

    function filterTasks() {
        const input = document.getElementById('searchInput').value.toLowerCase();
        const items = document.querySelectorAll('#taskList .task-item');
        items.forEach(item => {
            const text = item.querySelector('.task-title').textContent.toLowerCase();
            item.style.display = text.includes(input) ? 'flex' : 'none';
        });
    }

    function editTask(id, oldTitle) {
        const newTitle = prompt("تعديل اسم المهمة:", oldTitle);
        if (newTitle && newTitle.trim() !== "") {
            const form = document.createElement('form');
            form.method = 'POST';
            form.action = `/edit/${id}`;
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'new_title';
            input.value = newTitle;
            form.appendChild(input);
            document.body.appendChild(form);
            form.submit();
        }
    }

    function toggleTheme() {
        document.body.classList.toggle('dark-mode');
        localStorage.setItem('theme', document.body.classList.contains('dark-mode') ? 'dark' : 'light');
    }
    if (localStorage.getItem('theme') === 'dark') document.body.classList.add('dark-mode');
</script>
</body>
</html>"""

# --- 3. البرمجة والمسارات (Routes) ---

@app.route('/')
@login_required
def home():
    pending = Task.query.filter_by(user_id=current_user.id, status='pending').all()
    completed = Task.query.filter_by(user_id=current_user.id, status='completed').all()
    uncompleted = Task.query.filter_by(user_id=current_user.id, status='uncompleted').all()
    return render_template_string(MAIN_TEMPLATE, pending_tasks=pending, completed_tasks=completed, uncompleted_tasks=uncompleted)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and check_password_hash(user.password, request.form.get('password')):
            login_user(user)
            return redirect(url_for('home'))
        flash('اسم المستخدم أو كلمة المرور غير صحيحة')
    return render_template_string(AUTH_TEMPLATE, title='تسجيل الدخول')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        if User.query.filter_by(username=username).first():
            flash('اسم المستخدم مستخدم بالفعل')
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(request.form.get('password'))
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('home'))
    return render_template_string(AUTH_TEMPLATE, title='حساب جديد')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/add', methods=['POST'])
@login_required
def add_task():
    title = request.form.get('task_input')
    if title:
        new_task = Task(title=title, created_at=get_current_time(), user_id=current_user.id)
        db.session.add(new_task)
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/edit/<int:task_id>', methods=['POST'])
@login_required
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id == current_user.id:
        task.title = request.form.get('new_title')
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/complete/<int:task_id>', methods=['POST'])
@login_required
def complete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id == current_user.id:
        task.status = 'completed'
        task.updated_at = get_current_time()
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/uncomplete/<int:task_id>', methods=['POST'])
@login_required
def mark_uncompleted(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id == current_user.id:
        task.status = 'uncompleted'
        task.updated_at = get_current_time()
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/restore/<int:task_id>', methods=['POST'])
@login_required
def restore_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id == current_user.id:
        task.status = 'pending'
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/delete/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id == current_user.id:
        db.session.delete(task)
        db.session.commit()
    return redirect(url_for('home'))

@app.route('/export/excel')
@login_required
def export_excel():
    user_tasks = Task.query.filter_by(user_id=current_user.id).all()
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "مهامي"
    
    ws.append(["اسم المهمة", "تاريخ الإضافة", "تاريخ التحديث", "الحالة"])
    
    for task in user_tasks:
        status_ar = "قيد التنفيذ ⏳" if task.status == 'pending' else ("مكتملة ✅" if task.status == 'completed' else "غير منجزة ❌")
        ws.append([
            task.title,
            task.created_at,
            task.updated_at or "-",
            status_ar
        ])
        
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        download_name="تقرير_المهام.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)