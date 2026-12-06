/* ── Placement Portal V2 – Vue 3 SPA ── */
const { createApp, ref, reactive, computed, onMounted } = Vue;
const { createRouter, createWebHashHistory, useRoute } = VueRouter;

/* ── API ── */
const API = axios.create({ baseURL: '/api' });
API.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = 'Bearer ' + t; return c; });
API.interceptors.response.use(r => r, e => { if (e.response && e.response.status === 401) { localStorage.clear(); location.hash = '#/login'; location.reload(); } return Promise.reject(e); });
function getUser() { try { return JSON.parse(localStorage.getItem('user')); } catch { return null; } }
function doLogout() { localStorage.clear(); location.hash = '#/login'; location.reload(); }

/* ── Shared Components ── */
const Badge = { props: ['s'], template: `<span class="badge" :class="'badge-'+s">{{s}}</span>` };
const adminMenu = [
  { to: '#/admin', icon: 'speedometer2', label: 'Dashboard' },
  { to: '#/admin/companies', icon: 'building', label: 'Companies' },
  { to: '#/admin/drives', icon: 'briefcase', label: 'Drives' },
  { to: '#/admin/students', icon: 'people', label: 'Students' },
  { to: '#/admin/applications', icon: 'file-earmark-text', label: 'Applications' },
  { to: '#/admin/email', icon: 'envelope', label: 'Email' },
  { to: '#/admin/search', icon: 'search', label: 'Search' }
];
const companyMenu = [
  { to: '#/company', icon: 'speedometer2', label: 'Dashboard' },
  { to: '#/company/drives', icon: 'briefcase', label: 'My Drives' },
  { to: '#/company/profile', icon: 'building', label: 'Profile' }
];
const studentMenu = [
  { to: '#/student', icon: 'speedometer2', label: 'Dashboard' },
  { to: '#/student/drives', icon: 'briefcase', label: 'Browse Drives' },
  { to: '#/student/applications', icon: 'file-earmark-text', label: 'My Applications' },
  { to: '#/student/profile', icon: 'person', label: 'Profile' }
];

const Sidebar = {
  props: ['items', 'title', 'icon'],
  template: `
  <div class="app-wrapper">
    <aside class="sidebar d-flex flex-column">
      <div class="sidebar-brand"><div class="brand-icon" style="width:28px;height:28px;background:var(--accent);border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:.85rem">{{icon}}</div>{{title}}</div>
      <ul class="sidebar-nav mb-4">
        <li v-for="m in items"><a :href="m.to" :class="{active:location.hash===m.to||location.hash.startsWith(m.to+'/')}"><i :class="'bi bi-'+m.icon"></i>{{m.label}}</a></li>
      </ul>
      <div class="mt-auto pb-4 px-3 w-100">
        <button @click="doLogout" class="btn btn-outline-danger w-100 d-flex align-items-center justify-content-center gap-2" style="border-radius:6px; font-weight:500;">
          <i class="bi bi-box-arrow-left"></i> Logout
        </button>
      </div>
    </aside>
    <main class="main-content"><slot></slot></main>
  </div>`,
  setup() { return { location, doLogout }; }
};

/* ═══════════════════════════════════════════
   LOGIN
   ═══════════════════════════════════════════ */
const LoginPage = {
  template: `
  <div class="auth-container">
    <div class="auth-card">
      <div class="text-center mb-4">
        <div style="width:48px;height:48px;background:var(--accent);border-radius:12px;display:inline-flex;align-items:center;justify-content:center;font-size:1.5rem;margin-bottom:12px">🎓</div>
        <h2>Welcome Back</h2>
        <p class="subtitle">Sign in to Placement Portal</p>
      </div>
      <div v-if="err" class="alert alert-danger">{{err}}</div>
      <form @submit.prevent="login">
        <div class="mb-3"><label class="form-label">Email</label><input v-model="email" type="email" class="form-control" placeholder="you@example.com" required></div>
        <div class="mb-3"><label class="form-label">Password</label><input v-model="pw" type="password" class="form-control" placeholder="••••••••" required></div>
        <button class="btn btn-primary w-100 mb-3" :disabled="busy"><span v-if="busy" class="spinner-border spinner-border-sm me-1"></span>Sign In</button>
      </form>
      <div class="text-center" style="font-size:.85rem;color:var(--text-secondary)">
        Don't have an account?<br>
        <a href="#/register/student" style="color:var(--accent)" class="me-3">Register as Student</a>
        <a href="#/register/company" style="color:var(--accent)">Register as Company</a>
      </div>
    </div>
  </div>`,
  setup() {
    const email = ref(''), pw = ref(''), err = ref(''), busy = ref(false);
    async function login() {
      err.value = ''; busy.value = true;
      try {
        const r = await API.post('/auth/login', { email: email.value, password: pw.value });
        localStorage.setItem('token', r.data.token);
        localStorage.setItem('user', JSON.stringify(r.data.user));
        localStorage.setItem('profile', JSON.stringify(r.data.profile));
        const role = r.data.user.role;
        location.hash = '#/' + (role === 'admin' ? 'admin' : role === 'company' ? 'company' : 'student');
        location.reload();
      } catch (e) { err.value = e.response?.data?.error || 'Login failed'; }
      busy.value = false;
    }
    return { email, pw, err, busy, login };
  }
};

