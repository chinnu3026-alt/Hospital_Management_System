// HealthCare+ Hospital Management System - Frontend Interactivity & Validation

document.addEventListener("DOMContentLoaded", () => {
    initSidebarDrawer();
    initFlashAutoDismiss();
    initPasswordToggle();
    initClientSearchFilters();
    initFormValidation();
    initModals();
    initDateDefaults();
});

// ==================== MOBILE SIDEBAR DRAWER ====================
function initSidebarDrawer() {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const toggleBtn = document.getElementById("menuToggle");

    if (!sidebar || !toggleBtn) return;

    const closeSidebar = () => {
        sidebar.classList.remove("open");
        if (overlay) overlay.classList.remove("open");
    };

    toggleBtn.addEventListener("click", () => {
        sidebar.classList.toggle("open");
        if (overlay) overlay.classList.toggle("open");
    });

    if (overlay) {
        overlay.addEventListener("click", closeSidebar);
    }
}

// ==================== FLASH MESSAGES ====================
function initFlashAutoDismiss() {
    document.querySelectorAll(".alert-close").forEach((btn) => {
        btn.addEventListener("click", () => {
            const alert = btn.closest(".alert");
            if (alert) alert.remove();
        });
    });

    document.querySelectorAll(".alert[data-auto-dismiss='true']").forEach((alert) => {
        setTimeout(() => {
            alert.style.transition = "opacity 0.35s ease";
            alert.style.opacity = "0";
            setTimeout(() => alert.remove(), 350);
        }, 5000);
    });
}

// ==================== PASSWORD VISIBILITY TOGGLE ====================
function initPasswordToggle() {
    const toggleBtn = document.getElementById("togglePasswordBtn");
    const passwordInput = document.getElementById("loginPassword");
    if (!toggleBtn || !passwordInput) return;

    toggleBtn.addEventListener("click", () => {
        const isPassword = passwordInput.type === "password";
        passwordInput.type = isPassword ? "text" : "password";
        toggleBtn.textContent = isPassword ? "Hide" : "Show";
    });
}

// ==================== INSTANT TABLE SEARCH ====================
function initClientSearchFilters() {
    bindTableFilter("patientLiveSearch", "patientTableBody", "patientEmptyRow");
    bindTableFilter("doctorLiveSearch", "doctorTableBody", "doctorEmptyRow");
    bindTableFilter("appointmentLiveSearch", "appointmentTableBody", "appointmentEmptyRow");
}

function bindTableFilter(inputId, tbodyId, emptyRowId) {
    const input = document.getElementById(inputId);
    const tbody = document.getElementById(tbodyId);
    if (!input || !tbody) return;

    input.addEventListener("input", () => {
        const term = input.value.trim().toLowerCase();
        const rows = Array.from(tbody.querySelectorAll("tr[data-search-row='true']"));
        let visibleCount = 0;

        rows.forEach((row) => {
            const matches = row.textContent.toLowerCase().includes(term);
            row.style.display = matches ? "" : "none";
            if (matches) visibleCount += 1;
        });

        const emptyRow = document.getElementById(emptyRowId);
        if (emptyRow) {
            emptyRow.style.display = visibleCount === 0 ? "" : "none";
        }
    });
}

// ==================== FORM VALIDATION ====================
function setFieldError(input, message) {
    if (!input) return;
    input.classList.add("input-invalid");
    const group = input.closest(".form-group");
    if (!group) return;
    const errorEl = group.querySelector(".field-error");
    if (errorEl) errorEl.textContent = message;
}

function clearFieldError(input) {
    if (!input) return;
    input.classList.remove("input-invalid");
    const group = input.closest(".form-group");
    if (!group) return;
    const errorEl = group.querySelector(".field-error");
    if (errorEl) errorEl.textContent = "";
}

function isValidPhone(value) {
    const pattern = /^[+]?[\d\s\-()]{7,20}$/;
    const digits = value.replace(/\D/g, "");
    return pattern.test(value) && digits.length >= 7 && digits.length <= 15;
}

function isValidEmail(value) {
    return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value);
}

