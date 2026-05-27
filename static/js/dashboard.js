const dayCountRadios = document.querySelectorAll('input[name="workingDayCount"]');
const periodCountInput = document.getElementById('periodCount');
const periodTimingContainer = document.getElementById('periodTimingContainer');
const enableLunchSwitch = document.getElementById('enableLunch');
const lunchFields = document.getElementById('lunchFields');
const lunchStart = document.getElementById('lunchStart');
const lunchEnd = document.getElementById('lunchEnd');
const addBreakBtn = document.getElementById('addBreakBtn');
const breakContainer = document.getElementById('breakContainer');
const addClassBtn = document.getElementById('addClassBtn');
const classContainer = document.getElementById('classContainer');
const addSubjectBtn = document.getElementById('addSubjectBtn');
const subjectArea = document.getElementById('subjectArea');
const payloadInput = document.getElementById('payload');
const dashboardForm = document.getElementById('dashboardForm');

let breaks = [];
let classes = [];
let subjects = [];

const defaultDays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];

function getSelectedDays() {
  const selected = document.querySelector('input[name="workingDayCount"]:checked');
  return selected ? parseInt(selected.value, 10) : 5;
}

function createPeriodRows(count, existing = []) {
  periodTimingContainer.innerHTML = '';
  for (let i = 1; i <= count; i += 1) {
    const row = document.createElement('div');
    row.classList.add('row', 'g-2', 'align-items-end', 'period-row', 'mb-3', 'p-3');
    row.innerHTML = `
      <div class="col-md-3">
        <label class="form-label">Period ${i}</label>
        <input type="text" class="form-control period-name" value="${existing[i - 1]?.name || 'Period ' + i}" placeholder="Period ${i}">
      </div>
      <div class="col-md-3">
        <label class="form-label">Start</label>
        <input type="time" class="form-control period-start" value="${existing[i - 1]?.start || ''}">
      </div>
      <div class="col-md-3">
        <label class="form-label">End</label>
        <input type="time" class="form-control period-end" value="${existing[i - 1]?.end || ''}">
      </div>
      <div class="col-md-3 text-end">
        <button type="button" class="btn btn-outline-danger btn-sm remove-period-btn">Remove</button>
      </div>
    `;
    periodTimingContainer.appendChild(row);
  }
  updateRemoveButtons();
}

function updateRemoveButtons() {
  document.querySelectorAll('.remove-period-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const row = btn.closest('.period-row');
      if (row) row.remove();
    });
  });
}

function renderBreaks(existing = []) {
  breakContainer.innerHTML = '';
  existing.forEach((item) => addBreakRow(item));
}

function addBreakRow(data = {}) {
  const idx = breakContainer.children.length + 1;
  const card = document.createElement('div');
  card.classList.add('break-card', 'p-3', 'mb-3');
  card.innerHTML = `
    <div class="row g-2 align-items-end">
      <div class="col-md-4">
        <label class="form-label">Break Name</label>
        <input type="text" class="form-control break-name" placeholder="Tea Break" value="${data.name || ''}">
      </div>
      <div class="col-md-3">
        <label class="form-label">Start Time</label>
        <input type="time" class="form-control break-start" value="${data.start || ''}">
      </div>
      <div class="col-md-3">
        <label class="form-label">End Time</label>
        <input type="time" class="form-control break-end" value="${data.end || ''}">
      </div>
      <div class="col-md-2 text-end">
        <button type="button" class="btn btn-outline-danger btn-sm remove-break-btn">Remove</button>
      </div>
    </div>
  `;
  breakContainer.appendChild(card);
  card.querySelector('.remove-break-btn').addEventListener('click', () => card.remove());
}

function renderClasses(existing = []) {
  classContainer.innerHTML = '';
  existing.forEach((item) => addClassRow(item));
}

function addClassRow(data = {}) {
  const card = document.createElement('div');
  card.classList.add('class-card', 'p-3', 'mb-3');
  card.innerHTML = `
    <div class="row g-2 align-items-end">
      <div class="col-md-5">
        <label class="form-label">Class Name</label>
        <input type="text" class="form-control class-name" placeholder="CSE-A" value="${data.name || ''}">
      </div>
      <div class="col-md-4">
        <label class="form-label">Strength</label>
        <input type="number" class="form-control class-strength" min="1" value="${data.strength || ''}" placeholder="60">
      </div>
      <div class="col-md-3 text-end">
        <button type="button" class="btn btn-outline-danger btn-sm remove-class-btn">Remove</button>
      </div>
    </div>
  `;
  classContainer.appendChild(card);
  card.querySelector('.remove-class-btn').addEventListener('click', () => card.remove());
}

