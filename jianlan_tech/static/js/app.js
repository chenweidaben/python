// ── 健澜科技 · AI医疗管理系统 - 前端JS ──────────────
let currentPage = 'dashboard';
let currentUser = null;
let chartInstances = {};

// ── 初始化 ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const res = await fetch('/api/current_user');
        if (!res.ok) { window.location.href = '/login'; return; }
        currentUser = await res.json();
        document.getElementById('displayName').textContent = currentUser.real_name;
        document.getElementById('displayRole').textContent = currentUser.role + ' | ' + currentUser.department;
        document.getElementById('avatarChar').textContent = currentUser.real_name[0];
        navigateTo('dashboard');
    } catch (e) {
        window.location.href = '/login';
    }
});

// ── 页面导航 ────────────────────────────────────────
function navigateTo(page) {
    currentPage = page;
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.getElementById('page-' + page).classList.add('active');
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const navItem = document.querySelector(`[data-page="${page}"]`);
    if (navItem) navItem.classList.add('active');

    if (page === 'dashboard') loadDashboard();
    else if (page === 'patients') loadPatients();
    else if (page === 'diagnostics') loadDiagnostics();
    else if (page === 'equipment') loadEquipment();
    else if (page === 'appointments') loadAppointments();
    else if (page === 'users') loadUsers();
}

// ── 仪表盘 ──────────────────────────────────────────
async function loadDashboard() {
    const res = await fetch('/api/dashboard');
    const data = await res.json();
    document.getElementById('stat-patients').textContent = data.stats.patients;
    document.getElementById('stat-diagnostics').textContent = data.stats.diagnostics;
    document.getElementById('stat-equipment').textContent = data.stats.equipment;
    document.getElementById('stat-appointments').textContent = data.stats.today_appointments;

    // 诊断趋势图
    const labels = data.diag_trend.map(d => d.dt);
    const values = data.diag_trend.map(d => d.cnt);
    renderChart('diagTrendChart', 'line', labels, values, 'AI诊断趋势（近7天）', '#2b8cff');

    // 科室分布图
    const deptLabels = data.dept_distribution.map(d => d.department);
    const deptValues = data.dept_distribution.map(d => d.cnt);
    renderPieChart('deptChart', deptLabels, deptValues, '科室预约分布');

    // 设备状态
    const eqLabels = data.equip_status.map(d => d.status);
    const eqValues = data.equip_status.map(d => d.cnt);
    renderPieChart('equipStatusChart', eqLabels, eqValues, '设备状态分布');

    // 近期日志
    const logBody = document.getElementById('logTableBody');
    logBody.innerHTML = data.recent_logs.map(l => `
        <tr>
            <td>${l.username}</td><td>${l.action}</td><td>${l.module}</td>
            <td style="color:var(--text-secondary)">${new Date(l.created_at).toLocaleString('zh-CN')}</td>
        </tr>`).join('') || '<tr><td colspan="4" style="text-align:center;color:var(--text-secondary)">暂无日志</td></tr>';
}

function renderChart(canvasId, type, labels, data, title, color) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    if (chartInstances[canvasId]) chartInstances[canvasId].destroy();
    chartInstances[canvasId] = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                label: title,
                data: data,
                borderColor: color,
                backgroundColor: type === 'line' ? 'rgba(43,140,255,0.1)' : [
                    'rgba(0,214,143,0.7)', 'rgba(43,140,255,0.7)', 'rgba(255,169,64,0.7)',
                    'rgba(255,77,90,0.7)', 'rgba(166,124,255,0.7)'
                ],
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointBackgroundColor: color
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: 'rgba(180,200,240,0.7)', font: { size: 12 } } }
            },
            scales: type === 'line' ? {
                x: { ticks: { color: 'rgba(180,200,240,0.5)', font: { size: 11 } }, grid: { color: 'rgba(50,120,220,0.08)' } },
                y: { ticks: { color: 'rgba(180,200,240,0.5)', font: { size: 11 }, stepSize: 1 }, grid: { color: 'rgba(50,120,220,0.08)' }, beginAtZero: true }
            } : undefined
        }
    });
}

