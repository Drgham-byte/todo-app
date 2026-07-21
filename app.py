import io
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, url_for, send_file
import pandas as pd

app = Flask(__name__)

# دالة مجانية لجلب الوقت الحالي بتنسيق واضح
def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %I:%M %p")

# القوائم مع دعم وقت الإضافة ووقت التحديث
tasks = [
    {"title": "تعلم استخدام VS Code", "created_at": get_current_time(), "updated_at": None},
    {"title": "إنشاء أول تطبيق Flask", "created_at": get_current_time(), "updated_at": None}
]
completed_tasks = []
uncompleted_tasks = []

# سجل الاقتراحات (يخزن أسماء المهام فقط للـ datalist)
history_suggestions = {t["title"] for t in tasks}

TEMPLATE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>مدير المهام التفاعلي</title>
    <style>
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background-color: #f0f2f5; 
            display: flex; 
            justify-content: center; 
            align-items: flex-start;
            gap: 15px;
            padding-top: 40px; 
            flex-wrap: wrap;
        }
        .card { 
            background: white; 
            padding: 25px; 
            border-radius: 12px; 
            box-shadow: 0 4px 15px rgba(0,0,0,0.1); 
            width: 450px; 
        }
        .completed-card {
            background: #eef9f1;
            border: 1px solid #c3e6cb;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            width: 280px;
        }
        .uncompleted-card {
            background: #fff8ee;
            border: 1px solid #ffe8cc;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            width: 280px;
        }
        h2 { color: #1a73e8; margin-top: 0; text-align: center; }
        h3.completed-title { color: #28a745; margin-top: 0; text-align: center; font-size: 1rem; }
        h3.uncompleted-title { color: #e67e22; margin-top: 0; text-align: center; font-size: 1rem; }
        
        .form-group { display: flex; gap: 8px; margin-bottom: 20px; }
        input[type="text"] { 
            flex: 1; 
            padding: 10px; 
            border: 1px solid #ccc; 
            border-radius: 6px; 
            outline: none; 
            font-size: 14px;
        }
        .btn-add { 
            background-color: #1a73e8; 
            color: white; 
            border: none; 
            padding: 10px 14px; 
            border-radius: 6px; 
            cursor: pointer; 
            font-weight: bold; 
        }
        .btn-add:hover { background-color: #1557b0; }
        
        .btn-excel {
            display: block;
            width: 100%;
            text-align: center;
            background-color: #107c41;
            color: white;
            text-decoration: none;
            padding: 10px 0;
            border-radius: 6px;
            font-weight: bold;
            margin-top: 15px;
            transition: background 0.2s;
        }
        .btn-excel:hover { background-color: #0b5c30; }

        ul { list-style: none; padding: 0; margin: 0; }
        li { 
            background: #f8f9fa; 
            padding: 10px; 
            border-bottom: 1px solid #eee; 
            border-radius: 6px; 
            margin-bottom: 8px; 
            color: #333; 
            display: flex; 
            justify-content: space-between; 
            align-items: center; 
        }
        
        .task-details { display: flex; flex-direction: column; gap: 4px; }
        .task-title { font-weight: bold; font-size: 0.95rem; }
        .task-time { font-size: 0.72rem; color: #666; direction: ltr; text-align: right; }
        .task-updated { font-size: 0.72rem; color: #155724; direction: ltr; text-align: right; font-weight: 500; }
        .task-uncompleted-time { font-size: 0.72rem; color: #d35400; direction: ltr; text-align: right; font-weight: 500; }

        .action-buttons { display: flex; gap: 4px; }

        .btn-complete { 
            background-color: #28a745; 
            color: white; 
            border: none; 
            padding: 5px 7px; 
            border-radius: 4px; 
            cursor: pointer; 
            font-size: 11px; 
            font-weight: bold; 
        }
        .btn-complete:hover { background-color: #218838; }

        .btn-uncomplete { 
            background-color: #e67e22; 
            color: white; 
            border: none; 
            padding: 5px 7px; 
            border-radius: 4px; 
            cursor: pointer; 
            font-size: 11px; 
            font-weight: bold; 
        }
        .btn-uncomplete:hover { background-color: #d35400; }

        .btn-delete { 
            background-color: #dc3545; 
            color: white; 
            border: none; 
            padding: 5px 7px; 
            border-radius: 4px; 
            cursor: pointer; 
            font-size: 11px; 
            font-weight: bold; 
        }
        .btn-delete:hover { background-color: #bd2130; }

        .item-box {
            background: white;
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 0.85rem;
            display: flex;
            flex-direction: column;
            gap: 4px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.03);
        }
        .completed-item .task-title { color: #155724; text-decoration: line-through; }
        .uncompleted-item .task-title { color: #d35400; text-decoration: line-through; }
        .empty-msg {
            color: #888;
            font-size: 0.85rem;
            text-align: center;
            margin-top: 10px;
        }
    </style>
</head>
<body>

<!-- 1. البطاقة الرئيسية للمهام -->
<div class="card">
    <h2>قائمة مهامي 📝</h2>
    <form action="/add" method="POST" class="form-group">
        <input type="text" name="task_input" placeholder="كتابة مهمة جديدة..." list="previous_tasks" autocomplete="off" required>
        <datalist id="previous_tasks">
            {% for old_task in history_list %}
                <option value="{{ old_task }}">
            {% endfor %}
        </datalist>
        <button type="submit" class="btn-add">إضافة</button>
    </form>
    <hr>
    <ul>
        {% for task in tasks_list %}
            <li>
                <div class="task-details">
                    <span class="task-title">📌 {{ task.title }}</span>
                    <span class="task-time">➕ الإنشاء: {{ task.created_at }}</span>
                </div>
                <div class="action-buttons">
                    <form action="/complete/{{ loop.index0 }}" method="POST" style="margin: 0;">
                        <button type="submit" class="btn-complete">تم ✔</button>
                    </form>

                    <form action="/uncomplete/{{ loop.index0 }}" method="POST" style="margin: 0;">
                        <button type="submit" class="btn-uncomplete" title="تعليم كغير منجزة">لم تكتمل ⚠️</button>
                    </form>

                    <form action="/delete/{{ loop.index0 }}" method="POST" style="margin: 0;">
                        <button type="submit" class="btn-delete" title="حذف نهائي">إزالة ✘</button>
                    </form>
                </div>
            </li>
        {% else %}
            <p class="empty-msg">لا توجد مهام حالية! 🎉</p>
        {% endfor %}
    </ul>

    <a href="/export/excel" class="btn-excel">📊 تصدير المهام إلى Excel</a>
</div>

<!-- 2. بطاقة المهام المكتملة -->
<div class="completed-card">
    <h3 class="completed-title">المكتملة 🎯 ({{ completed_list|length }})</h3>
    {% if completed_list %}
        {% for item in completed_list %}
            <div class="item-box completed-item">
                <span class="task-title">✅ {{ item.title }}</span>
                <span class="task-time">➕ الإنشاء: {{ item.created_at }}</span>
                <span class="task-updated">✔ الإكتمال: {{ item.updated_at }}</span>
            </div>
        {% endfor %}
    {% else %}
        <p class="empty-msg">لا توجد مهام مكتملة</p>
    {% endif %}
</div>

<!-- 3. بطاقة المهام غير المنجزة -->
<div class="uncompleted-card">
    <h3 class="uncompleted-title">غير المنجزة ❌ ({{ uncompleted_list|length }})</h3>
    {% if uncompleted_list %}
        {% for item in uncompleted_list %}
            <div class="item-box uncompleted-item">
                <span class="task-title">⚠️ {{ item.title }}</span>
                <span class="task-time">➕ الإنشاء: {{ item.created_at }}</span>
                <span class="task-uncompleted-time">⚠️ الإلغاء: {{ item.updated_at }}</span>
            </div>
        {% endfor %}
    {% else %}
        <p class="empty-msg">لا توجد مهام ملغاة</p>
    {% endif %}
</div>

</body>
</html>"""

@app.route('/')
def home():
    return render_template_string(
        TEMPLATE, 
        tasks_list=tasks, 
        completed_list=completed_tasks,
        uncompleted_list=uncompleted_tasks,
        history_list=list(history_suggestions)
    )

@app.route('/add', methods=['POST'])
def add_task():
    new_task_title = request.form.get('task_input')
    if new_task_title:
        current_time = get_current_time()
        tasks.append({
            "title": new_task_title,
            "created_at": current_time,
            "updated_at": None
        })
        history_suggestions.add(new_task_title)
    return redirect(url_for('home'))

# عند نقل المهمة لـ "المكتملة" يتحدث وقت التحديث
@app.route('/complete/<int:task_id>', methods=['POST'])
def complete_task(task_id):
    if 0 <= task_id < len(tasks):
        done_task = tasks.pop(task_id)
        done_task["updated_at"] = get_current_time()  # تحديث وقت الإكتمال لحظة الضغط
        completed_tasks.append(done_task)
    return redirect(url_for('home'))

# عند نقل المهمة لـ "غير المنجزة" يتحدث وقت التحديث
@app.route('/uncomplete/<int:task_id>', methods=['POST'])
def mark_uncompleted(task_id):
    if 0 <= task_id < len(tasks):
        uncompleted_task = tasks.pop(task_id)
        uncompleted_task["updated_at"] = get_current_time()  # تحديث وقت الإلغاء لحظة الضغط
        uncompleted_tasks.append(uncompleted_task)
    return redirect(url_for('home'))

@app.route('/delete/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    if 0 <= task_id < len(tasks):
        tasks.pop(task_id)
    return redirect(url_for('home'))

# تصدير التقرير النهائي إلى Excel مع إظهار توقيت الإنشاء وتوقيت التحديث
@app.route('/export/excel')
def export_excel():
    data = []
    
    for task in tasks:
        data.append({
            "اسم المهمة": task["title"], 
            "تاريخ الإضافة": task["created_at"],
            "تاريخ التحديث": "-",
            "الحالة": "قيد التنفيذ ⏳"
        })
        
    for task in completed_tasks:
        data.append({
            "اسم المهمة": task["title"], 
            "تاريخ الإضافة": task["created_at"],
            "تاريخ التحديث": task["updated_at"],
            "الحالة": "مكتملة ✅"
        })

    for task in uncompleted_tasks:
        data.append({
            "اسم المهمة": task["title"], 
            "تاريخ الإضافة": task["created_at"],
            "تاريخ التحديث": task["updated_at"],
            "الحالة": "غير منجزة ❌"
        })
        
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='تقرير المهام')
    output.seek(0)
    
    return send_file(
        output,
        download_name="تقرير_المهام_الشامل.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