function validateFormElement(form) {
    let valid = true;
    const type = form.dataset.validate;
    form.querySelectorAll(".form-control").forEach(clearFieldError);

    if (type === "login") {
        const username = form.querySelector("[name='username']");
        const password = form.querySelector("[name='password']");
        if (!username.value.trim()) {
            setFieldError(username, "Username is required.");
            valid = false;
        }
        if (!password.value) {
            setFieldError(password, "Password is required.");
            valid = false;
        }
    }

    if (type === "patient") {
        const name = form.querySelector("[name='name']");
        const age = form.querySelector("[name='age']");
        const gender = form.querySelector("[name='gender']");
        const phone = form.querySelector("[name='phone']");
        const address = form.querySelector("[name='address']");
        const disease = form.querySelector("[name='disease']");

        if (name.value.trim().length < 2) {
            setFieldError(name, "Enter at least 2 characters for the patient name.");
            valid = false;
        }
        const ageVal = Number(age.value);
        if (age.value === "" || !Number.isInteger(ageVal) || ageVal < 0 || ageVal > 120) {
            setFieldError(age, "Age must be a whole number between 0 and 120.");
            valid = false;
        }
        if (!gender.value) {
            setFieldError(gender, "Please select a gender.");
            valid = false;
        }
        if (!isValidPhone(phone.value.trim())) {
            setFieldError(phone, "Enter a valid phone number (7 to 15 digits).");
            valid = false;
        }
        if (address.value.trim().length < 3) {
            setFieldError(address, "Enter a valid address (min 3 characters).");
            valid = false;
        }
        if (disease.value.trim().length < 2) {
            setFieldError(disease, "Enter the patient's diagnosis or condition.");
            valid = false;
        }
    }

    if (type === "doctor") {
        const name = form.querySelector("[name='name']");
        const specialization = form.querySelector("[name='specialization']");
        const phone = form.querySelector("[name='phone']");
        const email = form.querySelector("[name='email']");
        const salary = form.querySelector("[name='salary']");

        if (name.value.trim().length < 2) {
            setFieldError(name, "Enter at least 2 characters for the doctor name.");
            valid = false;
        }
        if (specialization.value.trim().length < 2) {
            setFieldError(specialization, "Please enter a specialization.");
            valid = false;
        }
        if (!isValidPhone(phone.value.trim())) {
            setFieldError(phone, "Enter a valid phone number (7 to 15 digits).");
            valid = false;
        }
        if (email && email.value.trim() && !isValidEmail(email.value.trim())) {
            setFieldError(email, "Enter a valid email address.");
            valid = false;
        }
        const salaryVal = Number(salary.value);
        if (salary.value === "" || Number.isNaN(salaryVal) || salaryVal < 0) {
            setFieldError(salary, "Enter a valid non-negative salary amount.");
            valid = false;
        }
    }

    if (type === "appointment" || type === "appointment-edit") {
        const patient = form.querySelector("[name='patient_id']");
        const doctor = form.querySelector("[name='doctor_id']");
        const dateInput = form.querySelector("[name='appointment_date']");
        const timeInput = form.querySelector("[name='appointment_time']");

        if (!patient.value) {
            setFieldError(patient, "Please select a patient.");
            valid = false;
        }
        if (!doctor.value) {
            setFieldError(doctor, "Please select a doctor.");
            valid = false;
        }
        if (!dateInput.value) {
            setFieldError(dateInput, "Please choose an appointment date.");
            valid = false;
        } else if (type === "appointment") {
            const todayStr = new Date().toISOString().split("T")[0];
            if (dateInput.value < todayStr) {
                setFieldError(dateInput, "Appointment date cannot be in the past.");
                valid = false;
            }
        }
        if (!timeInput.value) {
            setFieldError(timeInput, "Please choose an appointment time.");
            valid = false;
        }
    }

    return valid;
}

function initFormValidation() {
    document.querySelectorAll("form[data-validate]").forEach((form) => {
        form.setAttribute("novalidate", "novalidate");

        form.querySelectorAll(".form-control").forEach((input) => {
            input.addEventListener("input", () => clearFieldError(input));
            input.addEventListener("change", () => clearFieldError(input));
        });

        form.addEventListener("submit", (event) => {
            if (!validateFormElement(form)) {
                event.preventDefault();
                const firstInvalid = form.querySelector(".input-invalid");
                if (firstInvalid) firstInvalid.focus();
            }
        });
    });
}

// ==================== MODALS (VIEW & EDIT) ====================
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.add("open");
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.remove("open");
}