function renderSubjects(existing = {}) {
  subjectArea.innerHTML = '';
  Object.keys(existing).forEach((className) => {
    const subjectsForClass = existing[className];
    subjectsForClass.forEach((subjectData) => addSubjectCard(subjectData, className));
  });
}

function createClassSelect(name) {
  const select = document.createElement('select');
  select.className = 'form-select subject-class';
  select.innerHTML = `<option value="">Select class</option>`;
  document.querySelectorAll('.class-name').forEach((input) => {
    if (input.value.trim()) {
      select.innerHTML += `<option value="${input.value.trim()}" ${name === input.value.trim() ? 'selected' : ''}>${input.value.trim()}</option>`;
    }
  });
  return select;
}

function addSubjectCard(data = {}, className = '') {
  const card = document.createElement('div');
  card.classList.add('subject-card');
  card.innerHTML = `
    <div class="row g-2 align-items-end">
      <div class="col-md-4">
        <label class="form-label">Class</label>
        <div class="subject-class-wrapper"></div>
      </div>
      <div class="col-md-4">
        <label class="form-label">Subject Name</label>
        <input type="text" class="form-control subject-name" value="${data.name || ''}" placeholder="Python">
      </div>
      <div class="col-md-3">
        <label class="form-label">Weekly Hours</label>
        <input type="number" class="form-control subject-hours" min="1" value="${data.weekly_hours || ''}" placeholder="4">
      </div>
      <div class="col-md-1 text-end">
        <button type="button" class="btn btn-outline-danger btn-sm remove-subject-btn">Remove</button>
      </div>
    </div>
    <div class="row g-2 mt-3">
      <div class="col-md-3">
        <label class="form-label">Subject Type</label>
        <select class="form-select subject-type">
          <option value="theory" ${data.type !== 'lab' ? 'selected' : ''}>Theory</option>
          <option value="lab" ${data.type === 'lab' ? 'selected' : ''}>Lab</option>
        </select>
      </div>
      <div class="col-md-3 faculty1-name-field">
        <label class="form-label">Teacher Name</label>
        <input type="text" class="form-control faculty1-name" value="${data.faculty_name || data.faculty1_name || ''}" placeholder="Ravi Kumar">
      </div>
      <div class="col-md-3 faculty1-id-field">
        <label class="form-label">Teacher ID</label>
        <input type="text" class="form-control faculty1-id" value="${data.faculty_id || data.faculty1_id || ''}" placeholder="T101">
      </div>
      <div class="col-md-3 faculty2-row d-none">
        <label class="form-label">Lab Teacher 2</label>
        <input type="text" class="form-control faculty2-name" value="${data.faculty2_name || ''}" placeholder="Suresh Kumar">
      </div>
      <div class="col-md-3 faculty2-id-row d-none">
        <label class="form-label">Lab Teacher 2 ID</label>
        <input type="text" class="form-control faculty2-id" value="${data.faculty2_id || ''}" placeholder="T102">
      </div>
      <div class="col-md-3 lab-duration-row d-none">
        <label class="form-label">Lab Duration</label>
        <input type="number" class="form-control continuous-duration" min="2" value="${data.continuous_duration || ''}" placeholder="2">
      </div>
      <div class="col-md-3 lab-count-row d-none">
        <label class="form-label">Weekly Count</label>
        <input type="number" class="form-control weekly-count" min="1" value="${data.weekly_count || ''}" placeholder="2">
      </div>
    </div>
  `;
  subjectArea.appendChild(card);
  const wrapper = card.querySelector('.subject-class-wrapper');
  wrapper.appendChild(createClassSelect(className));
  const typeControl = card.querySelector('.subject-type');
  const faculty2Row = card.querySelector('.faculty2-row');
  const faculty2IdRow = card.querySelector('.faculty2-id-row');
  const labDurationRow = card.querySelector('.lab-duration-row');
  const labCountRow = card.querySelector('.lab-count-row');

  function updateLabFields() {
    const lab = typeControl.value === 'lab';
    faculty2Row.classList.toggle('d-none', !lab);
    faculty2IdRow.classList.toggle('d-none', !lab);
    labDurationRow.classList.toggle('d-none', !lab);
    labCountRow.classList.toggle('d-none', !lab);
  }

  typeControl.addEventListener('change', updateLabFields);
  updateLabFields();

  card.querySelector('.remove-subject-btn').addEventListener('click', () => card.remove());
}

function collectPeriods() {
  return Array.from(periodTimingContainer.querySelectorAll('.period-row')).map((row) => ({
    name: row.querySelector('.period-name').value.trim() || 'Period',
    start: row.querySelector('.period-start').value,
    end: row.querySelector('.period-end').value,
  }));
}

