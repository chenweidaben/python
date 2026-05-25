# ── 健澜科技 · AI 医疗管理系统 ────────────────────────
#   Flask 后端 + MySQL 数据库 + REST API
# ──────────────────────────────────────────────────────

from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, date, timedelta
import mysql.connector
import random
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ── MySQL 连接 ────────────────────────────────────────
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '66778899',
    'database': 'jianlan_tech',
    'autocommit': True,
    'buffered': True
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# ── 初始化数据库 ──────────────────────────────────────
def init_database():
    """创建数据库和所有表，插入种子数据"""
    # 先创建数据库
    conn = mysql.connector.connect(
        host='localhost', user='root', password='66778899'
    )
    cursor = conn.cursor()
    cursor.execute('CREATE DATABASE IF NOT EXISTS jianlan_tech CHARACTER SET utf8mb4')
    cursor.close()
    conn.close()

    db = get_db()
    cursor = db.cursor()

    # 用户表
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        real_name VARCHAR(50) NOT NULL,
        role ENUM('管理员', '医生', '技师', '护士') NOT NULL DEFAULT '医生',
        department VARCHAR(100),
        email VARCHAR(100),
        phone VARCHAR(20),
        avatar VARCHAR(50) DEFAULT 'default',
        status ENUM('在职', '离职', '休假') DEFAULT '在职',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    # 患者表
    cursor.execute('''CREATE TABLE IF NOT EXISTS patients (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(50) NOT NULL,
        gender ENUM('男', '女') NOT NULL,
        age INT NOT NULL,
        phone VARCHAR(20),
        id_card VARCHAR(18),
        address VARCHAR(200),
        blood_type VARCHAR(5),
        allergies VARCHAR(500),
        medical_history TEXT,
        emergency_contact VARCHAR(50),
        emergency_phone VARCHAR(20),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    # AI 诊断记录表
    cursor.execute('''CREATE TABLE IF NOT EXISTS ai_diagnostics (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT NOT NULL,
        patient_name VARCHAR(50),
        study_type VARCHAR(100) NOT NULL,
        image_url VARCHAR(500),
        ai_result TEXT NOT NULL,
        confidence DECIMAL(5,2) NOT NULL,
        findings TEXT,
        doctor_id INT,
        doctor_name VARCHAR(50),
        status ENUM('待审核', '已确认', '已驳回', '已归档') DEFAULT '待审核',
        report_url VARCHAR(500),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        confirmed_at DATETIME,
        FOREIGN KEY (patient_id) REFERENCES patients(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    # 医疗设备表
    cursor.execute('''CREATE TABLE IF NOT EXISTS equipment (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        device_type VARCHAR(50) NOT NULL,
        model_number VARCHAR(100),
        serial_number VARCHAR(100) UNIQUE,
        department VARCHAR(100),
        location VARCHAR(200),
        status ENUM('运行中', '维护中', '故障', '报废') DEFAULT '运行中',
        purchase_date DATE,
        last_maintenance DATE,
        next_maintenance DATE,
        responsible_person VARCHAR(50),
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    # 预约挂号表
    cursor.execute('''CREATE TABLE IF NOT EXISTS appointments (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT NOT NULL,
        patient_name VARCHAR(50),
        doctor_name VARCHAR(50) NOT NULL,
        department VARCHAR(100) NOT NULL,
        appointment_date DATE NOT NULL,
        time_slot VARCHAR(20) NOT NULL,
        type VARCHAR(50) DEFAULT '普通门诊',
        status ENUM('已预约', '已签到', '进行中', '已完成', '已取消') DEFAULT '已预约',
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    # 操作日志表
    cursor.execute('''CREATE TABLE IF NOT EXISTS operation_logs (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        username VARCHAR(50),
        action VARCHAR(200) NOT NULL,
        module VARCHAR(50),
        ip_address VARCHAR(50),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')

    db.commit()

    # 检查是否已有数据，没有则插入种子数据
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        seed_data(cursor, db)

    cursor.close()
    db.close()

def seed_data(cursor, db):
    """插入演示种子数据"""
    # 管理员
    cursor.execute('''INSERT INTO users (username, password_hash, real_name, role, department, email, phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s)''',
        ('admin', generate_password_hash('admin123'), '张建国', '管理员', '信息科', 'admin@jianlan.com', '13800001000'))
    # 医生
    cursor.execute('''INSERT INTO users (username, password_hash, real_name, role, department, email, phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s)''',
        ('wangyi', generate_password_hash('123456'), '王逸飞', '医生', '放射科', 'wangyf@jianlan.com', '13800001001'))
    cursor.execute('''INSERT INTO users (username, password_hash, real_name, role, department, email, phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s)''',
        ('liming', generate_password_hash('123456'), '李明慧', '医生', '超声科', 'limh@jianlan.com', '13800001002'))
    cursor.execute('''INSERT INTO users (username, password_hash, real_name, role, department, email, phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s)''',
        ('chenyu', generate_password_hash('123456'), '陈雨桐', '技师', '检验科', 'chenyt@jianlan.com', '13800001003'))

    # 患者
    patients_data = [
        ('赵建国', '男', 58, '13900001101', '肺结节复查', 'O型'),
        ('钱小芳', '女', 35, '13900001102', '乳腺结节筛查', 'A型'),
        ('孙文博', '男', 42, '13900001103', '脑部MRI检查', 'B型'),
        ('李美玲', '女', 67, '13900001104', '心脏彩超', 'AB型'),
        ('周志远', '男', 51, '13900001105', '脊椎CT扫描', 'A型'),
        ('吴丽华', '女', 28, '13900001106', '甲状腺超声', 'O型'),
        ('郑国强', '男', 63, '13900001107', '腹部CT平扫', 'B型'),
        ('王秀英', '女', 45, '13900001108', '乳腺钼靶', 'A型'),
        ('冯大军', '男', 39, '13900001109', '膝关节MRI', 'AB型'),
        ('陈雪莲', '女', 72, '13900001110', '冠脉CTA', 'O型'),
    ]
    for name, gender, age, phone, history, blood in patients_data:
        cursor.execute('''INSERT INTO patients (name,gender,age,phone,medical_history,blood_type)
            VALUES (%s,%s,%s,%s,%s,%s)''', (name, gender, age, phone, history, blood))

    # 获取患者ID用于后续
    cursor.execute('SELECT id, name FROM patients')
    patient_map = {row[1]: row[0] for row in cursor.fetchall()}

    # AI诊断记录
    diag_data = [
        (patient_map['赵建国'], '赵建国', '胸部CT', '/static/img/chest_ct.png', '右肺上叶见8mm磨玻璃结节，边缘清晰，Lung-RADS 3类，建议6个月随访', 96.7,
         '结节形态规则，未见分叶及毛刺征，周围血管无异常聚集', 2, '王逸飞', '已确认'),
        (patient_map['钱小芳'], '钱小芳', '乳腺超声', '/static/img/breast_us.png', '左乳10点钟方向见低回声结节，BI-RADS 3类，建议短期随访', 93.2,
         '结节边界清楚，纵横比<1，内部回声均匀', 3, '李明慧', '已确认'),
        (patient_map['孙文博'], '孙文博', '颅脑MRI', '/static/img/brain_mri.png', '右侧额叶见小片状T2高信号，考虑缺血性脱髓鞘改变', 88.5,
         '病灶无占位效应，DWI未见弥散受限，建议神经内科会诊', 2, '王逸飞', '待审核'),
        (patient_map['李美玲'], '李美玲', '心脏彩超', '/static/img/echo.png', '左室射血分数58%，室间隔轻度增厚，二尖瓣少量反流', 91.3,
         '左室舒张功能减退（I级），建议心内科随访', 3, '李明慧', '已确认'),
        (patient_map['周志远'], '周志远', '脊椎CT', '/static/img/spine_ct.png', 'L4/5椎间盘向后突出约4mm，硬膜囊受压，椎管轻度狭窄', 94.8,
         '突出物信号均匀，未见游离碎片', 2, '王逸飞', '已确认'),
        (patient_map['陈雪莲'], '陈雪莲', '冠脉CTA', '/static/img/coronary_cta.png', '左前降支近段见混合性斑块，管腔狭窄约50%', 89.6,
         '钙化积分287，建议强化降脂治疗', 2, '王逸飞', '已确认'),
    ]
    for diag in diag_data:
        random_date = date.today() - timedelta(days=random.randint(1, 30))
        cursor.execute('''INSERT INTO ai_diagnostics (patient_id,patient_name,study_type,ai_result,confidence,findings,doctor_id,doctor_name,status,created_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
            (*diag, random_date))

    # 设备
    equip_data = [
        ('联影 uCT 780 螺旋CT', 'CT', 'uCT780-2024-0032', 'SN-CT780-20241088', '放射科', '门诊一楼CT室', '运行中', '2024-03-15', '2025-04-10', '2025-07-10'),
        ('迈瑞 Resona R9 超声', '超声', 'ResonaR9-2024-0018', 'SN-R9-20240215', '超声科', '门诊二楼超声室', '运行中', '2024-01-20', '2025-05-01', '2025-08-01'),
        ('西门子 MAGNETOM Vida 3T MRI', 'MRI', 'Vida3T-2024-006', 'SN-MV-20240156', '放射科', '影像楼一楼', '运行中', '2024-06-01', '2025-03-15', '2025-06-15'),
        ('飞利浦 EPIQ 7C 心脏彩超', '超声', 'EPIQ7C-2025-002', 'SN-EP-20250044', '超声科', '门诊二楼心超室', '运行中', '2025-01-10', '2025-04-20', '2025-07-20'),
        ('联影 uDR 780i 数字X线', 'DR', 'uDR780i-2024-0045', 'SN-DR-20240230', '放射科', '门诊一楼DR室', '运行中', '2024-02-20', '2025-05-10', '2025-08-10'),
        ('迈瑞 BC-6800Plus 血球仪', '检验', 'BC6800P-2024-0090', 'SN-BC-20240518', '检验科', '门诊三楼检验科', '维护中', '2024-04-01', '2025-05-22', '2025-06-22'),
        ('日立 3500 全自动生化仪', '检验', '3500-2025-0012', 'SN-HI-20250006', '检验科', '门诊三楼检验科', '运行中', '2025-02-15', '2025-04-28', '2025-07-28'),
        ('GE LOGIQ E10s 超声', '超声', 'LOGIQE10s-2024-0077', 'SN-GE-20241200', '超声科', '住院部二楼超声室', '运行中', '2024-08-10', '2025-03-20', '2025-06-20'),
        ('安保 AED Pro 除颤仪', '急救', 'AEDPro-2025-010', 'SN-AED-2025330', '急诊科', '急诊大厅', '运行中', '2025-01-01', '2025-05-01', '2025-08-01'),
        ('鱼跃 YH-830 呼吸机', '呼吸', 'YH830-2024-0055', 'SN-YY-20240777', 'ICU', '住院部五楼ICU', '运行中', '2024-05-10', '2025-04-15', '2025-07-15'),
    ]
    for eq in equip_data:
        cursor.execute('''INSERT INTO equipment (name,device_type,model_number,serial_number,department,location,status,purchase_date,last_maintenance,next_maintenance)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''', eq)

    # 预约
    depts = ['放射科', '超声科', '检验科', '心内科', '神经内科', '骨科']
    doctors = ['王逸飞', '李明慧', '陈雨桐', '张主任', '刘教授']
    time_slots = ['08:00-09:00', '09:00-10:00', '10:00-11:00', '14:00-15:00', '15:00-16:00']
    apt_statuses = ['已预约', '已签到', '已完成', '已预约', '已预约', '已完成', '已签到', '已取消']
    for i, (pname, pid) in enumerate(list(patient_map.items())[:8]):
        apt_date = date.today() + timedelta(days=random.randint(-5, 10))
        cursor.execute('''INSERT INTO appointments (patient_id,patient_name,doctor_name,department,appointment_date,time_slot,status)
            VALUES (%s,%s,%s,%s,%s,%s,%s)''',
            (pid, pname, random.choice(doctors), random.choice(depts),
             apt_date, random.choice(time_slots), random.choice(apt_statuses)))

    db.commit()

# ── 登录验证装饰器 ────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': '未登录'}), 401
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated

# ── 页面路由 ──────────────────────────────────────────
@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

# ── 认证 API ──────────────────────────────────────────
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username', '')
    password = data.get('password', '')
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute('SELECT * FROM users WHERE username=%s AND status="在职"', (username,))
    user = cursor.fetchone()
    cursor.close()
    db.close()
    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['real_name'] = user['real_name']
        session['role'] = user['role']
        session['department'] = user.get('department', '')
        return jsonify({'success': True, 'user': {
            'real_name': user['real_name'], 'role': user['role'],
            'department': user.get('department', '')
        }})
    return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/current_user')
@login_required
def current_user():
    return jsonify({
        'real_name': session.get('real_name'),
        'role': session.get('role'),
        'department': session.get('department')
    })

# ── 仪表盘统计 API ───────────────────────────────────
@app.route('/api/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute('SELECT COUNT(*) as cnt FROM patients')
    patient_count = cursor.fetchone()['cnt']

    cursor.execute('SELECT COUNT(*) as cnt FROM ai_diagnostics')
    diag_count = cursor.fetchone()['cnt']

    cursor.execute('SELECT COUNT(*) as cnt FROM equipment WHERE status="运行中"')
    equip_count = cursor.fetchone()['cnt']

    cursor.execute('''SELECT COUNT(*) as cnt FROM appointments
        WHERE appointment_date = CURDATE() AND status IN ("已预约","已签到","进行中")''')
    today_apt = cursor.fetchone()['cnt']

    # 近7天诊断数
    cursor.execute('''SELECT DATE(created_at) as dt, COUNT(*) as cnt FROM ai_diagnostics
        WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        GROUP BY dt ORDER BY dt''')
    diag_trend = cursor.fetchall()

    # 科室分布
    cursor.execute('''SELECT department, COUNT(*) as cnt FROM appointments
        WHERE status != "已取消" GROUP BY department ORDER BY cnt DESC''')
    dept_dist = cursor.fetchall()

    # 设备状态分布
    cursor.execute('SELECT status, COUNT(*) as cnt FROM equipment GROUP BY status')
    equip_status = cursor.fetchall()

    # 近期操作日志
    cursor.execute('''SELECT * FROM operation_logs ORDER BY created_at DESC LIMIT 10''')
    logs = cursor.fetchall()

    # 待审核AI诊断
    cursor.execute('''SELECT d.*, p.name as patient_name2 FROM ai_diagnostics d
        LEFT JOIN patients p ON d.patient_id = p.id
        WHERE d.status="待审核" ORDER BY d.created_at DESC LIMIT 5''')
    pending_diags = cursor.fetchall()

    cursor.close()
    db.close()

    return jsonify({
        'stats': {
            'patients': patient_count,
            'diagnostics': diag_count,
            'equipment': equip_count,
            'today_appointments': today_apt
        },
        'diag_trend': diag_trend,
        'dept_distribution': dept_dist,
        'equip_status': equip_status,
        'recent_logs': logs,
        'pending_diags': pending_diags
    })

# ── 患者管理 API ──────────────────────────────────────
@app.route('/api/patients')
@login_required
def api_patients():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    search = request.args.get('search', '')
    offset = (page - 1) * per_page
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if search:
        cursor.execute('SELECT COUNT(*) as total FROM patients WHERE name LIKE %s OR phone LIKE %s',
                       (f'%{search}%', f'%{search}%'))
        total = cursor.fetchone()['total']
        cursor.execute('SELECT * FROM patients WHERE name LIKE %s OR phone LIKE %s ORDER BY id DESC LIMIT %s OFFSET %s',
                       (f'%{search}%', f'%{search}%', per_page, offset))
    else:
        cursor.execute('SELECT COUNT(*) as total FROM patients')
        total = cursor.fetchone()['total']
        cursor.execute('SELECT * FROM patients ORDER BY id DESC LIMIT %s OFFSET %s', (per_page, offset))
    patients = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'patients': patients, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/patients/<int:pid>')
@login_required
def api_patient_detail(pid):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute('SELECT * FROM patients WHERE id=%s', (pid,))
    patient = cursor.fetchone()
    cursor.execute('SELECT * FROM ai_diagnostics WHERE patient_id=%s ORDER BY created_at DESC', (pid,))
    diags = cursor.fetchall()
    cursor.execute('SELECT * FROM appointments WHERE patient_id=%s ORDER BY appointment_date DESC', (pid,))
    appts = cursor.fetchall()
    cursor.close()
    db.close()
    if not patient:
        return jsonify({'error': '患者不存在'}), 404
    return jsonify({'patient': patient, 'diagnostics': diags, 'appointments': appts})

@app.route('/api/patients', methods=['POST'])
@login_required
def api_add_patient():
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''INSERT INTO patients (name,gender,age,phone,id_card,address,blood_type,allergies,medical_history,emergency_contact,emergency_phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
        (data['name'], data['gender'], data['age'], data.get('phone',''), data.get('id_card',''),
         data.get('address',''), data.get('blood_type',''), data.get('allergies',''),
         data.get('medical_history',''), data.get('emergency_contact',''), data.get('emergency_phone','')))
    db.commit()
    pid = cursor.lastrowid
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'新增患者: {data["name"]}', '患者管理')
    return jsonify({'success': True, 'id': pid})

@app.route('/api/patients/<int:pid>', methods=['PUT'])
@login_required
def api_update_patient(pid):
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''UPDATE patients SET name=%s,gender=%s,age=%s,phone=%s,id_card=%s,address=%s,
        blood_type=%s,allergies=%s,medical_history=%s,emergency_contact=%s,emergency_phone=%s WHERE id=%s''',
        (data['name'], data['gender'], data['age'], data.get('phone',''), data.get('id_card',''),
         data.get('address',''), data.get('blood_type',''), data.get('allergies',''),
         data.get('medical_history',''), data.get('emergency_contact',''), data.get('emergency_phone',''), pid))
    db.commit()
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'更新患者: {data["name"]}', '患者管理')
    return jsonify({'success': True})

@app.route('/api/patients/<int:pid>', methods=['DELETE'])
@login_required
def api_delete_patient(pid):
    if session['role'] != '管理员':
        return jsonify({'error': '权限不足'}), 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM patients WHERE id=%s', (pid,))
    db.commit()
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'删除患者 ID:{pid}', '患者管理')
    return jsonify({'success': True})

# ── AI 诊断 API ───────────────────────────────────────
@app.route('/api/diagnostics')
@login_required
def api_diagnostics():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    status = request.args.get('status', '')
    offset = (page - 1) * per_page
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if status:
        cursor.execute('SELECT COUNT(*) as total FROM ai_diagnostics WHERE status=%s', (status,))
        total = cursor.fetchone()['total']
        cursor.execute('SELECT * FROM ai_diagnostics WHERE status=%s ORDER BY created_at DESC LIMIT %s OFFSET %s',
                       (status, per_page, offset))
    else:
        cursor.execute('SELECT COUNT(*) as total FROM ai_diagnostics')
        total = cursor.fetchone()['total']
        cursor.execute('SELECT * FROM ai_diagnostics ORDER BY created_at DESC LIMIT %s OFFSET %s', (per_page, offset))
    diags = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'diagnostics': diags, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/diagnostics/<int:did>', methods=['PUT'])
@login_required
def api_update_diagnostic(did):
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    if 'status' in data:
        cursor.execute('UPDATE ai_diagnostics SET status=%s, confirmed_at=NOW() WHERE id=%s',
                       (data['status'], did))
    db.commit()
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'更新诊断 ID:{did} 状态为 {data.get("status","")}', 'AI诊断')
    return jsonify({'success': True})

@app.route('/api/diagnostics', methods=['POST'])
@login_required
def api_add_diagnostic():
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''INSERT INTO ai_diagnostics (patient_id,patient_name,study_type,ai_result,confidence,findings,doctor_id,doctor_name,status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,"待审核")''',
        (data['patient_id'], data['patient_name'], data['study_type'], data['ai_result'],
         data['confidence'], data.get('findings',''), session['user_id'], session['real_name']))
    db.commit()
    did = cursor.lastrowid
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'新增AI诊断: {data["study_type"]}', 'AI诊断')
    return jsonify({'success': True, 'id': did})

# ── 设备管理 API ──────────────────────────────────────
@app.route('/api/equipment')
@login_required
def api_equipment():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    status = request.args.get('status', '')
    search = request.args.get('search', '')
    offset = (page - 1) * per_page
    db = get_db()
    cursor = db.cursor(dictionary=True)
    conditions = []
    params = []
    if status:
        conditions.append('status=%s')
        params.append(status)
    if search:
        conditions.append('(name LIKE %s OR department LIKE %s)')
        params.extend([f'%{search}%', f'%{search}%'])
    where = ' WHERE ' + ' AND '.join(conditions) if conditions else ''
    cursor.execute(f'SELECT COUNT(*) as total FROM equipment{where}', tuple(params))
    total = cursor.fetchone()['total']
    cursor.execute(f'SELECT * FROM equipment{where} ORDER BY id DESC LIMIT %s OFFSET %s',
                   tuple(params + [per_page, offset]))
    equipment = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'equipment': equipment, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/equipment', methods=['POST'])
@login_required
def api_add_equipment():
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''INSERT INTO equipment (name,device_type,model_number,serial_number,department,location,status,purchase_date,last_maintenance,next_maintenance,responsible_person,notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
        (data['name'], data['device_type'], data.get('model_number',''), data.get('serial_number',''),
         data.get('department',''), data.get('location',''), data.get('status','运行中'),
         data.get('purchase_date'), data.get('last_maintenance'), data.get('next_maintenance'),
         data.get('responsible_person',''), data.get('notes','')))
    db.commit()
    eid = cursor.lastrowid
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'新增设备: {data["name"]}', '设备管理')
    return jsonify({'success': True, 'id': eid})

@app.route('/api/equipment/<int:eid>', methods=['PUT'])
@login_required
def api_update_equipment(eid):
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''UPDATE equipment SET name=%s,device_type=%s,model_number=%s,serial_number=%s,
        department=%s,location=%s,status=%s,purchase_date=%s,last_maintenance=%s,next_maintenance=%s,
        responsible_person=%s,notes=%s WHERE id=%s''',
        (data['name'], data['device_type'], data.get('model_number',''), data.get('serial_number',''),
         data.get('department',''), data.get('location',''), data.get('status','运行中'),
         data.get('purchase_date'), data.get('last_maintenance'), data.get('next_maintenance'),
         data.get('responsible_person',''), data.get('notes',''), eid))
    db.commit()
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'更新设备: {data["name"]}', '设备管理')
    return jsonify({'success': True})

# ── 预约管理 API ──────────────────────────────────────
@app.route('/api/appointments')
@login_required
def api_appointments():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    offset = (page - 1) * per_page
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute('SELECT COUNT(*) as total FROM appointments')
    total = cursor.fetchone()['total']
    cursor.execute('SELECT * FROM appointments ORDER BY appointment_date DESC, FIELD(status, "已预约","已签到","进行中","已完成","已取消") LIMIT %s OFFSET %s',
                   (per_page, offset))
    apps = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'appointments': apps, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/appointments', methods=['POST'])
@login_required
def api_add_appointment():
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''INSERT INTO appointments (patient_id,patient_name,doctor_name,department,appointment_date,time_slot,type,notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)''',
        (data['patient_id'], data['patient_name'], data['doctor_name'], data['department'],
         data['appointment_date'], data['time_slot'], data.get('type','普通门诊'), data.get('notes','')))
    db.commit()
    aid = cursor.lastrowid
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'新增预约: {data["patient_name"]}', '预约管理')
    return jsonify({'success': True, 'id': aid})

@app.route('/api/appointments/<int:aid>', methods=['PUT'])
@login_required
def api_update_appointment(aid):
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('UPDATE appointments SET status=%s WHERE id=%s', (data['status'], aid))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'success': True})

