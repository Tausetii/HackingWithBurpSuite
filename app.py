import os, subprocess, jwt, requests
from flask import Flask, request, redirect, session, render_template, make_response, send_file
import mysql.connector

app = Flask(__name__)
app.secret_key = 'swift-lab-secret'
UPLOADS = os.path.join(os.getcwd(), 'uploads')

def db():
    return mysql.connector.connect(host=os.environ.get('DB_HOST','db'), user=os.environ.get('DB_USER','swift'), password=os.environ.get('DB_PASSWORD','swiftpass'), database=os.environ.get('DB_NAME','swift'))

def query(sql, args=(), one=False):
    c = db(); cur = c.cursor(dictionary=True); cur.execute(sql, args); rows = cur.fetchall(); cur.close(); c.close(); return (rows[0] if rows else None) if one else rows

@app.route('/')
def home(): return render_template('home.html', user=session.get('user'))

@app.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        u, p = request.form.get('username',''), request.form.get('password','')
        # Deliberately vulnerable SQL injection for the login-bypass exercise.
        row = query(f"SELECT * FROM users WHERE username='{u}' AND password='{p}' LIMIT 1", one=True)
        if row: session['user'] = row['username']; session['role'] = row['role']; return redirect('/')
        error = 'Invalid credentials'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/search')
def search():
    q = request.args.get('q','')
    return render_template('search.html', q=q, results=['Swift Comet','Swift Nova','Swift Ranger'])

@app.route('/comments', methods=['GET','POST'])
def comments():
    if request.method == 'POST':
        query('INSERT INTO comments(author,body) VALUES (%s,%s)', (request.form.get('author','guest'), request.form.get('body','')))
    return render_template('comments.html', comments=query('SELECT * FROM comments ORDER BY id DESC'))

@app.route('/booking')
def booking():
    item = query('SELECT * FROM bookings WHERE id=%s', (request.args.get('id','1'),), one=True)
    return render_template('booking.html', booking=item)

@app.route('/admin')
def admin():
    # Deliberately trusts a client-controlled role parameter.
    role = request.args.get('role', session.get('role','customer'))
    return render_template('admin.html', allowed=(role == 'admin'), role=role)

@app.route('/admin/fetch')
def fetch():
    url = request.args.get('url','')
    try: body = requests.get(url, timeout=3).text
    except Exception as e: body = str(e)
    return render_template('result.html', title='Server fetch result', body=body)

@app.route('/internal/secret')
def internal(): return 'Internal fleet service: SWIFT-TRAINING-ONLY-8842'

@app.route('/download')
def download():
    name = request.args.get('file','')
    if '..' in name: return 'Traversal sequence blocked', 400
    path = name if os.path.isabs(name) else os.path.join('/app', name)
    return send_file(path)

@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        f = request.files.get('file')
        if f:
            f.save(os.path.join(UPLOADS, f.filename))
            return redirect('/upload')
    return render_template('upload.html')

@app.route('/uploads/<path:name>')
def uploaded(name):
    path = os.path.join(UPLOADS, name)
    if name.endswith('.py'):
        return subprocess.check_output(['python', path, request.args.get('cmd','')], text=True, stderr=subprocess.STDOUT)
    return send_file(path)

@app.route('/jwt-admin')
def jwt_admin():
    token = request.cookies.get('swift_token')
    if not token: token = jwt.encode({'user':'alice','role':'customer'}, 'training-secret', algorithm='HS256')
    try: claims = jwt.decode(token, options={'verify_signature': False})
    except Exception as e: return str(e), 400
    return render_template('admin.html', allowed=(claims.get('role') == 'admin'), role=claims.get('role'))

if __name__ == '__main__': app.run(host='0.0.0.0', port=8080, debug=False)