function collectBreaks() {
  return Array.from(breakContainer.querySelectorAll('.break-card')).map((card) => ({
    name: card.querySelector('.break-name').value.trim() || 'Break',
    start: card.querySelector('.break-start').value,
    end: card.querySelector('.break-end').value,
  }));
}

function collectClasses() {
  return Array.from(classContainer.querySelectorAll('.class-card')).map((card) => ({
    name: card.querySelector('.class-name').value.trim(),
    strength: card.querySelector('.class-strength').value,
  }));
}

function collectSubjects() {
  const result = {};
  subjectArea.querySelectorAll('.subject-card').forEach((card) => {
    const className = card.querySelector('.subject-class').value;
    if (!className) return;
    if (!result[className]) result[className] = [];
    result[className].push({
      name: card.querySelector('.subject-name').value.trim(),
      type: card.querySelector('.subject-type').value,
      weekly_hours: card.querySelector('.subject-hours').value,
      faculty_name: card.querySelector('.faculty1-name').value.trim(),
      faculty_id: card.querySelector('.faculty1-id').value.trim(),
      faculty1_name: card.querySelector('.faculty1-name').value.trim(),
      faculty1_id: card.querySelector('.faculty1-id').value.trim(),
      faculty2_name: card.querySelector('.faculty2-name') ? card.querySelector('.faculty2-name').value.trim() : '',
      faculty2_id: card.querySelector('.faculty2-id') ? card.querySelector('.faculty2-id').value.trim() : '',
      continuous_duration: card.querySelector('.continuous-duration') ? card.querySelector('.continuous-duration').value : '',
      weekly_count: card.querySelector('.weekly-count') ? card.querySelector('.weekly-count').value : '',
    });
  });
  return result;
}

function collectPayload() {
  const count = getSelectedDays();
  const selectedDays = defaultDays.slice(0, count);
  const payload = {
    working_days: selectedDays,
    periods: collectPeriods(),
    lunch: {
      enabled: enableLunchSwitch.checked,
      start: lunchStart.value,
      end: lunchEnd.value,
    },
    breaks: collectBreaks(),
    department: {
      name: document.getElementById('departmentName').value.trim(),
      semester: document.getElementById('departmentSemester').value.trim(),
    },
    classes: collectClasses(),
    subjects: collectSubjects(),
  };
  return payload;
}

function syncClassSelects() {
  document.querySelectorAll('.subject-class').forEach((select) => {
    const current = select.value;
    select.innerHTML = '<option value="">Select class</option>';
    document.querySelectorAll('.class-name').forEach((input) => {
      if (input.value.trim()) {
        select.innerHTML += `<option value="${input.value.trim()}" ${current === input.value.trim() ? 'selected' : ''}>${input.value.trim()}</option>`;
      }
    });
  });
}

function initializeFromConfig(config) {
  const dayCount = config.working_days ? config.working_days.length : 5;
  document.querySelector(`input[name="workingDayCount"][value="${dayCount}"]`).checked = true;
  periodCountInput.value = config.periods ? config.periods.length : 6;
  createPeriodRows(periodCountInput.value, config.periods || []);
  renderBreaks(config.breaks || []);
  classes = config.classes || [];
  renderClasses(classes);
  renderSubjects(config.subjects || {});
  enableLunchSwitch.checked = config.lunch ? config.lunch.enabled : false;
  if (config.lunch) {
    lunchStart.value = config.lunch.start || '';
    lunchEnd.value = config.lunch.end || '';
  }
  toggleLunchFields();
  syncClassSelects();
}

function toggleLunchFields() {
  lunchFields.style.display = enableLunchSwitch.checked ? 'block' : 'none';
}

periodCountInput.addEventListener('change', () => {
  const count = parseInt(periodCountInput.value, 10) || 1;
  createPeriodRows(count);
});

dayCountRadios.forEach((radio) => radio.addEventListener('change', () => {
  // no additional UI update needed here yet
}));

enableLunchSwitch.addEventListener('change', toggleLunchFields);
addBreakBtn.addEventListener('click', () => addBreakRow());
addClassBtn.addEventListener('click', () => {
  addClassRow();
  syncClassSelects();
});
addSubjectBtn.addEventListener('click', () => addSubjectCard());

classContainer.addEventListener('input', () => syncClassSelects());

window.addEventListener('load', () => {
  if (existingConfig) {
    initializeFromConfig(existingConfig);
  } else {
    createPeriodRows(6);
  }
});

dashboardForm.addEventListener('submit', (event) => {
  const payload = collectPayload();
  payloadInput.value = JSON.stringify(payload);
  if (!payload.department.name || !payload.department.semester) {
    event.preventDefault();
    alert('Please fill department name and semester before generating the timetable.');
  }
});