function initModals() {
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => {
            closeModal(btn.dataset.closeModal);
        });
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
        backdrop.addEventListener("click", (event) => {
            if (event.target === backdrop) {
                backdrop.classList.remove("open");
            }
        });
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
        }
    });

    // Patient View & Edit buttons
    document.querySelectorAll(".btn-view-patient").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.getElementById("vpId").textContent = `#${btn.dataset.id}`;
            document.getElementById("vpName").textContent = btn.dataset.name;
            document.getElementById("vpAge").textContent = `${btn.dataset.age} yrs`;
            document.getElementById("vpGender").textContent = btn.dataset.gender;
            document.getElementById("vpBlood").textContent = btn.dataset.bloodGroup || "Unknown";
            document.getElementById("vpPhone").textContent = btn.dataset.phone;
            document.getElementById("vpDisease").textContent = btn.dataset.disease;
            document.getElementById("vpAddress").textContent = btn.dataset.address;
            openModal("viewPatientModal");
        });
    });

    document.querySelectorAll(".btn-edit-patient").forEach((btn) => {
        btn.addEventListener("click", () => {
            const form = document.getElementById("editPatientForm");
            form.action = `/patients/edit/${btn.dataset.id}`;
            form.querySelectorAll(".form-control").forEach(clearFieldError);
            document.getElementById("epName").value = btn.dataset.name;
            document.getElementById("epAge").value = btn.dataset.age;
            document.getElementById("epGender").value = btn.dataset.gender;
            document.getElementById("epBlood").value = btn.dataset.bloodGroup || "Unknown";
            document.getElementById("epPhone").value = btn.dataset.phone;
            document.getElementById("epDisease").value = btn.dataset.disease;
            document.getElementById("epAddress").value = btn.dataset.address;
            openModal("editPatientModal");
        });
    });

    // Doctor View & Edit buttons
    document.querySelectorAll(".btn-view-doctor").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.getElementById("vdId").textContent = `#${btn.dataset.id}`;
            document.getElementById("vdName").textContent = btn.dataset.name;
            document.getElementById("vdSpec").textContent = btn.dataset.specialization;
            document.getElementById("vdPhone").textContent = btn.dataset.phone;
            document.getElementById("vdEmail").textContent = btn.dataset.email || "Not provided";
            document.getElementById("vdSalary").textContent = `₹${Number(btn.dataset.salary).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
            document.getElementById("vdAvailability").textContent = btn.dataset.availability || "Mon - Sat (9:00 AM - 5:00 PM)";
            openModal("viewDoctorModal");
        });
    });

    document.querySelectorAll(".btn-edit-doctor").forEach((btn) => {
        btn.addEventListener("click", () => {
            const form = document.getElementById("editDoctorForm");
            form.action = `/doctors/edit/${btn.dataset.id}`;
            form.querySelectorAll(".form-control").forEach(clearFieldError);
            document.getElementById("edName").value = btn.dataset.name;
            document.getElementById("edSpec").value = btn.dataset.specialization;
            document.getElementById("edPhone").value = btn.dataset.phone;
            document.getElementById("edEmail").value = btn.dataset.email || "";
            document.getElementById("edSalary").value = btn.dataset.salary;
            document.getElementById("edAvailability").value = btn.dataset.availability || "";
            openModal("editDoctorModal");
        });
    });

    // Appointment View & Edit buttons
    document.querySelectorAll(".btn-view-appointment").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.getElementById("vaId").textContent = `#${btn.dataset.id}`;
            document.getElementById("vaPatient").textContent = btn.dataset.patientName;
            document.getElementById("vaDoctor").textContent = `${btn.dataset.doctorName} (${btn.dataset.specialization})`;
            document.getElementById("vaDate").textContent = btn.dataset.date;
            document.getElementById("vaTime").textContent = btn.dataset.timeDisplay;
            document.getElementById("vaStatus").textContent = btn.dataset.status;
            document.getElementById("vaReason").textContent = btn.dataset.reason || "General consultation";
            openModal("viewAppointmentModal");
        });
    });

    document.querySelectorAll(".btn-edit-appointment").forEach((btn) => {
        btn.addEventListener("click", () => {
            const form = document.getElementById("editAppointmentForm");
            form.action = `/appointments/edit/${btn.dataset.id}`;
            form.querySelectorAll(".form-control").forEach(clearFieldError);
            document.getElementById("eaPatient").value = btn.dataset.patientId;
            document.getElementById("eaDoctor").value = btn.dataset.doctorId;
            document.getElementById("eaDate").value = btn.dataset.date;
            document.getElementById("eaTime").value = btn.dataset.time24;
            document.getElementById("eaStatus").value = btn.dataset.status;
            document.getElementById("eaReason").value = btn.dataset.reason || "";
            openModal("editAppointmentModal");
        });
    });
}

// ==================== DATE INPUT DEFAULT ====================
function initDateDefaults() {
    const newApptDate = document.getElementById("newAppointmentDate");
    if (newApptDate) {
        const now = new Date();
        const yyyy = now.getFullYear();
        const mm = String(now.getMonth() + 1).padStart(2, "0");
        const dd = String(now.getDate()).padStart(2, "0");
        newApptDate.min = `${yyyy}-${mm}-${dd}`;
    }
}
