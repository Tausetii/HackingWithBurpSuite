import os, subprocess, jwt, requests
from urllib.parse import urlparse
from urllib.parse import quote
from flask import Flask, request, redirect, session, render_template, make_response, send_file
import mysql.connector

app = Flask(__name__)
app.secret_key = 'swift-lab-secret'
UPLOADS = os.path.join(os.getcwd(), 'uploads')
FLAGS = {'sqli':'SWIFT{query_strings_unlock_the_fleet}','idor':'SWIFT{object_ids_need_authorization}','role':'SWIFT{never_trust_the_role_parameter}','rxss':'SWIFT{reflected_input_needs_contextual_encoding}','sxss':'SWIFT{stored_content_is_still_untrusted}','ssrf':'SWIFT{the_server_can_reach_what_you_cannot}','path':'SWIFT{absolute_paths_are_paths_too}','upload':'SWIFT{uploads_are_not_executable_code}','jwt':'SWIFT{signatures_must_be_verified}'}

def award(key):
    session['revealed_flag'] = FLAGS[key]

@app.context_processor
def lab_state():
    return {'revealed_flag': session.get('revealed_flag'), 'user': session.get('user')}

@app.after_request
def default_admin_cookie(response):
    if 'isAdmin' not in request.cookies:
        response.set_cookie('isAdmin', 'false', httponly=False, samesite='Lax')
    return response

def db():
    return mysql.connector.connect(host=os.environ.get('DB_HOST','db'), user=os.environ.get('DB_USER','swift'), password=os.environ.get('DB_PASSWORD','swiftpass'), database=os.environ.get('DB_NAME','swift'))

def query(sql, args=(), one=False):
    c = db(); cur = c.cursor(dictionary=True); cur.execute(sql, args); rows = cur.fetchall(); c.commit(); cur.close(); c.close(); return (rows[0] if rows else None) if one else rows

@app.route('/')
def home(): return render_template('home.html', user=session.get('user'))

@app.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        u, p = request.form.get('username',''), request.form.get('password','')
        sql_u = u.rstrip() + ' ' if u.rstrip().endswith('--') else u
        # Deliberately vulnerable SQL injection for the login-bypass exercise.
        try:
            row = query(f"SELECT * FROM (SELECT * FROM users ORDER BY (username='admin') DESC) AS ordered_users WHERE username='{sql_u}' AND password='{p}' LIMIT 1", one=True)
        except mysql.connector.Error:
            # Keep malformed training attempts inside the lab instead of returning a 500 page.
            row = None
        if row:
            session['user'] = row['username']; session['role'] = row['role']
            if row['username'] == 'admin': award('sqli')
            return redirect('/')
        error = 'Invalid credentials'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/search')
def search():
    q = request.args.get('q','')
    if '<script' in q.lower() or 'onerror=' in q.lower(): award('rxss')
    return render_template('search.html', q=q, results=['Swift Comet','Swift Nova','Swift Ranger'])

@app.route('/comments', methods=['GET','POST'])
def comments():
    if request.method == 'POST':
        body = request.form.get('body','')
        query('INSERT INTO comments(author,body) VALUES (%s,%s)', (request.form.get('author','guest'), body))
        return redirect('/comments')
    rows = query('SELECT * FROM comments ORDER BY id DESC')
    if any('<script' in row['body'].lower() or 'onerror=' in row['body'].lower() for row in rows): award('sxss')
    return render_template('comments.html', comments=rows)

@app.route('/booking')
def booking():
    item = query('SELECT * FROM bookings WHERE id=%s', (request.args.get('id','1'),), one=True)
    if request.args.get('id') not in (None, '1'): award('idor')
    return render_template('booking.html', booking=item)

@app.route('/admin')
def admin():
    # Deliberately trusts a client-controlled cookie.
    is_admin = request.cookies.get('isAdmin', 'false').lower() == 'true'
    if is_admin: award('role')
    return render_template('admin.html', allowed=is_admin, role=request.cookies.get('isAdmin', 'false'))

