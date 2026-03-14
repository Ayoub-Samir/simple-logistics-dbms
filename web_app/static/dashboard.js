const tables = window.TABLES || {};
const sectionsRoot = document.getElementById("sections");
const tableViews = [];
let lookupsCache = {};

function formatCell(value) {
  if (value === null || value === undefined) {
    return "";
  }
  return String(value);
}

function toSqlDatetime(value) {
  if (!value) {
    return null;
  }
  const cleaned = value.replace("T", " ");
  return cleaned.length === 16 ? `${cleaned}:00` : cleaned;
}

function toInputDatetime(value) {
  if (!value) {
    return "";
  }
  return value.replace(" ", "T").slice(0, 16);
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) {
    const error = payload && payload.error ? payload.error : "Request failed";
    throw new Error(error);
  }
  return payload;
}

class TableView {
  constructor(key, config) {
    this.key = key;
    this.config = config;
    this.sortColumn = null;
    this.sortOrder = "asc";
    this.rows = [];
    this.inputs = {};
    this.headerCells = {};
    this.selectedIndex = null;
  }

  mount(root, index) {
    this.section = document.createElement("section");
    this.section.className = "section";
    this.section.id = this.key;
    this.section.style.animationDelay = `${index * 0.06}s`;

    this.section.innerHTML = `
      <div class="section-header">
        <div>
          <h2>${this.config.label}</h2>
          <p>${this.config.description}</p>
        </div>
        <div class="hint">Search, sort, and edit in place.</div>
      </div>
      <div class="toolbar">
        <div class="input-group">
          <span>Search</span>
          <input type="text" class="search-input" placeholder="Type to filter">
        </div>
        <div class="input-group">
          <span>Column</span>
          <select class="column-filter"></select>
        </div>
        <button class="btn light" data-action="apply">Apply</button>
        <button class="btn light" data-action="clear">Clear</button>
      </div>
      <div class="form-grid"></div>
      <div class="action-row">
        <button class="btn secondary" data-action="add">Add</button>
        <button class="btn primary" data-action="update">Update</button>
        <button class="btn light" data-action="delete">Delete</button>
        <button class="btn light" data-action="clear-form">Clear</button>
        <button class="btn light" data-action="refresh">Refresh</button>
      </div>
      <div class="status" aria-live="polite"></div>
      <div class="table-wrap">
        <table>
          <thead><tr></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    `;

    root.appendChild(this.section);

    this.searchInput = this.section.querySelector(".search-input");
    this.filterSelect = this.section.querySelector(".column-filter");
    this.statusEl = this.section.querySelector(".status");
    this.formGrid = this.section.querySelector(".form-grid");
    this.tableBody = this.section.querySelector("tbody");

    this.buildFilterOptions();
    this.buildForm();
    this.buildTableHead();
    this.bindActions();
  }

  buildFilterOptions() {
    const options = ["All", ...this.config.columns];
    options.forEach((column) => {
      const option = document.createElement("option");
      option.value = column;
      option.textContent = column;
      this.filterSelect.appendChild(option);
    });
  }

  buildForm() {
    this.config.columns.forEach((column) => {
      const field = document.createElement("div");
      field.className = "field";

      const label = document.createElement("label");
      label.htmlFor = `${this.key}-${column}`;
      label.textContent = column;

      const inputType = this.config.input_types[column] || "text";
      const isFk = this.config.fk && this.config.fk.includes(column);
      const hasOptions = this.config.options && this.config.options[column];

      let input;
      if (hasOptions || isFk) {
        input = document.createElement("select");
      } else {
        input = document.createElement("input");
        input.type = inputType;
        if (inputType === "number") {
          input.step = "0.01";
        }
      }

      input.id = `${this.key}-${column}`;
      input.dataset.column = column;
      input.dataset.inputType = inputType;

      if (this.config.required.includes(column)) {
        input.required = true;
      }

      if (this.config.auto && this.config.auto.includes(column)) {
        input.placeholder = "auto";
        input.classList.add("auto");
      }

      if (hasOptions) {
        const blank = document.createElement("option");
        blank.value = "";
        blank.textContent = "Select";
        input.appendChild(blank);

        this.config.options[column].forEach((value) => {
          const option = document.createElement("option");
          option.value = value;
          option.textContent = value;
          input.appendChild(option);
        });
      }

      this.inputs[column] = input;
      field.appendChild(label);
      field.appendChild(input);
      this.formGrid.appendChild(field);
    });
  }