/* ═══════════════════════════════════════════
   REGISTER – STUDENT
   ═══════════════════════════════════════════ */
const RegisterStudent = {
  template: `
  <div class="auth-container">
    <div class="auth-card" style="max-width:520px">
      <div class="text-center mb-4"><h2>Student Registration</h2><p class="subtitle">Create your student account</p></div>
      <div v-if="err" class="alert alert-danger">{{err}}</div>
      <div v-if="ok" class="alert alert-success">{{ok}} <a href="#/login" style="color:var(--success)">Sign in now →</a></div>
      <form @submit.prevent="reg" v-if="!ok">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Email</label><input v-model="f.email" type="email" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Password (min 4)</label><input v-model="f.password" type="password" class="form-control" minlength="4" required></div>
          <div class="col-md-6"><label class="form-label">Full Name</label><input v-model="f.name" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Roll Number</label><input v-model="f.roll_no" class="form-control" required></div>
          <div class="col-md-4"><label class="form-label">Branch</label>
            <select v-model="f.branch" class="form-select" required><option value="">Select</option><option v-for="b in br" :value="b">{{b}}</option></select>
          </div>
          <div class="col-md-4"><label class="form-label">CGPA</label><input v-model="f.cgpa" type="number" step="0.01" min="0" max="10" class="form-control"></div>
          <div class="col-md-4"><label class="form-label">Year</label><input v-model="f.year" type="number" min="1" max="5" class="form-control"></div>
          <div class="col-md-6"><label class="form-label">Phone</label><input v-model="f.phone" class="form-control"></div>
          <div class="col-md-6"><label class="form-label">Skills</label><input v-model="f.skills" class="form-control" placeholder="Python, Java, ML"></div>
        </div>
        <button class="btn btn-primary w-100 mt-3" :disabled="busy"><span v-if="busy" class="spinner-border spinner-border-sm me-1"></span>Register</button>
      </form>
      <p class="text-center mt-3 mb-0" style="font-size:.85rem;color:var(--text-secondary)">Already have an account? <a href="#/login" style="color:var(--accent)">Sign In</a> · <a href="#/register/company" style="color:var(--accent)">Register as Company</a></p>
    </div>
  </div>`,
  setup() {
    const br = ['CSE', 'ECE', 'EEE', 'ME', 'CE', 'IT', 'AI/ML', 'DS', 'Other'];
    const f = reactive({ email: '', password: '', name: '', roll_no: '', branch: '', cgpa: 0, year: 4, phone: '', skills: '' });
    const err = ref(''), ok = ref(''), busy = ref(false);
    async function reg() {
      err.value = ''; busy.value = true;
      try { await API.post('/auth/register', { ...f, role: 'student' }); ok.value = 'Student registered successfully!'; }
      catch (e) { err.value = e.response?.data?.error || 'Registration failed'; }
      busy.value = false;
    }
    return { f, br, err, ok, busy, reg };
  }
};

/* ═══════════════════════════════════════════
   REGISTER – COMPANY
   ═══════════════════════════════════════════ */
const RegisterCompany = {
  template: `
  <div class="auth-container">
    <div class="auth-card" style="max-width:520px">
      <div class="text-center mb-4"><h2>Company Registration</h2><p class="subtitle">Register your organization</p></div>
      <div v-if="err" class="alert alert-danger">{{err}}</div>
      <div v-if="ok" class="alert alert-success">{{ok}} <a href="#/login" style="color:var(--success)">Sign in now →</a></div>
      <form @submit.prevent="reg" v-if="!ok">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Email</label><input v-model="f.email" type="email" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Password (min 4)</label><input v-model="f.password" type="password" class="form-control" minlength="4" required></div>
          <div class="col-12"><label class="form-label">Company Name</label><input v-model="f.company_name" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Industry</label><input v-model="f.industry" class="form-control" placeholder="e.g. IT, Finance"></div>
          <div class="col-md-6"><label class="form-label">HR Contact Email</label><input v-model="f.hr_contact" class="form-control"></div>
          <div class="col-md-6"><label class="form-label">HR Phone</label><input v-model="f.hr_phone" class="form-control"></div>
          <div class="col-md-6"><label class="form-label">Website</label><input v-model="f.website" class="form-control" placeholder="https://"></div>
          <div class="col-12"><label class="form-label">Description</label><textarea v-model="f.description" class="form-control" rows="2"></textarea></div>
        </div>
        <button class="btn btn-primary w-100 mt-3" :disabled="busy"><span v-if="busy" class="spinner-border spinner-border-sm me-1"></span>Register</button>
      </form>
      <p class="text-center mt-3 mb-0" style="font-size:.85rem;color:var(--text-secondary)">Already have an account? <a href="#/login" style="color:var(--accent)">Sign In</a> · <a href="#/register/student" style="color:var(--accent)">Register as Student</a></p>
    </div>
  </div>`,
  setup() {
    const f = reactive({ email: '', password: '', company_name: '', industry: '', hr_contact: '', hr_phone: '', website: '', description: '' });
    const err = ref(''), ok = ref(''), busy = ref(false);
    async function reg() {
      err.value = ''; busy.value = true;
      try { await API.post('/auth/register', { ...f, role: 'company' }); ok.value = 'Company registered! Admin will review your application.'; }
      catch (e) { err.value = e.response?.data?.error || 'Registration failed'; }
      busy.value = false;
    }
    return { f, err, ok, busy, reg };
  }
};

