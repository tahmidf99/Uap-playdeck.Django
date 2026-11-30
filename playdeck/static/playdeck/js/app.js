// Static image & endpoint config injected by Django template
const CFG = window.PLAYDECK_CONFIG || {};
const IMG = CFG.images || {
  yard: '/static/playdeck/img/yard.jpg',
  basket: '/static/playdeck/img/basket.jpg',
  badm: '/static/playdeck/img/badm.jpg',
  tt: '/static/playdeck/img/tt.jpg',
  carrom: '/static/playdeck/img/carrom.jpg',
  chess: '/static/playdeck/img/chess.jpg',
  ps5: '/static/playdeck/img/ps5.jpg',
  logo: '/static/playdeck/img/logo.png'
};
const API = CFG.urls || {
  bootstrap: '/api/bootstrap/',
  signup: '/api/auth/signup/',
  login: '/api/auth/login/',
  logout: '/api/auth/logout/',
  book: '/api/bookings/create/',
  cancel: '/api/bookings/cancel/',
  adminData: '/api/admin/data/',
  adminCsv: '/api/admin/export.csv'
};

document.querySelectorAll('[data-img]').forEach(i => {
  if (IMG[i.dataset.img]) i.src = IMG[i.dataset.img];
});

// ---------- Config ----------
const CLOSED_DAYS = [5, 6];               // 0=Sun … 5=Fri, 6=Sat
const HOURS = [9, 10, 11, 12, 13, 14, 15, 16];  // last slot ends at 5 pm
const MAX_PER_DAY = 2;
const REG_RE = /^\d{8}$/;
const DEPTS = ['CSE', 'EEE', 'Civil', 'Architecture', 'BBA', 'English', 'Law', 'Pharmacy', 'Other'];
const RES = [
  {
    id: 'court', zone: 'yard', name: 'Multi-sport court',
    sports: ['Futsal', 'Basketball', 'Badminton'],
    note: 'One court shared by all three sports. Booking one blocks the others.',
    wide: 1,
    imgs: { Futsal: ['yard', 'center'], Basketball: ['basket', 'center'], Badminton: ['badm', 'center'] }
  },
  { id: 'tt', zone: 'indoor', name: 'Table tennis', note: 'Rackets and balls at the desk.', img: 'tt' },
  { id: 'carrom', zone: 'indoor', name: 'Carrom', note: 'Board and strikers provided.', img: 'carrom' },
  { id: 'chess', zone: 'indoor', name: 'Chess', note: 'Boards and clocks provided.', img: 'chess', pos: '50% 82%' },
  { id: 'ludo', zone: 'indoor', name: 'Ludo', note: 'Up to 4 players.' },
  { id: 'ps5', zone: 'indoor', name: 'PS5', note: 'Controllers at the desk. Up to 4 players.', img: 'ps5' }
];

// ---------- CSRF & HTTP Helpers ----------
function getCookie(name) {
  const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
  return m ? decodeURIComponent(m.pop()) : '';
}

async function apiGet(url) {
  const res = await fetch(url, { credentials: 'same-origin' });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Request failed.');
  return data;
}

