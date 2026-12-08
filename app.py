import os, sqlite3, secrets
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE, 'study_web.db'))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-before-deploying-' + secrets.token_hex(16))
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

FEATURES = [
    ('tutor', 'AI Personal Tutor', 'Ask questions and get guided explanations.', '✦'),
    ('notes', 'Smart Notes', 'Write, save and revisit your study notes.', '▤'),
    ('quiz', 'AI Quiz Generator', 'Practice with a starter Python knowledge quiz.', '◈'),
    ('flashcards', 'Smart Flashcards', 'Review concepts with question-and-answer cards.', '▣'),
    ('planner', 'Study Planner', 'Organise subjects, dates and study tasks.', '◷'),
    ('progress', 'Study Progress Tracker', 'Record and view your completed study percentage.', '↗'),
]

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db

@app.teardown_appcontext
def close_db(_=None):
    conn = g.pop('db', None)
    if conn is not None: conn.close()

@app.before_request
def init_db():
    conn = db()
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS students (
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL,
      username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS notes (
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
      title TEXT NOT NULL, content TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS tasks (
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
      subject TEXT NOT NULL, study_date TEXT NOT NULL, task TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS progress (
      student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
      percentage REAL NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
    );
    ''')
    conn.commit()

@app.context_processor
def inject_globals():
    return {'features': FEATURES, 'current_year': datetime.now().year}

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('student_id'):
            flash('Please log in to open your study dashboard.', 'info')
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapped

@app.route('/')
def index():
    return redirect(url_for('dashboard') if session.get('student_id') else url_for('login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip()
        username=request.form.get('username','').strip(); password=request.form.get('password','')
        if not all([name,email,username,password]): flash('Please fill in every field.', 'error')
        elif '@' not in email or '.' not in email.rsplit('@',1)[-1]: flash('Enter a valid email address.', 'error')
        elif len(password)<6: flash('Password must contain at least 6 characters.', 'error')
        else:
            try:
                cur=db().execute('INSERT INTO students(name,email,username,password_hash,created_at) VALUES(?,?,?,?,?)',
                    (name,email,username,generate_password_hash(password),datetime.utcnow().isoformat()))
                db().execute('INSERT INTO progress(student_id,percentage,updated_at) VALUES(?,?,?)',(cur.lastrowid,0,datetime.utcnow().isoformat()))
                db().commit(); flash('Account created! Please log in.', 'success'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('That username is already registered. Choose another.', 'error')
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username=request.form.get('username','').strip(); password=request.form.get('password','')
        user=db().execute('SELECT * FROM students WHERE username=?',(username,)).fetchone()
        if user and check_password_hash(user['password_hash'],password):
            session.clear(); session['student_id']=user['id']; session['student_name']=user['name']
            return redirect(url_for('dashboard'))
        flash('Incorrect username or password.', 'error')
    return render_template('auth.html', mode='login')

@app.route('/logout')
def logout():
    session.clear(); flash('You have been logged out.', 'success'); return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    sid=session['student_id']; conn=db()
    note_count=conn.execute('SELECT COUNT(*) n FROM notes WHERE student_id=?',(sid,)).fetchone()['n']
    task_count=conn.execute('SELECT COUNT(*) n FROM tasks WHERE student_id=?',(sid,)).fetchone()['n']
    done_count=conn.execute('SELECT COUNT(*) n FROM tasks WHERE student_id=? AND done=1',(sid,)).fetchone()['n']
    prog=conn.execute('SELECT percentage FROM progress WHERE student_id=?',(sid,)).fetchone()
    recent=conn.execute('SELECT * FROM tasks WHERE student_id=? ORDER BY study_date LIMIT 5',(sid,)).fetchall()
    return render_template('dashboard.html', note_count=note_count,task_count=task_count,done_count=done_count,
        percentage=prog['percentage'] if prog else 0,recent=recent)

@app.route('/notes', methods=['GET','POST'])
@login_required
def notes():
    conn=db(); sid=session['student_id']
    if request.method=='POST':
        title=request.form.get('title','').strip() or 'Untitled note'; content=request.form.get('content','').strip()
        if content:
            conn.execute('INSERT INTO notes(student_id,title,content,updated_at) VALUES(?,?,?,?)',(sid,title,content,datetime.utcnow().isoformat())); conn.commit(); flash('Note saved.', 'success')
        else: flash('Write something before saving.', 'error')
        return redirect(url_for('notes'))
    items=conn.execute('SELECT * FROM notes WHERE student_id=? ORDER BY id DESC',(sid,)).fetchall()
    return render_template('notes.html',items=items)

@app.post('/notes/<int:note_id>/delete')
@login_required
def delete_note(note_id):
    db().execute('DELETE FROM notes WHERE id=? AND student_id=?',(note_id,session['student_id'])); db().commit(); flash('Note deleted.', 'success'); return redirect(url_for('notes'))

@app.route('/planner', methods=['GET','POST'])
@login_required
def planner():
    conn=db(); sid=session['student_id']
    if request.method=='POST':
        subject=request.form.get('subject','').strip(); date=request.form.get('study_date','').strip(); task=request.form.get('task','').strip()
        if subject and date and task:
            conn.execute('INSERT INTO tasks(student_id,subject,study_date,task) VALUES(?,?,?,?)',(sid,subject,date,task)); conn.commit(); flash('Study task added.', 'success')
        else: flash('Complete the subject, date and task fields.', 'error')
        return redirect(url_for('planner'))
    tasks=conn.execute('SELECT * FROM tasks WHERE student_id=? ORDER BY study_date,id',(sid,)).fetchall()
    return render_template('planner.html',tasks=tasks)

@app.post('/planner/<int:task_id>/toggle')
@login_required
def toggle_task(task_id):
    conn=db(); conn.execute('UPDATE tasks SET done=1-done WHERE id=? AND student_id=?',(task_id,session['student_id'])); conn.commit(); return redirect(url_for('planner'))

@app.post('/planner/<int:task_id>/delete')
@login_required
def delete_task(task_id):
    db().execute('DELETE FROM tasks WHERE id=? AND student_id=?',(task_id,session['student_id'])); db().commit(); return redirect(url_for('planner'))

@app.route('/progress', methods=['GET','POST'])
@login_required
def progress():
    conn=db(); sid=session['student_id']
    if request.method=='POST':
        try: value=float(request.form.get('percentage',''))
        except ValueError: value=-1
        if not 0<=value<=100: flash('Enter a number between 0 and 100.', 'error')
        else:
            conn.execute('INSERT INTO progress(student_id,percentage,updated_at) VALUES(?,?,?) ON CONFLICT(student_id) DO UPDATE SET percentage=excluded.percentage,updated_at=excluded.updated_at',(sid,value,datetime.utcnow().isoformat())); conn.commit(); flash('Progress updated.', 'success')
        return redirect(url_for('progress'))
    row=conn.execute('SELECT percentage,updated_at FROM progress WHERE student_id=?',(sid,)).fetchone()
    return render_template('progress.html',percentage=row['percentage'] if row else 0,updated=row['updated_at'] if row else None)

@app.route('/quiz', methods=['GET','POST'])
@login_required
def quiz():
    questions=[{'q':'Which language is commonly used for AI and machine learning?','options':['HTML','Python','CSS','XML'],'answer':'Python'},
      {'q':'What does AI stand for?','options':['Automated Internet','Artificial Intelligence','Advanced Input','Applied Interface'],'answer':'Artificial Intelligence'},
      {'q':'Which language structures the content of a web page?','options':['HTML','SQL','Python','C'],'answer':'HTML'}]
    score=None
    if request.method=='POST': score=sum(1 for i,q in enumerate(questions) if request.form.get(f'q{i}')==q['answer'])
    return render_template('quiz.html',questions=questions,score=score)

@app.route('/flashcards')
@login_required
def flashcards():
    cards=[('What is Python?','Python is a general-purpose programming language.'),('What is AI?','AI means Artificial Intelligence.'),('What is HTML?','HTML is used to structure web pages.'),('What is a database?','A database stores and organises information.')]
    return render_template('flashcards.html',cards=cards)

@app.route('/tutor',methods=['GET','POST'])
@login_required
def tutor():
    answer=None; question=''
    if request.method=='POST':
        question=request.form.get('question','').strip()
        if question: answer='Tutor demo: break this topic into smaller ideas, define the key terms, study one example, and then explain it in your own words. For personalised AI-generated answers, connect an AI provider API and keep its key on the server.'
        else: flash('Enter a question first.', 'error')
    return render_template('tutor.html',answer=answer,question=question)

@app.errorhandler(404)
def not_found(_): return render_template('404.html'),404

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