/* ═══════════════════════════════════════════
   ADMIN PAGES
   ═══════════════════════════════════════════ */
const AdminDash = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Dashboard</h1><p>Overview of placement portal activity</p></div>
    <div class="row g-3 mb-4">
      <div class="col-md-3 col-6" v-for="s in cards"><div class="stat-card"><div class="stat-value">{{st[s.k]||0}}</div><div class="stat-label">{{s.l}}</div></div></div>
    </div>
    <div class="row g-3">
      <div class="col-md-6"><div class="card"><div class="card-header d-flex justify-content-between">Pending Companies <span class="badge bg-warning text-dark">{{pc.length}}</span></div><div class="card-body p-0">
        <div v-if="!pc.length" class="empty-state py-4"><i class="bi bi-check-circle"></i>All clear</div>
        <table v-else class="table mb-0"><tbody><tr v-for="c in pc"><td>{{c.name}}<br><small class="text-muted-custom">{{c.industry}}</small></td><td class="text-end"><button class="btn btn-sm btn-success me-1" @click="ac(c.id,'approve')">Approve</button><button class="btn btn-sm btn-danger" @click="ac(c.id,'reject')">Reject</button></td></tr></tbody></table>
      </div></div></div>
      <div class="col-md-6"><div class="card"><div class="card-header d-flex justify-content-between">Pending Drives <span class="badge bg-warning text-dark">{{pd.length}}</span></div><div class="card-body p-0">
        <div v-if="!pd.length" class="empty-state py-4"><i class="bi bi-check-circle"></i>All clear</div>
        <table v-else class="table mb-0"><tbody><tr v-for="d in pd"><td>{{d.title}}<br><small class="text-muted-custom">{{d.company_name}} · {{d.package_lpa}} LPA</small></td><td class="text-end"><button class="btn btn-sm btn-success me-1" @click="ad(d.id,'approve')">Approve</button><button class="btn btn-sm btn-danger" @click="ad(d.id,'reject')">Reject</button></td></tr></tbody></table>
      </div></div></div>
    </div>
  </Sidebar>`,
  setup() {
    const st = ref({}), pc = ref([]), pd = ref([]);
    const cards = [{ k: 'total_students', l: 'Students' }, { k: 'total_companies', l: 'Companies' }, { k: 'total_drives', l: 'Drives' }, { k: 'total_applications', l: 'Applications' }];
    async function load() {
      try { st.value = (await API.get('/admin/dashboard')).data } catch (e) { }
      try { pc.value = (await API.get('/admin/companies?status=pending')).data } catch (e) { }
      try { pd.value = (await API.get('/admin/drives?status=pending')).data } catch (e) { }
    }
    async function ac(id, a) { await API.put('/admin/companies/' + id + '/approve', { action: a }); load(); }
    async function ad(id, a) { await API.put('/admin/drives/' + id + '/approve', { action: a }); load(); }
    onMounted(load);
    return { adminMenu, st, pc, pd, cards, ac, ad };
  }
};

const AdminCompanies = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Companies</h1><p>Manage registered companies</p></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-building"></i>No companies registered yet</div>
      <table v-else class="table mb-0"><thead><tr><th>Company</th><th>Industry</th><th>HR Contact</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody><tr v-for="c in list"><td><strong>{{c.name}}</strong></td><td>{{c.industry}}</td><td>{{c.hr_contact}}</td>
      <td><Badge :s="c.is_blacklisted?'rejected':c.approval_status"/></td>
      <td><template v-if="c.approval_status==='pending'"><button class="btn btn-sm btn-success me-1" @click="ap(c.id,'approve')">✓</button><button class="btn btn-sm btn-danger me-1" @click="ap(c.id,'reject')">✗</button></template>
      <button class="btn btn-sm" :class="c.is_blacklisted?'btn-outline-secondary':'btn-warning'" @click="bl(c)">{{c.is_blacklisted?'Unblock':'Block'}}</button></td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]);
    async function load() { try { list.value = (await API.get('/admin/companies')).data } catch (e) { } }
    async function ap(id, a) { await API.put('/admin/companies/' + id + '/approve', { action: a }); load(); }
    async function bl(c) { await API.put('/admin/users/' + c.user_id + '/blacklist', { blacklisted: !c.is_blacklisted }); load(); }
    onMounted(load);
    return { adminMenu, list, ap, bl };
  }
};

const AdminDrives = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Placement Drives</h1><p>Manage all drives</p></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-briefcase"></i>No drives yet</div>
      <table v-else class="table mb-0"><thead><tr><th>Title</th><th>Company</th><th>Package</th><th>Deadline</th><th>Apps</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody><tr v-for="d in list"><td><strong>{{d.title}}</strong></td><td>{{d.company_name}}</td><td>₹{{d.package_lpa}} LPA</td><td>{{d.deadline?new Date(d.deadline).toLocaleDateString():'—'}}</td><td>{{d.application_count}}</td><td><Badge :s="d.status"/></td>
      <td><template v-if="d.status==='pending'"><button class="btn btn-sm btn-success me-1" @click="ap(d.id,'approve')">✓</button><button class="btn btn-sm btn-danger me-1" @click="ap(d.id,'reject')">✗</button></template>
      <button v-if="d.status==='approved'" class="btn btn-sm btn-outline-secondary" @click="ap(d.id,'close')">Close</button></td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]);
    async function load() { try { list.value = (await API.get('/admin/drives')).data } catch (e) { } }
    async function ap(id, a) { await API.put('/admin/drives/' + id + '/approve', { action: a }); load(); }
    onMounted(load);
    return { adminMenu, list, ap };
  }
};

const AdminStudents = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Students</h1><p>Manage registered students</p></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-people"></i>No students registered yet</div>
      <table v-else class="table mb-0"><thead><tr><th>Name</th><th>Roll</th><th>Branch</th><th>CGPA</th><th>Year</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody><tr v-for="s in list"><td><strong>{{s.name}}</strong></td><td>{{s.roll_no}}</td><td>{{s.branch}}</td><td>{{s.cgpa}}</td><td>{{s.year}}</td>
      <td><span class="badge" :class="s.is_blacklisted?'badge-rejected':'badge-approved'">{{s.is_blacklisted?'Blocked':'Active'}}</span></td>
      <td><button class="btn btn-sm" :class="s.is_blacklisted?'btn-outline-secondary':'btn-warning'" @click="bl(s)">{{s.is_blacklisted?'Unblock':'Block'}}</button></td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]);
    async function load() { try { list.value = (await API.get('/admin/students')).data } catch (e) { } }
    async function bl(s) { await API.put('/admin/users/' + s.user_id + '/blacklist', { blacklisted: !s.is_blacklisted }); load(); }
    onMounted(load);
    return { adminMenu, list, bl };
  }
};

const AdminApps = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>All Applications</h1><p>View all student applications</p></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-inbox"></i>No applications yet</div>
      <table v-else class="table mb-0"><thead><tr><th>Student</th><th>Roll</th><th>Company</th><th>Drive</th><th>Status</th><th>Date</th></tr></thead>
      <tbody><tr v-for="a in list"><td>{{a.student_name}}</td><td>{{a.student_roll}}</td><td>{{a.company_name}}</td><td>{{a.drive_title}}</td><td><Badge :s="a.status"/></td><td>{{new Date(a.applied_at).toLocaleDateString()}}</td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]);
    onMounted(async () => { try { list.value = (await API.get('/admin/applications')).data } catch (e) { } });
    return { adminMenu, list };
  }
};

const AdminEmail = {
  components: { Sidebar },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Email System</h1><p>Send emails to students and faculty</p></div>
    <div class="card">
      <div class="card-header d-flex justify-content-between align-items-center">
        <div><i class="bi bi-envelope me-2"></i><strong>Send Email</strong></div>
      </div>
      <div class="card-body">
        <div v-if="emailMsg" class="alert" :class="emailOk ? 'alert-success' : 'alert-danger'" style="margin-bottom: 1rem">{{emailMsg}}</div>
        
        <div class="mb-3">
          <label class="form-label">Recipient Email Address</label>
          <input v-model="testEmail" type="email" class="form-control" placeholder="Enter recipient email address" :disabled="emailBusy">
        </div>
        
        <div class="mb-3">
          <label class="form-label">Email Type</label>
          <div class="form-check">
            <input class="form-check-input" type="radio" v-model="emailType" value="default" id="defaultEmail">
            <label class="form-check-label" for="defaultEmail">Default (Placement Drive Deadline Warning)</label>
          </div>
          <div class="form-check">
            <input class="form-check-input" type="radio" v-model="emailType" value="custom" id="customEmail">
            <label class="form-check-label" for="customEmail">Custom Message</label>
          </div>
        </div>
        
        <div v-if="emailType === 'custom'" class="mb-3">
          <label class="form-label">Custom Message</label>
          <textarea v-model="customMessage" class="form-control" rows="6" placeholder="Enter your custom email message here..."></textarea>
        </div>
        
        <button class="btn btn-primary d-flex align-items-center gap-2" @click="sendEmail" :disabled="emailBusy || !testEmail || (emailType === 'custom' && !customMessage)">
          <span v-if="emailBusy" class="spinner-border spinner-border-sm"></span>
          <i v-else class="bi bi-send"></i>
          {{emailBusy ? 'Sending...' : 'Send Email'}}
        </button>
      </div>
    </div>
  </Sidebar>`,
  setup() {
    const testEmail = ref(''), emailMsg = ref(''), emailOk = ref(true), emailBusy = ref(false);
    const emailType = ref('default'), customMessage = ref('');
    
    async function sendEmail() {
      if (!testEmail.value) return;
      if (emailType.value === 'custom' && !customMessage.value) return;
      
      emailMsg.value = '';
      emailBusy.value = true;
      
      try {
        const payload = { email: testEmail.value };
        if (emailType.value === 'custom') {
          payload.custom_message = customMessage.value;
        }
        
        const r = await API.post('/admin/test-email', payload);
        emailMsg.value = '✓ Email sent successfully to ' + testEmail.value;
        emailOk.value = true;
      } catch (e) {
        emailMsg.value = '✗ Failed to send email: ' + (e.response?.data?.error || e.response?.data?.details || 'Unknown error');
        emailOk.value = false;
      }
      emailBusy.value = false;
    }
    
    return { adminMenu, testEmail, emailMsg, emailOk, emailBusy, emailType, customMessage, sendEmail };
  }
};

