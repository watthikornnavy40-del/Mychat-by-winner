import os, json
from flask import Flask, render_template, request, redirect, url_for
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.secret_key = "lego_roblox_final_secure"
socketio = SocketIO(app, cors_allowed_origins="*")

# --- 🛠 ตั้งค่า ADMIN ---
ADMIN_LIST = ["watthikorn"] # เปลี่ยนชื่อของคุณที่นี่

# --- ฟังก์ชันจัดการ Database ป้องกันบัคไฟล์พัง ---
def load_db(file):
    if not os.path.exists(file): return []
    try:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except: return []

def save_db(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False) # รองรับภาษาไทย

@app.route('/')
def index():
    return render_template('index.html', page="auth") # หน้าแรกต้องเป็น Login เสมอ

@app.route('/login', methods=['POST'])
def do_login():
    u, p = request.form.get('username'), request.form.get('password')
    users = {}
    if os.path.exists("users.txt"):
        with open("users.txt", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) == 2: users[parts[0]] = parts[1]

    if u in users and users[u] == p:
        return render_template('index.html', 
                               page="feed", 
                               username=u, 
                               is_admin=(u in ADMIN_LIST), # ส่งสถานะแอดมิน
                               chat_history=json.dumps(load_db("chat.json")),
                               clips_history=json.dumps(load_db("clips.json")),
                               all_users=list(users.keys()))
    return redirect('/')

# --- Socket Events ---
@socketio.on('send_msg')
def handle_msg(data):
    h = load_db("chat.json")
    h.append(data)
    save_db("chat.json", h[-50:])
    emit('receive_msg', data, broadcast=True)

@socketio.on('upload_clip')
def handle_clip(data):
    c = load_db("clips.json")
    c.insert(0, data)
    save_db("clips.json", c[:20])
    emit('new_clip', data, broadcast=True)

@socketio.on('admin_command')
def handle_admin(data):
    # เช็คสิทธิ์แอดมินอีกครั้งเพื่อความปลอดภัยสูงสุด
    if data.get('admin_name') in ADMIN_LIST:
        if data['action'] == 'ban':
            emit('user_banned_broadcast', {'target': data['target']}, broadcast=True)
        elif data['action'] == 'announce':
            emit('server_announcement', {'msg': data['msg']}, broadcast=True)

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=9999)