  buildTableHead() {
    const headRow = this.section.querySelector("thead tr");
    this.config.columns.forEach((column) => {
      const th = document.createElement("th");
      th.textContent = column;
      th.dataset.column = column;
      th.addEventListener("click", () => this.toggleSort(column));
      this.headerCells[column] = th;
      headRow.appendChild(th);
    });
  }

  bindActions() {
    this.searchInput.addEventListener("keypress", (event) => {
      if (event.key === "Enter") {
        this.loadData();
      }
    });

    this.section.querySelectorAll("[data-action]").forEach((button) => {
      button.addEventListener("click", () => {
        const action = button.dataset.action;
        if (action === "apply") {
          this.loadData();
        } else if (action === "clear") {
          this.searchInput.value = "";
          this.filterSelect.value = "All";
          this.loadData();
        } else if (action === "add") {
          this.addRecord();
        } else if (action === "update") {
          this.updateRecord();
        } else if (action === "delete") {
          this.deleteRecord();
        } else if (action === "clear-form") {
          this.clearForm();
        } else if (action === "refresh") {
          this.loadData();
        }
      });
    });
  }

  applyLookups(lookups) {
    if (!this.config.fk || this.config.fk.length === 0) {
      return;
    }
    const tableLookups = lookups[this.key] || {};
    this.config.fk.forEach((column) => {
      const select = this.inputs[column];
      if (!select || select.tagName !== "SELECT") {
        return;
      }
      const options = tableLookups[column] || [];
      select.innerHTML = "";
      const blank = document.createElement("option");
      blank.value = "";
      blank.textContent = "Select";
      select.appendChild(blank);

      options.forEach((item) => {
        const option = document.createElement("option");
        option.value = item.value;
        option.textContent = item.label;
        select.appendChild(option);
      });
    });
  }

  toggleSort(column) {
    if (this.sortColumn === column) {
      this.sortOrder = this.sortOrder === "asc" ? "desc" : "asc";
    } else {
      this.sortColumn = column;
      this.sortOrder = "asc";
    }
    this.updateSortIndicators();
    this.loadData();
  }

  updateSortIndicators() {
    Object.entries(this.headerCells).forEach(([column, th]) => {
      let label = column;
      if (this.sortColumn === column) {
        label += this.sortOrder === "asc" ? " ^" : " v";
      }
      th.textContent = label;
    });
  }

  async loadData() {
    try {
      const params = new URLSearchParams();
      const search = this.searchInput.value.trim();
      const column = this.filterSelect.value;

      if (search) {
        params.append("search", search);
      }
      if (column) {
        params.append("column", column);
      }
      if (this.sortColumn) {
        params.append("sort", this.sortColumn);
        params.append("order", this.sortOrder);
      }

      const url = `/api/${this.key}?${params.toString()}`;
      const payload = await fetchJson(url);
      this.rows = payload.rows || [];
      this.renderRows();
      this.setStatus(`Loaded ${this.rows.length} row(s).`);
    } catch (error) {
      this.setStatus(error.message, true);
    }
  }

  renderRows() {
    this.tableBody.innerHTML = "";
    if (this.rows.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = this.config.columns.length;
      td.textContent = "No rows found.";
      tr.appendChild(td);
      this.tableBody.appendChild(tr);
      return;
    }

    this.rows.forEach((row, index) => {
      const tr = document.createElement("tr");
      tr.dataset.index = index;
      this.config.columns.forEach((column) => {
        const td = document.createElement("td");
        td.textContent = formatCell(row[column]);
        tr.appendChild(td);
      });
      tr.addEventListener("click", () => this.selectRow(index));
      this.tableBody.appendChild(tr);
    });
  }

  selectRow(index) {
    this.selectedIndex = index;
    const rows = this.tableBody.querySelectorAll("tr");
    rows.forEach((row) => row.classList.remove("selected"));
    if (rows[index]) {
      rows[index].classList.add("selected");
    }
    this.fillForm(this.rows[index]);
  }

  fillForm(row) {
    if (!row) {
      return;
    }
    this.config.columns.forEach((column) => {
      const input = this.inputs[column];
      if (!input) {
        return;
      }
      const inputType = input.dataset.inputType;
      const rawValue = row[column];
      if (inputType === "datetime-local") {
        input.value = toInputDatetime(formatCell(rawValue));
      } else {
        input.value = rawValue === null || rawValue === undefined ? "" : rawValue;
      }
    });
  }

  getFormData() {
    const data = {};
    this.config.columns.forEach((column) => {
      const input = this.inputs[column];
      if (!input) {
        return;
      }
      const inputType = input.dataset.inputType;
      let value = input.value;
      if (inputType === "datetime-local") {
        value = toSqlDatetime(value);
      }
      if (value === "") {
        value = null;
      }
      data[column] = value;
    });
    return data;
  }