const AdminSearch = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="adminMenu" title="Admin" icon="⚙️">
    <div class="page-header"><h1>Search</h1><p>Search companies and students</p></div>
    <div class="search-bar mb-4"><i class="bi bi-search"></i><input v-model="q" @input="ds" class="form-control" placeholder="Search by name, roll, branch..."></div>
    <div class="row g-3" v-if="r">
      <div class="col-md-6"><div class="card"><div class="card-header">Companies ({{r.companies.length}})</div><div class="card-body p-0"><div v-if="!r.companies.length" class="empty-state py-3">No results</div><table v-else class="table mb-0"><tbody><tr v-for="c in r.companies"><td><strong>{{c.name}}</strong><br><small class="text-muted-custom">{{c.industry}}</small></td><td><Badge :s="c.approval_status"/></td></tr></tbody></table></div></div></div>
      <div class="col-md-6"><div class="card"><div class="card-header">Students ({{r.students.length}})</div><div class="card-body p-0"><div v-if="!r.students.length" class="empty-state py-3">No results</div><table v-else class="table mb-0"><tbody><tr v-for="s in r.students"><td><strong>{{s.name}}</strong> ({{s.roll_no}})<br><small class="text-muted-custom">{{s.branch}} · CGPA {{s.cgpa}}</small></td></tr></tbody></table></div></div></div>
    </div>
  </Sidebar>`,
  setup() {
    const q = ref(''), r = ref(null); let t;
    function ds() { clearTimeout(t); t = setTimeout(async () => { if (!q.value.trim()) { r.value = null; return; } try { r.value = (await API.get('/admin/search?q=' + encodeURIComponent(q.value))).data } catch (e) { } }, 300); }
    return { adminMenu, q, r, ds };
  }
};

/* ═══════════════════════════════════════════
   COMPANY PAGES
   ═══════════════════════════════════════════ */
const CompanyDash = {
  components: { Sidebar },
  template: `
  <Sidebar :items="companyMenu" title="Company" icon="🏢">
    <div class="page-header"><h1>Dashboard</h1><p>Your company overview</p></div>
    <div v-if="d.profile&&d.profile.approval_status==='pending'" class="alert alert-warning mb-4"><i class="bi bi-clock me-2"></i>Your company is pending admin approval. You cannot create drives until approved.</div>
    <div v-if="d.profile&&d.profile.approval_status==='rejected'" class="alert alert-danger mb-4"><i class="bi bi-x-circle me-2"></i>Your company registration was rejected.</div>
    <div v-if="d.profile&&d.profile.is_blacklisted" class="alert alert-danger mb-4"><i class="bi bi-exclamation-triangle me-2"></i>Your company has been blacklisted.</div>
    <div v-if="d.profile&&d.profile.approval_status==='approved'" class="alert alert-success mb-4"><i class="bi bi-check-circle me-2"></i>Your company is approved. You can create placement drives.</div>
    <div class="row g-3 mb-4">
      <div class="col-md-4"><div class="stat-card"><div class="stat-value">{{d.total_drives||0}}</div><div class="stat-label">Drives</div></div></div>
      <div class="col-md-4"><div class="stat-card"><div class="stat-value">{{d.total_applications||0}}</div><div class="stat-label">Applications</div></div></div>
      <div class="col-md-4"><div class="stat-card"><div class="stat-value">{{d.total_selected||0}}</div><div class="stat-label">Selected</div></div></div>
    </div>
  </Sidebar>`,
  setup() {
    const d = ref({});
    onMounted(async () => { try { d.value = (await API.get('/company/dashboard')).data } catch (e) { } });
    return { companyMenu, d };
  }
};

const CompanyDrives = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="companyMenu" title="Company" icon="🏢">
    <div class="page-header d-flex justify-content-between align-items-start"><div><h1>My Drives</h1><p>Create and manage placement drives</p></div><button class="btn btn-primary" @click="show=true"><i class="bi bi-plus-lg me-1"></i>New Drive</button></div>
    <div v-if="msg" class="alert" :class="msgOk?'alert-success':'alert-danger'">{{msg}}</div>
    <div v-if="show" class="card mb-4"><div class="card-header d-flex justify-content-between">Create Placement Drive<button class="btn btn-sm btn-outline-secondary" @click="show=false">✕</button></div><div class="card-body">
      <form @submit.prevent="create">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Job Title</label><input v-model="f.title" class="form-control" required></div>
          <div class="col-md-3"><label class="form-label">Job Type</label><select v-model="f.job_type" class="form-select"><option>Full-Time</option><option>Internship</option></select></div>
          <div class="col-md-3"><label class="form-label">Package (LPA)</label><input v-model="f.package_lpa" type="number" step="0.1" class="form-control"></div>
          <div class="col-12"><label class="form-label">Description</label><textarea v-model="f.description" class="form-control" rows="3"></textarea></div>
          <div class="col-md-4"><label class="form-label">Eligible Branches</label><input v-model="f.eligibility_branch" class="form-control" placeholder="All or CSE,ECE"></div>
          <div class="col-md-3"><label class="form-label">Min CGPA</label><input v-model="f.min_cgpa" type="number" step="0.1" class="form-control"></div>
          <div class="col-md-2"><label class="form-label">Year</label><input v-model="f.eligibility_year" type="number" class="form-control"></div>
          <div class="col-md-3"><label class="form-label">Location</label><input v-model="f.location" class="form-control"></div>
          <div class="col-md-4"><label class="form-label">Deadline</label><input v-model="f.deadline" type="datetime-local" class="form-control"></div>
        </div>
        <button type="submit" class="btn btn-primary mt-3">Create Drive</button>
      </form>
    </div></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-briefcase"></i>No drives yet. Click "New Drive" to create one.</div>
      <table v-else class="table mb-0"><thead><tr><th>Title</th><th>Type</th><th>Package</th><th>Apps</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody><tr v-for="d in list"><td><strong>{{d.title}}</strong></td><td>{{d.job_type}}</td><td>₹{{d.package_lpa}} LPA</td><td>{{d.application_count}}</td><td><Badge :s="d.status"/></td>
      <td><a :href="'#/company/drives/'+d.id+'/applications'" class="btn btn-sm btn-outline-primary">View Apps</a></td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]), show = ref(false), msg = ref(''), msgOk = ref(true);
    const f = reactive({ title: '', description: '', job_type: 'Full-Time', eligibility_branch: 'All', min_cgpa: 0, eligibility_year: 4, package_lpa: 0, location: '', deadline: '' });
    async function load() { try { list.value = (await API.get('/company/drives')).data } catch (e) { } }
    async function create() {
      try { await API.post('/company/drives', f); msg.value = 'Drive created (pending approval)'; msgOk.value = true; show.value = false; load(); Object.assign(f, { title: '', description: '', job_type: 'Full-Time', eligibility_branch: 'All', min_cgpa: 0, eligibility_year: 4, package_lpa: 0, location: '', deadline: '' }); }
      catch (e) { msg.value = e.response?.data?.error || 'Error creating drive'; msgOk.value = false; }
    }
    onMounted(load);
    return { companyMenu, list, show, f, msg, msgOk, create };
  }
};

const CompanyApps = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="companyMenu" title="Company" icon="🏢">
    <div class="page-header"><h1>Drive Applications</h1><p>Manage applicants</p></div>
    <div v-if="msg" class="alert alert-info">{{msg}}</div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-inbox"></i>No applications yet</div>
      <table v-else class="table mb-0"><thead><tr><th>Student</th><th>Roll No</th><th>Branch</th><th>CGPA</th><th>Status</th><th>Update</th></tr></thead>
      <tbody><tr v-for="a in list"><td><strong>{{a.student_name}}</strong></td><td>{{a.student_roll}}</td><td>{{a.student_branch}}</td><td>{{a.student_cgpa}}</td><td><Badge :s="a.status"/></td>
      <td><select class="form-select form-select-sm" style="width:auto" :value="a.status" @change="upd(a.id,$event.target.value)"><option value="applied">Applied</option><option value="shortlisted">Shortlisted</option><option value="selected">Selected</option><option value="rejected">Rejected</option></select></td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const route = useRoute();
    const list = ref([]), msg = ref('');
    async function load() { try { list.value = (await API.get('/company/drives/' + route.params.id + '/applications')).data } catch (e) { } }
    async function upd(aid, status) { try { await API.put('/company/applications/' + aid + '/status', { status }); msg.value = 'Status updated'; load(); } catch (e) { msg.value = e.response?.data?.error || 'Error'; } }
    onMounted(load);
    return { companyMenu, list, msg, upd };
  }
};

const CompanyProfile = {
  components: { Sidebar },
  template: `
  <Sidebar :items="companyMenu" title="Company" icon="🏢">
    <div class="page-header"><h1>Company Profile</h1><p>Update your information</p></div>
    <div v-if="msg" class="alert alert-success">{{msg}}</div>
    <div class="card"><div class="card-body">
      <form @submit.prevent="save">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Company Name</label><input v-model="f.name" class="form-control" required></div>
          <div class="col-md-6"><label class="form-label">Industry</label><input v-model="f.industry" class="form-control"></div>
          <div class="col-12"><label class="form-label">Description</label><textarea v-model="f.description" class="form-control" rows="3"></textarea></div>
          <div class="col-md-4"><label class="form-label">HR Contact</label><input v-model="f.hr_contact" class="form-control"></div>
          <div class="col-md-4"><label class="form-label">HR Phone</label><input v-model="f.hr_phone" class="form-control"></div>
          <div class="col-md-4"><label class="form-label">Website</label><input v-model="f.website" class="form-control"></div>
        </div>
        <button type="submit" class="btn btn-primary mt-3">Save Changes</button>
      </form>
    </div></div>
  </Sidebar>`,
  setup() {
    const f = reactive({}), msg = ref('');
    onMounted(async () => { try { Object.assign(f, (await API.get('/company/profile')).data) } catch (e) { } });
    async function save() { try { await API.put('/company/profile', f); msg.value = 'Profile updated!' } catch (e) { } }
    return { companyMenu, f, msg, save };
  }
};

/* ═══════════════════════════════════════════
   STUDENT PAGES
   ═══════════════════════════════════════════ */
const StudentDash = {
  components: { Sidebar },
  template: `
  <Sidebar :items="studentMenu" title="Student" icon="🎓">
    <div class="page-header"><h1>Dashboard</h1><p>Your placement overview</p></div>
    <div class="row g-3 mb-4">
      <div class="col-md-3 col-6"><div class="stat-card"><div class="stat-value">{{d.total_applications||0}}</div><div class="stat-label">Applied</div></div></div>
      <div class="col-md-3 col-6"><div class="stat-card"><div class="stat-value" style="color:var(--info)">{{d.shortlisted||0}}</div><div class="stat-label">Shortlisted</div></div></div>
      <div class="col-md-3 col-6"><div class="stat-card"><div class="stat-value" style="color:var(--success)">{{d.selected||0}}</div><div class="stat-label">Selected</div></div></div>
      <div class="col-md-3 col-6"><div class="stat-card"><div class="stat-value" style="color:var(--danger)">{{d.rejected||0}}</div><div class="stat-label">Rejected</div></div></div>
    </div>
    <div class="d-flex gap-2">
      <a href="#/student/drives" class="btn btn-primary"><i class="bi bi-search me-1"></i>Browse Drives</a>
      <button class="btn btn-outline-primary" @click="exp"><i class="bi bi-download me-1"></i>Export CSV</button>
    </div>
    <div v-if="em" class="alert alert-info mt-3">{{em}}</div>
  </Sidebar>`,
  setup() {
    const d = ref({}), em = ref('');
    onMounted(async () => { try { d.value = (await API.get('/student/dashboard')).data } catch (e) { } });
    async function exp() {
      try {
        const r = await API.post('/student/export');
        em.value = r.data.message;
        if (r.data.download_url) {
          const token = encodeURIComponent(localStorage.getItem('token') || '');
          const url = r.data.download_url + '?jwt=' + token;
          window.open(url, '_blank');
        }
      } catch (e) { em.value = 'Export failed'; }
    }
    return { studentMenu, d, em, exp };
  }
};

const StudentDrives = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="studentMenu" title="Student" icon="🎓">
    <div class="page-header"><h1>Placement Drives</h1><p>Browse and apply for approved drives</p></div>
    <div class="row g-3 mb-4">
      <div class="col-md-5"><div class="search-bar"><i class="bi bi-search"></i><input v-model="search" @input="load" class="form-control" placeholder="Search drives..."></div></div>
      <div class="col-md-3"><select v-model="branch" @change="load" class="form-select"><option value="">All Branches</option><option v-for="b in branches" :value="b">{{b}}</option></select></div>
      <div class="col-md-2"><input v-model="minPkg" @input="load" type="number" class="form-control" placeholder="Min LPA"></div>
    </div>
    <div v-if="msg" class="alert" :class="msgOk?'alert-success':'alert-danger'">{{msg}}</div>
    <div class="row g-3">
      <div class="col-md-6 col-lg-4" v-for="d in list">
        <div class="drive-card">
          <div class="d-flex justify-content-between"><span class="drive-company">{{d.company_name}}</span><span class="badge badge-approved">{{d.job_type}}</span></div>
          <div class="drive-title">{{d.title}}</div>
          <div class="drive-meta mb-2">{{d.location||'Remote'}} · ₹{{d.package_lpa}} LPA · CGPA ≥ {{d.min_cgpa}}</div>
          <p style="font-size:.82rem;color:var(--text-secondary);flex:1">{{(d.description||'').substring(0,100)}}</p>
          <div class="drive-footer d-flex justify-content-between align-items-center">
            <small class="text-muted-custom">Deadline: {{d.deadline?new Date(d.deadline).toLocaleDateString():'Open'}}</small>
            <button v-if="d.already_applied" class="btn btn-sm btn-outline-secondary" disabled>Applied ✓</button>
            <button v-else class="btn btn-sm btn-primary" @click="apply(d.id)">Apply Now</button>
          </div>
        </div>
      </div>
      <div v-if="!list.length" class="col-12"><div class="empty-state"><i class="bi bi-briefcase"></i>No drives available</div></div>
    </div>
  </Sidebar>`,
  setup() {
    const list = ref([]), search = ref(''), branch = ref(''), minPkg = ref(''), msg = ref(''), msgOk = ref(true);
    const branches = ['CSE', 'ECE', 'EEE', 'ME', 'CE', 'IT', 'AI/ML', 'DS'];
    async function load() {
      let p = new URLSearchParams();
      if (search.value) p.set('search', search.value);
      if (branch.value) p.set('branch', branch.value);
      if (minPkg.value) p.set('min_package', minPkg.value);
      try { list.value = (await API.get('/student/drives?' + p)).data } catch (e) { }
    }
    async function apply(id) { msg.value = ''; try { const r = await API.post('/student/apply/' + id); msg.value = r.data.message; msgOk.value = true; load(); } catch (e) { msg.value = e.response?.data?.error || 'Error'; msgOk.value = false; } }
    onMounted(load);
    return { studentMenu, list, search, branch, minPkg, branches, msg, msgOk, load, apply };
  }
};