function renderPieChart(canvasId, labels, data, title) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    if (chartInstances[canvasId]) chartInstances[canvasId].destroy();
    chartInstances[canvasId] = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: ['rgba(0,214,143,0.7)', 'rgba(43,140,255,0.7)', 'rgba(255,169,64,0.7)', 'rgba(255,77,90,0.7)', 'rgba(166,124,255,0.7)'],
                borderColor: 'rgba(8,12,31,0.8)',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: { display: true, text: title, color: 'rgba(180,200,240,0.7)', font: { size: 13 }, padding: 10 },
                legend: { position: 'bottom', labels: { color: 'rgba(180,200,240,0.7)', font: { size: 11 }, padding: 15 } }
            }
        }
    });
}

// ── 患者管理 ────────────────────────────────────────
let patientPage = 1, patientTotal = 0;

async function loadPatients(page = 1) {
    patientPage = page;
    const search = document.getElementById('patientSearch')?.value || '';
    const res = await fetch(`/api/patients?page=${page}&search=${encodeURIComponent(search)}`);
    const data = await res.json();
    patientTotal = data.total;
    const tbody = document.getElementById('patientTableBody');
    tbody.innerHTML = data.patients.map(p => `
        <tr>
            <td>${p.id}</td>
            <td style="color:var(--accent-light);cursor:pointer" onclick="viewPatient(${p.id})">${p.name}</td>
            <td>${p.gender}</td><td>${p.age}</td>
            <td>${p.phone || '-'}</td>
            <td>${p.blood_type || '-'}</td>
            <td style="color:var(--text-secondary)">${new Date(p.created_at).toLocaleDateString('zh-CN')}</td>
            <td>
                <button class="btn btn-sm btn-warning" onclick="editPatient(${p.id})">编辑</button>
                ${currentUser.role === '管理员' ? `<button class="btn btn-sm btn-danger" onclick="deletePatient(${p.id})">删除</button>` : ''}
            </td>
        </tr>`).join('') || '<tr><td colspan="8" style="text-align:center;color:var(--text-secondary)">暂无数据</td></tr>';
    renderPagination('patientPagination', patientPage, patientTotal, 10, loadPatients);
}

async function viewPatient(pid) {
    const res = await fetch(`/api/patients/${pid}`);
    const data = await res.json();
    const p = data.patient;
    const diags = data.diagnostics.slice(0, 5);
    document.getElementById('patientDetailContent').innerHTML = `
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
            <div><strong>姓名：</strong>${p.name}</div><div><strong>性别：</strong>${p.gender}</div>
            <div><strong>年龄：</strong>${p.age}</div><div><strong>血型：</strong>${p.blood_type || '-'}</div>
            <div><strong>电话：</strong>${p.phone || '-'}</div><div><strong>身份证：</strong>${p.id_card || '-'}</div>
            <div style="grid-column:1/-1"><strong>地址：</strong>${p.address || '-'}</div>
            <div style="grid-column:1/-1"><strong>过敏史：</strong>${p.allergies || '无'}</div>
            <div style="grid-column:1/-1"><strong>病史：</strong>${p.medical_history || '无'}</div>
            <div><strong>紧急联系人：</strong>${p.emergency_contact || '-'}</div><div><strong>紧急电话：</strong>${p.emergency_phone || '-'}</div>
        </div>
        <h4 style="margin:20px 0 12px;color:var(--accent-light)">AI诊断记录</h4>
        ${diags.map(d => `
            <div style="padding:8px 12px;margin-bottom:6px;border-radius:8px;background:rgba(255,255,255,0.03);border:1px solid var(--border-color)">
                <span class="badge badge-info">${d.study_type}</span>
                <span style="font-size:12px;color:var(--text-secondary);margin-left:10px">${new Date(d.created_at).toLocaleString('zh-CN')}</span>
                <span class="badge ${d.status==='已确认'?'badge-success':d.status==='待审核'?'badge-warning':'badge-danger'}" style="float:right">${d.status}</span>
                <p style="font-size:12px;margin-top:4px;color:var(--text-secondary)">${d.ai_result}</p>
            </div>`).join('') || '<p style="color:var(--text-secondary);font-size:13px">暂无诊断记录</p>'}
    `;
    document.getElementById('patientDetailModal').classList.add('show');
}