async function apiPost(url, payload) {
  const res = await fetch(url, {
    method: 'POST',
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify(payload || {})
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Request failed.');
  return data;
}

// ---------- State ----------
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
let zone = 'yard', date = null, sel = { res: null, hs: [] }, sport = 'Futsal';
let takenSlots = [];
let myBookings = [];
let adminBookings = [];
let adminStudents = [];
let currentUser = null;
let acctMode = 'login', acctMsg = '', adminTab = 'bookings', pending = null;

const ymd = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const fmt = h => (h % 12 || 12) + (h < 12 ? ' am' : ' pm'), rng = h => fmt(h) + ' – ' + fmt(h + 1);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const taken = (r, d, h) => takenSlots.some(b => b.res === r && b.date === d && b.h === h);
const past = (d, h) => d === ymd(new Date()) && h <= new Date().getHours();

// ---------- Dates (Sunday to Thursday only) ----------
const days = [];
for (let i = 0; days.length < 7; i++) {
  const d = new Date();
  d.setDate(d.getDate() + i);
  if (!CLOSED_DAYS.includes(d.getDay())) days.push(d);
}
date = ymd(days[0]);

function renderDates() {
  $('#dates').innerHTML = days.map(d => `<button data-d="${ymd(d)}" aria-pressed="${ymd(d) === date}">${ymd(d) === ymd(new Date()) ? 'Today' : d.toLocaleDateString('en', { weekday: 'short' })}<b>${d.getDate()}</b>${d.toLocaleDateString('en', { month: 'short' })}</button>`).join('');
}

// ---------- Cards ----------
function renderGrid() {
  $('#grid').innerHTML = RES.filter(r => r.zone === zone).map(r => {
    const chips = r.sports ? `<div class="chips" role="group" aria-label="Sport">${r.sports.map(s => `<button data-sport="${s}" aria-pressed="${s === sport}">${s}</button>`).join('')}</div>` : '';
    const slots = HOURS.map(h => {
      const p = past(date, h), off = p || taken(r.id, date, h), on = sel.res === r.id && sel.hs.includes(h);
      return `<button class="slot" data-r="${r.id}" data-h="${h}" aria-pressed="${on}" ${off ? 'disabled' : ''}>${rng(h)}<em>${off ? (p ? 'passed' : 'booked') : 'free'}</em></button>`;
    }).join('');
    const [k, pos] = r.imgs ? r.imgs[sport] : [r.img, r.pos || 'center'];
    const media = k ? `<img src="${IMG[k]}" alt="${r.sports ? sport : r.name} at UAP" style="object-position:${pos}">` : `<div class="ludo" aria-hidden="true"><i></i><i></i><i></i><i></i></div>`;
    return `<article class="card${r.wide ? ' wide' : ''}"><div class="media">${media}</div><div class="body"><h3>${r.name}</h3><small>${r.note}</small>${chips}<div class="slots">${slots}</div></div></article>`;
  }).join('');
  renderBar();
}

function renderBar() {
  const r = RES.find(x => x.id === sel.res);
  if (!r || !sel.hs.length) { $('#bar').classList.remove('on'); return; }
  const hs = [...sel.hs].sort((a, b) => a - b);
  $('#barTxt').innerHTML = `<b>${r.sports ? sport : r.name}</b> · ${fmt(hs[0])} – ${fmt(hs[hs.length - 1] + 1)}`;
  $('#bar').classList.add('on');
}

// ---------- Sync with Django Backend ----------
async function syncState() {
  try {
    const data = await apiGet(API.bootstrap);
    currentUser = data.user || null;
    takenSlots = data.taken || [];
    myBookings = data.myBookings || [];
    if (currentUser && currentUser.admin) {
      const adm = await apiGet(API.adminData);
      adminBookings = adm.bookings || [];
      adminStudents = adm.students || [];
    } else {
      adminBookings = [];
      adminStudents = [];
    }
    refresh();
  } catch (err) {
    console.error('Failed to sync PlayDeck state:', err);
  }
}

// ---------- Events ----------
document.addEventListener('click', e => {
  const t = e.target.closest('button');
  if (!t) return;
  if (t.dataset.zone) {
    zone = t.dataset.zone;
    sel = { res: null, hs: [] };
    $$('.zones button').forEach(b => b.setAttribute('aria-pressed', b === t));
    renderGrid();
  } else if (t.dataset.d) {
    date = t.dataset.d;
    sel = { res: null, hs: [] };
    renderDates();
    renderGrid();
  } else if (t.dataset.sport) {
    sport = t.dataset.sport;
    renderGrid();
  } else if (t.classList.contains('slot')) {
    const h = +t.dataset.h, r = t.dataset.r;
    if (sel.res !== r) sel = { res: r, hs: [h] };
    else if (sel.hs.includes(h)) sel.hs = sel.hs.filter(x => x !== h);
    else {
      const n = [...sel.hs, h].sort((a, b) => a - b);
      sel.hs = (n.length <= MAX_PER_DAY && n[n.length - 1] - n[0] === n.length - 1) ? n : [h];
    }
    renderGrid();
  } else if (t.id === 'go') {
    if (!me()) openAcct('login', 'Log in to book this slot.');
    else if (me().admin) openAcct('bookings');
    else openForm();
  } else if (t.dataset.cancel) {
    cancelBk(t.dataset.cancel);
  }
});

document.addEventListener('input', e => {
  if (e.target.id === 'rg') e.target.value = e.target.value.replace(/\D/g, '').slice(0, 8);
});

// ---------- Accounts ----------
const me = () => currentUser;
const key = b => b.date + String(b.h).padStart(2, '0');
const nowKey = () => ymd(new Date()) + String(new Date().getHours()).padStart(2, '0');
const live = b => b.status !== 'cancelled', upcoming = b => live(b) && key(b) >= nowKey();
const where = b => (RES.find(r => r.id === b.res) || {}).zone === 'indoor' ? 'Indoor games room' : 'Front yard';
const stat = b => !live(b) ? `Cancelled${b.cancelledBy === 'admin' ? ' by admin' : ''}` : upcoming(b) ? 'Booked' : 'Done';
const badge = b => `<span class="badge${upcoming(b) ? '' : ' x'}">${stat(b)}</span>`;
const $d = (iso) => iso ? new Date(iso).toLocaleString('en', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '';

function refresh() {
  $('#acctBtn').textContent = me() && me().admin ? 'Admin' : 'My bookings';
  renderGrid();
  if (!$('#acct').hidden) renderAcct();
  if ($('#adm').open) admBody();
}

function openAcct(mode, msg) {
  acctMode = mode;
  acctMsg = msg || '';
  $('#acct').hidden = false;
  $('#acctBtn').setAttribute('aria-expanded', 'true');
  renderAcct();
}

function closeAcct() {
  $('#acct').hidden = true;
  $('#acctBtn').setAttribute('aria-expanded', 'false');
}

function bkRow(b) {
  return `<div class="bk"><span><b>${esc(b.sport)}</b> · ${where(b)}<br>${b.date} · ${rng(b.h)}<small>${b.code} ${badge(b)}</small></span>${upcoming(b) ? `<button data-cancel="${b.id}">Cancel</button>` : ''}</div>`;
}

function renderAcct() {
  const u = me(), el = $('#acct'), m = acctMsg ? `<p class="sub" style="margin:6px 0 0">${esc(acctMsg)}</p>` : '';
  if (!u && acctMode === 'signup') {
    el.innerHTML = `<h3>Create account</h3>${m}<form id="fSignup" novalidate>
    <label for="rn">Full name</label><input id="rn" autocomplete="name">
    <label for="rg">Registration no. (8 digits)</label><input id="rg" inputmode="numeric" maxlength="8" placeholder="e.g. 22101045">
    <div class="row"><div><label for="rd">Department</label><select id="rd">${DEPTS.map(d => `<option>${d}</option>`).join('')}</select></div><div><label for="rp">Mobile</label><input id="rp" inputmode="tel" placeholder="01XXXXXXXXX"></div></div>
    <div class="row"><div><label for="rw">Password</label><input id="rw" type="password" autocomplete="new-password"></div><div><label for="rw2">Confirm</label><input id="rw2" type="password" autocomplete="new-password"></div></div>
    <div class="err" id="aerr" role="alert"></div><button class="btn" type="submit">Create account</button>
    <p class="sub" style="margin-top:12px">Have an account? <button type="button" class="link" data-act="login">Log in</button></p></form>`;
  } else if (!u) {
    el.innerHTML = `<h3>Log in</h3>${m || '<p class="sub" style="margin:6px 0 0">See and manage your bookings.</p>'}<form id="fLogin" novalidate>
    <label for="lid">Registration no.</label><input id="lid" inputmode="text" autocomplete="username" placeholder="8-digit registration no.">
    <label for="lpw">Password</label><input id="lpw" type="password" autocomplete="current-password">
    <div class="err" id="aerr" role="alert"></div><button class="btn" type="submit">Log in</button>
    <p class="sub" style="margin-top:12px">New here? <button type="button" class="link" data-act="signup">Create new account</button></p></form>`;
  } else if (u.admin) {
    el.innerHTML = `<div class="who"><h3>Admin</h3><button class="link" data-act="logout">Log out</button></div><p class="sub">${adminBookings.filter(live).length} active bookings · ${adminStudents.length} students</p><p style="margin-top:14px"><button class="btn" data-act="adm">Open admin panel</button></p>`;
  } else {
    const up = myBookings.filter(upcoming).sort((a, b) => key(a) < key(b) ? -1 : 1);
    const old = myBookings.filter(b => !upcoming(b)).sort((a, b) => key(a) < key(b) ? 1 : -1);
    el.innerHTML = `<div class="who"><div><h3>${esc(u.name)}</h3><p class="sub" style="margin:2px 0 0">${u.reg} · ${esc(u.dept)} · ${esc(u.phone)}</p></div><button class="link" data-act="logout">Log out</button></div>
    <div class="grp">Upcoming (${up.length})</div>${up.map(b => bkRow(b)).join('') || '<p class="sub">Nothing booked. Pick a slot to get started.</p>'}
    <div class="grp">Previous bookings (${old.length})</div>${old.map(b => bkRow(b)).join('') || '<p class="sub">No past bookings yet.</p>'}`;
  }
}

async function cancelBk(bookingId) {
  const by = me() && me().admin ? 'admin' : 'student';
  if (!confirm(by === 'admin' ? 'Cancel this booking for the student?' : 'Cancel this booking?')) return;
  try {
    await apiPost(API.cancel, { id: Number(bookingId) });
    await syncState();
  } catch (err) {
    alert(err.message);
  }
}

document.addEventListener('submit', async e => {
  e.preventDefault();
  const id = e.target.id, v = x => $('#' + x).value.trim(), err = m => { $('#aerr').textContent = m; };
  if (id === 'fSignup') {
    const name = v('rn'), reg = v('rg'), ph = v('rp'), pw = $('#rw').value, pw2 = $('#rw2').value;
    if (name.length < 3) return err('Enter your full name.');
    if (!REG_RE.test(reg)) return err('Registration number must be exactly 8 digits.');
    if (!/^01[3-9]\d{8}$/.test(ph)) return err('Enter an 11-digit mobile number starting with 01.');
    if (pw.length < 6) return err('Password needs at least 6 characters.');
    if (pw !== pw2) return err('Passwords do not match.');
    try {
      await apiPost(API.signup, { name, reg, dept: v('rd'), phone: ph, password: pw, password2: pw2 });
      await syncState();
      afterLogin();
    } catch (ex) {
      err(ex.message);
    }
  } else if (id === 'fLogin') {
    const identifier = v('lid'), password = $('#lpw').value;
    if (!identifier || !password) return err('Enter your registration number and password.');
    try {
      await apiPost(API.login, { identifier, password });
      await syncState();
      afterLogin();
    } catch (ex) {
      err(ex.message);
    }
  } else if (id === 'f' && pending) {
    await submitBooking(pending.r, pending.hs);
  }
});

function afterLogin() {
  acctMsg = '';
  if (sel.res && me() && !me().admin) {
    closeAcct();
    refresh();
    openForm();
  } else {
    refresh();
  }
}

document.addEventListener('click', async e => {
  const a = e.target.closest('[data-act]'), t = e.target.closest('button');
  if (t && t.id === 'acctBtn') {
    $('#acct').hidden ? openAcct(me() ? 'bookings' : 'login') : closeAcct();
    return;
  }
  if (!a) {
    if (!e.composedPath().some(n => n.id === 'acct' || n.id === 'go')) closeAcct();
    return;
  }
  const act = a.dataset.act;
  if (act === 'login' || act === 'signup') {
    acctMode = act;
    acctMsg = '';
    renderAcct();
  } else if (act === 'logout') {
    await apiPost(API.logout, {}).catch(() => {});
    currentUser = null;
    myBookings = [];
    adminBookings = [];
    adminStudents = [];
    acctMode = 'login';
    acctMsg = '';
    sel = { res: null, hs: [] };
    if ($('#adm').open) $('#adm').close();
    await syncState();
  } else if (act === 'adm') {
    closeAcct();
    await syncState();
    openAdm();
  } else if (act === 'tab') {
    adminTab = a.dataset.tab;
    openAdm();
  } else if (act === 'csv') {
    csv();
  } else if (act === 'admx') {
    $('#adm').close();
  }
});

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeAcct();
});

// ---------- Booking form ----------
function openForm() {
  const u = me(), r = RES.find(x => x.id === sel.res), hs = [...sel.hs].sort((a, b) => a - b);
  pending = { r, hs };
  $('#dlg').innerHTML = `<form id="f" novalidate>
  <h3>Confirm your booking</h3>
  <p class="sub">${r.sports ? sport : r.name} · ${new Date(date + 'T00:00').toLocaleDateString('en', { weekday: 'long', day: 'numeric', month: 'short' })} · ${fmt(hs[0])} – ${fmt(hs[hs.length - 1] + 1)}</p>
  <div class="bk"><span><b>${esc(u.name)}</b><small>${u.reg} · ${esc(u.dept)} · ${esc(u.phone)}</small></span></div>
  <label style="display:flex;gap:8px;align-items:flex-start;font-weight:600;margin-top:16px"><input type="checkbox" id="ck" style="width:20px;margin-top:3px"> I will carry my UAP ID card to the venue.</label>
  <div class="err" id="err" role="alert"></div>
  <div style="display:flex;gap:10px;margin-top:8px"><button class="btn" type="submit">Confirm booking</button><button class="btn alt" type="button" id="x">Cancel</button></div></form>`;
  $('#dlg').showModal();
  $('#x').onclick = () => $('#dlg').close();
}

async function submitBooking(r, hs) {
  const u = me(), err = m => { $('#err').textContent = m; };
  if (!u || u.admin) return err('Log in with a student account to book.');
  if (!$('#ck').checked) return err('Tick the box to confirm you will carry your ID card.');
  try {
    const res = await apiPost(API.book, {
      res: r.id,
      sport: r.sports ? sport : r.name,
      date,
      hs,
      idConfirmed: true
    });
    sel = { res: null, hs: [] };
    await syncState();
    $('#dlg').innerHTML = `<div class="ticket"><h3>You’re booked, ${esc(u.name.split(' ')[0])}.</h3>
    <div class="code">${esc(res.code)}</div><p>${esc(r.sports ? sport : r.name)} · ${date} · ${fmt(hs[0])} – ${fmt(hs[hs.length - 1] + 1)}</p>
    <p class="sub" style="margin:8px 0 16px">Show this code and your ID card at the venue. Find it under My bookings.</p><button class="btn" onclick="dlg.close()">Done</button></div>`;
  } catch (ex) {
    err(ex.message);
    await syncState();
  }
}

// ---------- Admin panel ----------
function openAdm() {
  if (!me() || !me().admin) return;
  $('#adm').innerHTML = `<div class="who"><h3>Admin panel</h3><button class="btn alt sm" data-act="admx">Close</button></div><p class="sub" id="admSum"></p>
  <div class="tabs"><button data-act="tab" data-tab="bookings" aria-pressed="${adminTab === 'bookings'}">Bookings</button><button data-act="tab" data-tab="students" aria-pressed="${adminTab === 'students'}">Students</button></div>
  ${adminTab === 'bookings' ? `<div class="filters"><input id="aq" placeholder="Search name, reg no. or code" aria-label="Search"><input id="ad" type="date" aria-label="Date"><select id="as" aria-label="Status"><option value="">All statuses</option><option value="booked">Booked</option><option value="done">Done</option><option value="cancelled">Cancelled</option></select><button class="btn alt sm" data-act="csv">Download CSV</button></div>` : ''}
  <div class="tw" id="admBody"></div>`;
  if (!$('#adm').open) $('#adm').showModal();
  admBody();
}

const admRows = () => {
  const q = ($('#aq') ? $('#aq').value : '').toLowerCase(), d = $('#ad') ? $('#ad').value : '', s = $('#as') ? $('#as').value : '';
  return adminBookings.filter(b => (!q || (b.name + b.sid + b.code).toLowerCase().includes(q)) && (!d || b.date === d) && (!s || stat(b).toLowerCase().startsWith(s))).sort((a, b) => key(a) < key(b) ? 1 : -1);
};

function admBody() {
  $('#admSum').textContent = `${adminBookings.filter(live).length} active bookings · ${adminBookings.length} in total · ${adminStudents.length} students`;
  if (adminTab === 'students') {
    $('#admBody').innerHTML = `<table><tr><th>Name</th><th>Reg. no.</th><th>Department</th><th>Mobile</th><th>Joined</th><th>Bookings</th></tr>${adminStudents.map(u => `<tr><td>${esc(u.name)}</td><td>${u.reg}</td><td>${esc(u.dept)}</td><td>${esc(u.phone)}</td><td>${$d(u.joined)}</td><td>${u.activeBookings}</td></tr>`).join('') || '<tr><td colspan="6">No students have signed up yet.</td></tr>'}</table>`;
    return;
  }
  const rows = admRows();
  $('#admBody').innerHTML = `<table><tr><th>Code</th><th>Name</th><th>Reg. no.</th><th>Dept</th><th>Mobile</th><th>Field</th><th>Date</th><th>Time</th><th>Booked on</th><th>Status</th><th></th></tr>${rows.map(b => `<tr><td>${b.code}</td><td>${esc(b.name)}</td><td>${b.sid}</td><td>${esc(b.dept)}</td><td>${esc(b.phone)}</td><td>${esc(b.sport)} (${where(b)})</td><td>${b.date}</td><td>${rng(b.h)}</td><td>${$d(b.createdAt)}</td><td>${badge(b)}</td><td>${live(b) ? `<button class="btn alt sm" data-cancel="${b.id}">Cancel</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="11">No bookings match.</td></tr>'}</table>`;
}

document.addEventListener('input', e => {
  if (['aq', 'ad', 'as'].includes(e.target.id)) admBody();
});

function csv() {
  const params = new URLSearchParams();
  if ($('#aq') && $('#aq').value.trim()) params.set('q', $('#aq').value.trim());
  if ($('#ad') && $('#ad').value) params.set('date', $('#ad').value);
  if ($('#as') && $('#as').value) params.set('status', $('#as').value);
  const qs = params.toString();
  window.location.href = API.adminCsv + (qs ? '?' + qs : '');
}

renderDates();
renderGrid();
syncState();