const StudentApps = {
  components: { Sidebar, Badge },
  template: `
  <Sidebar :items="studentMenu" title="Student" icon="🎓">
    <div class="page-header"><h1>My Applications</h1><p>Track your placement applications</p></div>
    <div class="card"><div class="card-body p-0">
      <div v-if="!list.length" class="empty-state"><i class="bi bi-inbox"></i>No applications yet. <a href="#/student/drives" style="color:var(--accent)">Browse drives</a></div>
      <table v-else class="table mb-0"><thead><tr><th>Company</th><th>Drive</th><th>Applied</th><th>Status</th><th>Remarks</th></tr></thead>
      <tbody><tr v-for="a in list"><td>{{a.company_name}}</td><td><strong>{{a.drive_title}}</strong></td><td>{{new Date(a.applied_at).toLocaleDateString()}}</td><td><Badge :s="a.status"/></td><td>{{a.remarks||'—'}}</td></tr></tbody></table>
    </div></div>
  </Sidebar>`,
  setup() {
    const list = ref([]);
    onMounted(async () => { try { list.value = (await API.get('/student/applications')).data } catch (e) { } });
    return { studentMenu, list };
  }
};

const StudentProfile = {
  components: { Sidebar },
  template: `
  <Sidebar :items="studentMenu" title="Student" icon="🎓">
    <div class="page-header"><h1>My Profile</h1><p>Update your details</p></div>
    <div v-if="msg" class="alert alert-success">{{msg}}</div>
    <div class="card"><div class="card-body">
      <form @submit.prevent="save">
        <div class="row g-3">
          <div class="col-md-6"><label class="form-label">Full Name</label><input v-model="f.name" class="form-control" required></div>
          <div class="col-md-3"><label class="form-label">Branch</label><input v-model="f.branch" class="form-control"></div>
          <div class="col-md-3"><label class="form-label">CGPA</label><input v-model="f.cgpa" type="number" step="0.01" class="form-control"></div>
          <div class="col-md-3"><label class="form-label">Year</label><input v-model="f.year" type="number" class="form-control"></div>
          <div class="col-md-4"><label class="form-label">Phone</label><input v-model="f.phone" class="form-control"></div>
          <div class="col-md-5"><label class="form-label">Skills</label><input v-model="f.skills" class="form-control"></div>
        </div>
        <button type="submit" class="btn btn-primary mt-3">Save</button>
      </form>
    </div></div>
    <div class="card mt-3"><div class="card-header">Resume Upload</div><div class="card-body">
      <p v-if="f.resume_path" style="font-size:.85rem;color:var(--text-secondary)">Current: {{f.resume_path}}</p>
      <input type="file" class="form-control" @change="upload" accept=".pdf,.doc,.docx">
      <div v-if="umsg" class="mt-2 alert alert-info">{{umsg}}</div>
    </div></div>
  </Sidebar>`,
  setup() {
    const f = reactive({}), msg = ref(''), umsg = ref('');
    onMounted(async () => { try { Object.assign(f, (await API.get('/student/profile')).data) } catch (e) { } });
    async function save() { try { await API.put('/student/profile', f); msg.value = 'Profile updated!' } catch (e) { } }
    async function upload(e) { const file = e.target.files[0]; if (!file) return; const fd = new FormData(); fd.append('resume', file); try { const r = await API.post('/student/resume', fd, { headers: { 'Content-Type': 'multipart/form-data' } }); umsg.value = r.data.message; f.resume_path = r.data.filename; } catch (er) { umsg.value = 'Upload failed'; } }
    return { studentMenu, f, msg, umsg, save, upload };
  }
};