function closeModal(id) { document.getElementById(id).classList.remove('show'); }

function showAddPatient() {
    document.getElementById('patientFormTitle').textContent = '新增患者';
    document.getElementById('patientForm').reset();
    document.getElementById('patientEditId').value = '';
    document.getElementById('patientModal').classList.add('show');
}

async function editPatient(pid) {
    const res = await fetch(`/api/patients/${pid}`);
    const data = await res.json();
    const p = data.patient;
    document.getElementById('patientFormTitle').textContent = '编辑患者';
    document.getElementById('patientEditId').value = p.id;
    ['name','gender','age','phone','id_card','address','blood_type','allergies','medical_history','emergency_contact','emergency_phone'].forEach(k => {
        const el = document.querySelector(`[name="${k}"]`);
        if (el) el.value = p[k] || '';
    });
    document.getElementById('patientModal').classList.add('show');
}

async function savePatient() {
    const form = document.getElementById('patientForm');
    const data = Object.fromEntries(new FormData(form));
    const pid = document.getElementById('patientEditId').value;
    const url = pid ? `/api/patients/${pid}` : '/api/patients';
    const method = pid ? 'PUT' : 'POST';
    await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    closeModal('patientModal');
    loadPatients(patientPage);
}

async function deletePatient(pid) {
    if (!confirm('确认删除该患者？此操作不可逆！')) return;
    await fetch(`/api/patients/${pid}`, { method: 'DELETE' });
    loadPatients(patientPage);
}

// ── AI诊断管理 ──────────────────────────────────────
let diagPage = 1, diagTotal = 0;

async function loadDiagnostics(page = 1) {
    diagPage = page;
    const status = document.getElementById('diagStatusFilter')?.value || '';
    const res = await fetch(`/api/diagnostics?page=${page}&status=${encodeURIComponent(status)}`);
    const data = await res.json();
    diagTotal = data.total;
    document.getElementById('diagTableBody').innerHTML = data.diagnostics.map(d => `
        <tr>
            <td>${d.id}</td><td>${d.patient_name}</td>
            <td><span class="badge badge-info">${d.study_type}</span></td>
            <td style="max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${d.ai_result}">${d.ai_result}</td>
            <td>${d.confidence}%</td><td>${d.doctor_name}</td>
            <td><span class="badge ${d.status==='已确认'?'badge-success':d.status==='待审核'?'badge-warning':d.status==='已驳回'?'badge-danger':'badge-purple'}">${d.status}</span></td>
            <td style="color:var(--text-secondary)">${new Date(d.created_at).toLocaleDateString('zh-CN')}</td>
            <td>
                ${d.status === '待审核' ? `<button class="btn btn-sm btn-success" onclick="confirmDiag(${d.id})">确认</button>
                 <button class="btn btn-sm btn-danger" onclick="rejectDiag(${d.id})">驳回</button>` : ''}
            </td>
        </tr>`).join('') || '<tr><td colspan="9" style="text-align:center;color:var(--text-secondary)">暂无诊断记录</td></tr>';
    renderPagination('diagPagination', diagPage, diagTotal, 10, loadDiagnostics);
}

async function confirmDiag(did) {
    await fetch(`/api/diagnostics/${did}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: '已确认' }) });
    loadDiagnostics(diagPage);
}

async function rejectDiag(did) {
    await fetch(`/api/diagnostics/${did}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: '已驳回' }) });
    loadDiagnostics(diagPage);
}

function showAddDiag() {
    document.getElementById('diagForm').reset();
    document.getElementById('diagModal').classList.add('show');
}