@app.route('/admin/fetch')
def fetch():
    url = request.args.get('url','')
    if urlparse(url).hostname in ('127.0.0.1', 'localhost', '::1'): award('ssrf')
    try: body = requests.get(url, timeout=3).text
    except Exception as e: body = str(e)
    return render_template('result.html', title='Server fetch result', body=body)

@app.route('/fleet-pulse-7xq9')
def fleet_pulse(): return 'Fleet pulse: all rental vehicles available. No customer data is exposed.'

@app.route('/download')
def download():
    name = request.args.get('file','')
    if '..' in name: return 'Traversal sequence blocked', 400
    path = name if os.path.isabs(name) else os.path.join('/app', name)
    if os.path.isabs(name): award('path')
    return send_file(path)

@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        f = request.files.get('file')
        if f:
            f.save(os.path.join(UPLOADS, f.filename))
            if f.filename.endswith('.py'): award('upload')
            return redirect('/upload?uploaded=' + quote(f.filename))
    return render_template('upload.html', uploaded=request.args.get('uploaded'))

@app.route('/uploads/<path:name>')
def uploaded(name):
    path = os.path.join(UPLOADS, name)
    if name.endswith('.py'):
        try:
            return subprocess.check_output(['python', path, request.args.get('cmd','')], text=True, stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError as error:
            return f'Uploaded script failed with exit code {error.returncode}:\n\n{error.output}', 500
        except OSError as error:
            return f'Unable to execute uploaded script: {error}', 500
    return send_file(path)

@app.route('/jwt-admin')
def jwt_admin():
    token = request.cookies.get('swift_token')
    new_token = False
    if not token:
        token = jwt.encode({'user':'alice','role':'customer'}, 'training-secret', algorithm='HS256')
        new_token = True
    try: claims = jwt.decode(token, options={'verify_signature': False})
    except Exception as e: return str(e), 400
    if claims.get('role') == 'admin': award('jwt')
    response = make_response(render_template('admin.html', allowed=(claims.get('role') == 'admin'), role=claims.get('role')))
    if new_token: response.set_cookie('swift_token', token, httponly=False, samesite='Lax')
    return response

@app.route('/ctf')
def ctf():
    stages = [('01','SQL injection login bypass','sqli','Find a way to bypass the login page to get into the admin account.'),('02','Insecure direct object reference','idor','Access another customer’s booking without being that customer.'),('03','Cookie-based access control','role','Gain access to the administration area as a regular customer.'),('04','Reflected XSS','rxss','Make attacker-controlled content execute when a search result is viewed.'),('05','Stored XSS','sxss','Persist attacker-controlled content so it executes for later visitors.'),('06','Server-side request forgery','ssrf','Make the application retrieve a resource from its own internal network.'),('07','Absolute-path file read','path','Read a local file that should not be exposed through the download feature.'),('08','Web-shell upload','upload','Upload a file that gives you command execution on the lab server.'),('09','JWT signature bypass','jwt','Reach the admin area by abusing trust in an authentication token.')]
    return render_template('ctf.html', stages=stages, solved=session.get('flags', []), message=session.pop('ctf_message', None))

@app.route('/ctf/submit', methods=['POST'])
def submit_flag():
    submitted = request.form.get('flag','').strip()
    key = next((key for key, value in FLAGS.items() if value == submitted), None)
    if key:
        session.setdefault('flags', [])
        if key not in session['flags']: session['flags'].append(key)
        session['ctf_message'] = 'Flag accepted. Objective marked complete.'
    else:
        session['ctf_message'] = 'That flag is not correct yet.'
    return redirect('/ctf')

@app.route('/ctf/reset', methods=['POST'])
def reset_ctf():
    session.pop('flags', None)
    session.pop('revealed_flag', None)
    session['ctf_message'] = 'CTF progress reset for this browser session.'
    response = redirect('/ctf')
    response.set_cookie('isAdmin', 'false', httponly=False, samesite='Lax')
    return response

if __name__ == '__main__': app.run(host='0.0.0.0', port=8080, debug=False)