/* ═══════════════════════════════════════════
   ROUTER
   ═══════════════════════════════════════════ */
const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: LoginPage },
  { path: '/register/student', component: RegisterStudent },
  { path: '/register/company', component: RegisterCompany },
  { path: '/admin', component: AdminDash },
  { path: '/admin/companies', component: AdminCompanies },
  { path: '/admin/drives', component: AdminDrives },
  { path: '/admin/students', component: AdminStudents },
  { path: '/admin/applications', component: AdminApps },
  { path: '/admin/email', component: AdminEmail },
  { path: '/admin/search', component: AdminSearch },
  { path: '/company', component: CompanyDash },
  { path: '/company/drives', component: CompanyDrives },
  { path: '/company/drives/:id/applications', component: CompanyApps },
  { path: '/company/profile', component: CompanyProfile },
  { path: '/student', component: StudentDash },
  { path: '/student/drives', component: StudentDrives },
  { path: '/student/applications', component: StudentApps },
  { path: '/student/profile', component: StudentProfile },
];

const router = createRouter({ history: createWebHashHistory(), routes });

router.beforeEach((to, from, next) => {
  const pub = ['/login', '/register/student', '/register/company'];
  const user = getUser();
  if (!pub.includes(to.path) && !user) return next('/login');
  if (user && pub.includes(to.path)) {
    return next(user.role === 'admin' ? '/admin' : user.role === 'company' ? '/company' : '/student');
  }
  if (user && to.path.startsWith('/admin') && user.role !== 'admin') return next('/' + user.role);
  if (user && to.path.startsWith('/company') && user.role !== 'company') return next('/' + user.role);
  if (user && to.path.startsWith('/student') && user.role !== 'student') return next('/' + user.role);
  next();
});

const app = createApp({ template: '<router-view/>' });
app.use(router);
app.mount('#app');