  validateRequired(data) {
    const missing = this.config.required.filter((column) => {
      const value = data[column];
      return value === null || value === undefined || value === "";
    });
    if (missing.length) {
      this.setStatus(`Missing required fields: ${missing.join(", ")}`, true);
      return false;
    }
    return true;
  }

  async addRecord() {
    const data = this.getFormData();
    if (!this.validateRequired(data)) {
      return;
    }
    try {
      await fetchJson(`/api/${this.key}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      await refreshLookups();
      await this.loadData();
      this.clearForm();
      this.setStatus("Record added successfully.");
    } catch (error) {
      this.setStatus(error.message, true);
    }
  }

  async updateRecord() {
    const data = this.getFormData();
    const missingPk = this.config.pk.filter((column) => {
      const value = data[column];
      return value === null || value === undefined || value === "";
    });
    if (missingPk.length) {
      this.setStatus(`Missing primary key fields: ${missingPk.join(", ")}`, true);
      return;
    }
    try {
      await fetchJson(`/api/${this.key}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      await this.loadData();
      this.setStatus("Record updated.");
    } catch (error) {
      this.setStatus(error.message, true);
    }
  }

  async deleteRecord() {
    const data = this.getFormData();
    const missingPk = this.config.pk.filter((column) => {
      const value = data[column];
      return value === null || value === undefined || value === "";
    });
    if (missingPk.length) {
      this.setStatus(`Missing primary key fields: ${missingPk.join(", ")}`, true);
      return;
    }
    try {
      await fetchJson(`/api/${this.key}`, {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      await refreshLookups();
      await this.loadData();
      this.clearForm();
      this.setStatus("Record deleted.");
    } catch (error) {
      this.setStatus(error.message, true);
    }
  }

  clearForm() {
    this.selectedIndex = null;
    Object.values(this.inputs).forEach((input) => {
      input.value = "";
    });
    this.tableBody.querySelectorAll("tr").forEach((row) => row.classList.remove("selected"));
  }

  setStatus(message, isError = false) {
    this.statusEl.textContent = message;
    this.statusEl.style.color = isError ? "#b7421a" : "#5d6468";
  }
}

async function refreshLookups() {
  lookupsCache = await fetchJson("/api/lookups");
  tableViews.forEach((view) => view.applyLookups(lookupsCache));
}

function renderReportTable(container, rows) {
  container.innerHTML = "";
  if (!rows || rows.length === 0) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 5;
    td.textContent = "No data.";
    tr.appendChild(td);
    container.appendChild(tr);
    return;
  }
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    row.forEach((cell) => {
      const td = document.createElement("td");
      td.textContent = formatCell(cell);
      tr.appendChild(td);
    });
    container.appendChild(tr);
  });
}

async function loadReports() {
  const statusBody = document.querySelector("#report-status tbody");
  const vehicleBody = document.querySelector("#report-vehicles tbody");
  const routeBody = document.querySelector("#report-routes tbody");
  const trackingBody = document.querySelector("#report-tracking tbody");

  const statusData = await fetchJson("/api/reports/status");
  const vehicleData = await fetchJson("/api/reports/vehicles");
  const routeData = await fetchJson("/api/reports/routes");
  renderReportTable(statusBody, statusData.rows);
  renderReportTable(vehicleBody, vehicleData.rows);
  renderReportTable(routeBody, routeData.rows);

  const trackingData = await fetchJson("/api/reports/tracking");
  renderReportTable(trackingBody, trackingData.rows);
}

async function loadTrackingByShipment() {
  const shipmentId = document.getElementById("tracking-shipment").value.trim();
  const trackingBody = document.querySelector("#report-tracking tbody");
  if (!shipmentId) {
    trackingBody.innerHTML = "<tr><td colspan=\"5\">Enter a Shipment_ID.</td></tr>";
    return;
  }
  const data = await fetchJson(`/api/reports/tracking?shipment_id=${shipmentId}`);
  renderReportTable(trackingBody, data.rows);
}

async function init() {
  Object.entries(tables).forEach(([key, config], index) => {
    const view = new TableView(key, config);
    view.mount(sectionsRoot, index);
    tableViews.push(view);
  });

  await refreshLookups();
  await Promise.all(tableViews.map((view) => view.loadData()));
  await loadReports();

  document.getElementById("tracking-load").addEventListener("click", loadTrackingByShipment);
  document.getElementById("tracking-refresh").addEventListener("click", loadReports);
}

init().catch((error) => {
  console.error(error);
});