# ── 用户管理 API ──────────────────────────────────────
@app.route('/api/users')
@login_required
def api_users():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute('SELECT id,username,real_name,role,department,email,phone,status,created_at FROM users ORDER BY id')
    users = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'users': users})

@app.route('/api/users', methods=['POST'])
@login_required
def api_add_user():
    if session['role'] != '管理员':
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''INSERT INTO users (username,password_hash,real_name,role,department,email,phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s)''',
        (data['username'], generate_password_hash(data.get('password','123456')),
         data['real_name'], data['role'], data.get('department',''), data.get('email',''), data.get('phone','')))
    db.commit()
    uid = cursor.lastrowid
    cursor.close()
    db.close()
    _log(session['user_id'], session['username'], f'新增用户: {data["real_name"]}', '用户管理')
    return jsonify({'success': True, 'id': uid})

@app.route('/api/users/<int:uid>', methods=['DELETE'])
@login_required
def api_delete_user(uid):
    if session['role'] != '管理员':
        return jsonify({'error': '权限不足'}), 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM users WHERE id=%s', (uid,))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'success': True})

# ── 操作日志 ──────────────────────────────────────────
def _log(uid, username, action, module):
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute('INSERT INTO operation_logs (user_id,username,action,module) VALUES (%s,%s,%s,%s)',
                       (uid, username, action, module))
        db.commit()
        cursor.close()
        db.close()
    except:
        pass

# ── 启动 ──────────────────────────────────────────────
if __name__ == '__main__':
    print('=' * 50)
    print('   Jianlan Tech - AI Medical Management System v1.0')
    print('   Initializing database...')
    print('=' * 50)
    init_database()
    print('[OK] Database initialized')
    print('[OK] Default admin: admin / admin123')
    print('[OK] Server: http://localhost:5000')
    print()
    app.run(host='0.0.0.0', port=5000, debug=True)