async function saveDiag() {
    const form = document.getElementById('diagForm');
    const data = Object.fromEntries(new FormData(form));
    data.confidence = parseFloat(data.confidence);
    await fetch('/api/diagnostics', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    closeModal('diagModal');
    loadDiagnostics(diagPage);
}

// ── 设备管理 ────────────────────────────────────────
let equipPage = 1, equipTotal = 0;

async function loadEquipment(page = 1) {
    equipPage = page;
    const status = document.getElementById('equipStatusFilter')?.value || '';
    const search = document.getElementById('equipSearch')?.value || '';
    const res = await fetch(`/api/equipment?page=${page}&status=${encodeURIComponent(status)}&search=${encodeURIComponent(search)}`);
    const data = await res.json();
    equipTotal = data.total;
    document.getElementById('equipTableBody').innerHTML = data.equipment.map(e => `
        <tr>
            <td>${e.id}</td>
            <td>${e.name}</td>
            <td>${e.device_type}</td>
            <td>${e.department || '-'}</td>
            <td><span class="badge ${e.status==='运行中'?'badge-success':e.status==='维护中'?'badge-warning':e.status==='故障'?'badge-danger':'badge-purple'}">${e.status}</span></td>
            <td>${e.location || '-'}</td>
            <td style="color:var(--text-secondary)">${e.next_maintenance || '-'}</td>
            <td>
                <button class="btn btn-sm btn-warning" onclick="editEquip(${e.id})">编辑</button>
            </td>
        </tr>`).join('') || '<tr><td colspan="8" style="text-align:center;color:var(--text-secondary)">暂无设备</td></tr>';
    renderPagination('equipPagination', equipPage, equipTotal, 10, loadEquipment);
}

function showAddEquip() {
    document.getElementById('equipFormTitle').textContent = '新增设备';
    document.getElementById('equipForm').reset();
    document.getElementById('equipEditId').value = '';
    document.getElementById('equipModal').classList.add('show');
}

async function editEquip(eid) {
    const res = await fetch('/api/equipment?page=1&per_page=100');
    const data = await res.json();
    const eq = data.equipment.find(e => e.id === eid);
    if (!eq) return;
    document.getElementById('equipFormTitle').textContent = '编辑设备';
    document.getElementById('equipEditId').value = eq.id;
    ['name','device_type','model_number','serial_number','department','location','status','purchase_date','last_maintenance','next_maintenance','responsible_person','notes'].forEach(k => {
        const el = document.querySelector(`#equipForm [name="${k}"]`);
        if (el) el.value = eq[k] || '';
    });
    document.getElementById('equipModal').classList.add('show');
}

async function saveEquip() {
    const form = document.getElementById('equipForm');
    const data = Object.fromEntries(new FormData(form));
    const eid = document.getElementById('equipEditId').value;
    const url = eid ? `/api/equipment/${eid}` : '/api/equipment';
    const method = eid ? 'PUT' : 'POST';
    await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    closeModal('equipModal');
    loadEquipment(equipPage);
}

// ── 预约管理 ────────────────────────────────────────
let apptPage = 1, apptTotal = 0;

async function loadAppointments(page = 1) {
    apptPage = page;
    const res = await fetch(`/api/appointments?page=${page}`);
    const data = await res.json();
    apptTotal = data.total;
    document.getElementById('apptTableBody').innerHTML = data.appointments.map(a => `
        <tr>
            <td>${a.id}</td><td>${a.patient_name}</td><td>${a.doctor_name}</td>
            <td>${a.department}</td><td>${a.appointment_date}</td><td>${a.time_slot}</td>
            <td>${a.type}</td>
            <td><span class="badge ${a.status==='已完成'?'badge-success':a.status==='已签到'||a.status==='进行中'?'badge-info':a.status==='已预约'?'badge-warning':'badge-danger'}">${a.status}</span></td>
            <td>
                ${a.status === '已预约' ? `<button class="btn btn-sm btn-success" onclick="updateAppt(${a.id},'已签到')">签到</button>` : ''}
                ${a.status === '已签到' ? `<button class="btn btn-sm btn-info" onclick="updateAppt(${a.id},'进行中')">开始</button>` : ''}
                ${a.status === '进行中' ? `<button class="btn btn-sm btn-success" onclick="updateAppt(${a.id},'已完成')">完成</button>` : ''}
            </td>
        </tr>`).join('') || '<tr><td colspan="9" style="text-align:center;color:var(--text-secondary)">暂无预约</td></tr>';
    renderPagination('apptPagination', apptPage, apptTotal, 10, loadAppointments);
}

async function updateAppt(aid, status) {
    await fetch(`/api/appointments/${aid}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) });
    loadAppointments(apptPage);
}

function showAddAppt() {
    document.getElementById('apptForm').reset();
    document.getElementById('apptModal').classList.add('show');
}

async function saveAppt() {
    const form = document.getElementById('apptForm');
    const data = Object.fromEntries(new FormData(form));
    await fetch('/api/appointments', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    closeModal('apptModal');
    loadAppointments(apptPage);
}

// ── 用户管理 ────────────────────────────────────────
async function loadUsers() {
    const res = await fetch('/api/users');
    const data = await res.json();
    document.getElementById('userTableBody').innerHTML = data.users.map(u => `
        <tr>
            <td>${u.id}</td><td>${u.username}</td><td>${u.real_name}</td>
            <td><span class="badge badge-info">${u.role}</span></td>
            <td>${u.department || '-'}</td><td>${u.email || '-'}</td>
            <td><span class="badge ${u.status==='在职'?'badge-success':'badge-danger'}">${u.status}</span></td>
            <td style="color:var(--text-secondary)">${new Date(u.created_at).toLocaleDateString('zh-CN')}</td>
            <td>
                ${currentUser.role === '管理员' ? `<button class="btn btn-sm btn-danger" onclick="deleteUser(${u.id})">删除</button>` : ''}
            </td>
        </tr>`).join('');
}

function showAddUser() {
    document.getElementById('userForm').reset();
    document.getElementById('userModal').classList.add('show');
}

async function saveUser() {
    const form = document.getElementById('userForm');
    const data = Object.fromEntries(new FormData(form));
    await fetch('/api/users', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    closeModal('userModal');
    loadUsers();
}

async function deleteUser(uid) {
    if (!confirm('确认删除该用户？')) return;
    await fetch(`/api/users/${uid}`, { method: 'DELETE' });
    loadUsers();
}

// ── 退出登录 ────────────────────────────────────────
async function logout() {
    await fetch('/api/logout', { method: 'POST' });
    window.location.href = '/login';
}

// ── 分页工具 ────────────────────────────────────────
function renderPagination(containerId, page, total, perPage, callback) {
    const totalPages = Math.ceil(total / perPage);
    const container = document.getElementById(containerId);
    if (totalPages <= 1) { container.innerHTML = ''; return; }
    let html = `<button ${page <= 1 ? 'disabled' : ''} onclick="event.preventDefault();(${callback.name})(${page-1})">上一页</button>`;
    const start = Math.max(1, page - 2);
    const end = Math.min(totalPages, page + 2);
    if (start > 1) html += `<button onclick="event.preventDefault();(${callback.name})(1)">1</button><span style="padding:0 4px;color:var(--text-secondary)">...</span>`;
    for (let i = start; i <= end; i++) {
        html += `<button class="${i === page ? 'active' : ''}" onclick="event.preventDefault();(${callback.name})(${i})">${i}</button>`;
    }
    if (end < totalPages) html += `<span style="padding:0 4px;color:var(--text-secondary)">...</span><button onclick="event.preventDefault();(${callback.name})(${totalPages})">${totalPages}</button>`;
    html += `<button ${page >= totalPages ? 'disabled' : ''} onclick="event.preventDefault();(${callback.name})(${page+1})">下一页</button>`;
    html += `<span style="font-size:12px;color:var(--text-secondary);margin-left:12px">共 ${total} 条</span>`;
    container.innerHTML = html;
}

// ── 搜索处理 ────────────────────────────────────────
document.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') {
        const active = document.querySelector('.page.active');
        if (active && active.id === 'page-patients') loadPatients(1);
        if (active && active.id === 'page-equipment') loadEquipment(1);
    }
});
