"""Demo data for the Education app: a school (nursery, primary, preparatory) and a university for LedgerX Egypt with academic year, grades and
sections, guardians and students (some enrolled through the admission flow), sibling discount and a scholarship, fee structures, student fees
invoiced with the app's own methods (down payment, installments, registration-fee advance, credit-hour fees), course registrations and class attendance.

    bench --site mysite.localhost execute ledgerx_education.demo.run

Run ledgerx.demo.foundation first (company, cost centers, employees). Take a backup first.
Idempotent: every record is looked up by its natural key before it is created. Every step commits on its own and reports its result;
failures are logged in Error Log under titles starting 'Demo education'. Education Settings holds a single company, so all fees are
invoiced in the settings company (LedgerX Egypt unless another is already chosen).
Fees are posted today (the invoice due date cannot be before its posting date), so the installments fall in the coming months.
"""
import frappe
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from ledgerx.shared import run_each

EGYPT = "LedgerX Egypt"
SCHOOL, UNI = "Nile International School", "Nile Technology University"
INSTITUTIONS = [  # name, type, cost center, city, phone, address
	(SCHOOL, "School", "Giza - LXE", "Giza", "+20 2 3568 1200", "15 Mossadak Street, Dokki, Giza"),
	(UNI, "University", "Cairo - LXE", "Cairo", "+20 2 2794 8800", "New Cairo, Fifth Settlement, Cairo"),
]
INST_PREFIX = {SCHOOL: "school", UNI: "uni"}
# stage, type, institution, order
STAGES = [("Nursery", "Nursery", SCHOOL, 1), ("Primary", "Primary", SCHOOL, 2), ("Preparatory", "Preparatory", SCHOOL, 3), ("University", "University", UNI, 4)]
# grade, stage, institution, order
GRADES = [("KG1", "Nursery", SCHOOL, 1), ("Grade 1", "Primary", SCHOOL, 2), ("Grade 4", "Primary", SCHOOL, 5), ("Grade 7", "Preparatory", SCHOOL, 8), ("Year 1", "University", UNI, 10)]
GRADE_ID = {g[0]: f"{g[1]}-{g[0]}" for g in GRADES}
# grade, section, capacity, room
SECTIONS = [("KG1", "A", 20, "KG-1"), ("Grade 1", "A", 25, "B-101"), ("Grade 1", "B", 25, "B-102"), ("Grade 4", "A", 28, "C-204"), ("Grade 7", "A", 30, "D-301")]
SCHOLARSHIP = "Academic Excellence 20%"
# fee structure per grade: tuition, books, uniform, bus, activities, installments, interval months, down payment %, credit hour fee
FEES = {
	"KG1": (38000, 2500, 1800, 6000, 1500, 4, 2, 25, 0), "Grade 1": (52000, 3200, 2000, 6500, 2000, 4, 2, 25, 0), "Grade 4": (58000, 3800, 2200, 6500, 2500, 4, 2, 25, 0),
	"Grade 7": (68000, 4500, 2500, 7000, 3000, 4, 2, 25, 0), "Year 1": (0, 2500, 0, 0, 1500, 2, 4, 30, 1800),
}

# key -> name, phone, email, national id, job
GUARDIANS = {
	"mahmoud": ("Mahmoud Ibrahim El-Sherif", "+20 100 123 4501", "mahmoud.elsherif@example.com", "27809151201234", "Civil Engineer"),
	"hanaa": ("Hanaa Mostafa Gaber", "+20 101 234 5602", "hanaa.gaber@example.com", "28203221304562", "Pediatrician"),
	"ayman": ("Ayman Salah Eldin Fouad", "+20 102 345 6703", "ayman.fouad@example.com", "27511051400871", "Accountant"),
	"reham": ("Reham Adel Hegazy", "+20 106 456 7804", "reham.hegazy@example.com", "28506301205248", "Pharmacist"),
	"sherif": ("Sherif Tarek Nabil", "+20 109 567 8905", "sherif.nabil@example.com", "27704181100396", "Sales Manager"),
	"dalia": ("Dalia Hassan Khalil", "+20 111 678 9006", "dalia.khalil@example.com", "28809091308843", "Architect"),
	"khaled": ("Khaled Mansour Saleh", "+20 112 789 0107", "khaled.saleh@example.com", "27201141500715", "Business Owner"),
	"walid": ("Walid Samir Hosny", "+20 120 890 1208", "walid.hosny@example.com", "27406271401932", "Lawyer"),
}
# student key -> name, gender, birth date, grade, section, guardian, relation, scholarship, blood type, notes
STUDENTS = {
	"omar": ("Omar Mahmoud Ibrahim", "Male", "2016-05-14", "Grade 4", "A", "mahmoud", "Father", None, "A+", None),
	"laila": ("Laila Mahmoud Ibrahim", "Female", "2019-09-02", "Grade 1", "A", "mahmoud", "Father", None, "A+", "Mild peanut allergy"),
	"youssef": ("Youssef Hanaa Mostafa", "Male", "2016-11-23", "Grade 4", "A", "hanaa", "Mother", SCHOLARSHIP, "O+", None),
	"mariam": ("Mariam Ayman Salah", "Female", "2013-03-08", "Grade 7", "A", "ayman", "Father", None, "B+", None),
	"karim": ("Karim Ayman Salah", "Male", "2022-02-19", "KG1", "A", "ayman", "Father", None, "B+", None),
	"ahmed": ("Ahmed Khaled Mansour", "Male", "2007-10-12", "Year 1", None, "khaled", "Father", None, "AB+", None),
	"nada": ("Nada Walid Samir", "Female", "2007-06-30", "Year 1", None, "walid", "Father", None, "O-", None),
}
# applicant, gender, birth date, grade, section, guardian key, final status, registration fee
APPLICATIONS = [
	("Salma Adel Hegazy", "Female", "2019-04-17", "Grade 1", "B", "reham", "Enrolled", 500),
	("Nour Hassan Khalil", "Female", "2019-12-05", "Grade 1", "B", "dalia", "Enrolled", 500),
	("Adam Sherif Tarek", "Male", "2013-08-21", "Grade 7", "A", "sherif", "Enrolled", 750),
	("Hamza Waleed Ezzat", "Male", "2020-01-10", "KG1", None, None, "New", 0),
	("Jana Tamer Lotfy", "Female", "2019-07-26", "Grade 1", None, None, "Under Review", 0),
]
APP_GUARDIAN_OTHERS = {"Hamza Waleed Ezzat": ("Waleed Ezzat Barakat", "+20 100 998 8101"), "Jana Tamer Lotfy": ("Tamer Lotfy Anwar", "+20 101 997 7202")}
# subject, code, credit hours, weekly hours, day, from, to, room
SUBJECTS = [
	("Programming Fundamentals", "CS101", 3, 3, "Sunday", "09:00:00", "10:30:00", "Lab 2"),
	("Calculus I", "MATH101", 3, 3, "Monday", "11:00:00", "12:30:00", "Hall 4"),
	("Engineering Physics", "PHY101", 4, 4, "Tuesday", "09:00:00", "11:00:00", "Hall 1"),
]
UNI_REGISTRATIONS = ["ahmed", "nada"]
ATTENDANCE_DAYS = 8
STUDENT_SECTION_FEES_PAID = ("omar", "laila", "youssef", "mariam", "ahmed", "Salma Adel Hegazy", "Adam Sherif Tarek")  # down payment received


def _say(msg):
	print(msg)


def _insert(doc):
	return frappe.get_doc(doc).insert(ignore_permissions=True)


def _year_bounds():
	t = getdate(nowdate())
	y = t.year if t.month >= 8 else t.year - 1
	return y, f"{y}-{y + 1}"


def _year_name():
	return _year_bounds()[1]


def _company():
	return frappe.db.get_single_value("Education Settings", "company")


def _mode(company):
	"""'Cash' when it has an account for the company, else a demo mode created with the company's default cash account."""
	if frappe.db.exists("Mode of Payment Account", {"parent": "Cash", "company": company}):
		return "Cash"
	acct = frappe.db.get_value("Company", company, "default_cash_account")
	if not acct:
		frappe.throw(f"Company {company} has no default cash account")
	if not frappe.db.exists("Mode of Payment", "Demo Cash"):
		_insert({"doctype": "Mode of Payment", "mode_of_payment": "Demo Cash", "type": "Cash", "enabled": 1})
	mode = frappe.get_doc("Mode of Payment", "Demo Cash")
	if not any(r.company == company for r in mode.accounts):
		mode.append("accounts", {"company": company, "default_account": acct})
		mode.save(ignore_permissions=True)
	return "Demo Cash"


def _employees():
	return frappe.get_all("Employee", filters={"company": _company(), "status": "Active"}, pluck="name", order_by="name", limit_page_length=12)


def _cost_center(cc, company):
	return cc if frappe.db.exists("Cost Center", cc) else frappe.db.get_value("Cost Center", {"company": company, "is_group": 0}, "name")


# ------------------------------------------------------------------ masters
def _settings(_x):
	"""Fill Education Settings only where empty (sibling percentages count as empty at 0)."""
	s = frappe.get_doc("Education Settings")
	if not s.company and frappe.db.exists("Company", EGYPT):
		s.company = EGYPT
	if not s.company:
		frappe.throw("Set a Company in Education Settings first")
	if not s.default_income_account:
		s.default_income_account = frappe.db.get_value("Company", s.company, "default_income_account")
	if flt(s.vat_rate) and not s.vat_account:
		parent = frappe.db.get_value("Account", {"company": s.company, "account_name": "Duties and Taxes", "is_group": 1}, "name")
		abbr = frappe.db.get_value("Company", s.company, "abbr")
		name = f"Education VAT Payable - {abbr}"
		if parent and not frappe.db.exists("Account", name):
			_insert({"doctype": "Account", "account_name": "Education VAT Payable", "company": s.company, "parent_account": parent, "is_group": 0, "account_type": "Tax"})
		s.vat_account = name
	for field, pct in (("sibling_pct_2", 5), ("sibling_pct_3", 10), ("sibling_pct_4", 15)):
		if not flt(s.get(field)):
			s.set(field, pct)
	s.save(ignore_permissions=True)
	frappe.clear_document_cache("Education Settings", "Education Settings")
	frappe.clear_cache(doctype="Education Settings")


def _categories(_x):
	for c in ("Tuition", "Books", "Uniform", "Bus", "Activities"):
		if not frappe.db.exists("Fee Category", c):
			_insert({"doctype": "Fee Category", "category_name": c})


def _institution(name):
	_n, kind, cc, city, phone, addr = next(i for i in INSTITUTIONS if i[0] == name)
	company = _company()
	if not frappe.db.exists("Education Institution", name):
		_insert({"doctype": "Education Institution", "institution_name": name, "institution_type": kind, "company": company, "cost_center": _cost_center(cc, company),
			"active": 1, "city": city, "phone": phone, "address": addr})


def _stage(name):
	_n, kind, inst, order = next(s for s in STAGES if s[0] == name)
	if not frappe.db.exists("Education Stage", name):
		_insert({"doctype": "Education Stage", "stage_name": name, "stage_type": kind, "institution": inst, "sort_order": order})


def _faculty(_x):
	if not frappe.db.exists("Faculty", "Faculty of Engineering"):
		_insert({"doctype": "Faculty", "faculty_name": "Faculty of Engineering", "institution": UNI})
	if not frappe.db.exists("Academic Department", "Computer Engineering Department"):
		_insert({"doctype": "Academic Department", "department_name": "Computer Engineering Department", "faculty": "Faculty of Engineering"})


def _year(_x):
	y, name = _year_bounds()
	if frappe.db.exists("Academic Year", name):
		return
	current = not frappe.db.exists("Academic Year", {"is_current": 1})
	_insert({"doctype": "Academic Year", "year_name": name, "start_date": f"{y}-09-01", "end_date": f"{y + 1}-06-30", "is_current": 1 if current else 0,
		"terms": [{"term_name": "Term 1", "start_date": f"{y}-09-01", "end_date": f"{y + 1}-01-31"},
			{"term_name": "Term 2", "start_date": f"{y + 1}-02-01", "end_date": f"{y + 1}-06-30"}]})


def _grade(name):
	_n, stage, inst, order = next(g for g in GRADES if g[0] == name)
	if frappe.db.exists("Grade Level", GRADE_ID[name]):
		return
	doc = {"doctype": "Grade Level", "grade_name": name, "stage": stage, "institution": inst, "sort_order": order}
	if inst == UNI:
		doc["department"] = "Computer Engineering Department"
	_insert(doc)


def _section_id(grade, section):
	return frappe.db.get_value("Class Section", {"grade_level": GRADE_ID[grade], "section_name": section, "academic_year": _year_name()}, "name")


def _section(i):
	grade, sec, cap, room = SECTIONS[int(i)]
	if _section_id(grade, sec):
		return
	emps = _employees()
	_insert({"doctype": "Class Section", "grade_level": GRADE_ID[grade], "section_name": sec, "academic_year": _year_name(), "capacity": cap, "room": room,
		"homeroom_teacher": emps[int(i) % len(emps)] if emps else None})


def _scholarship(_x):
	if not frappe.db.exists("Scholarship", SCHOLARSHIP):
		_insert({"doctype": "Scholarship", "scholarship_name": SCHOLARSHIP, "discount_pct": 20, "active": 1, "reason": "Top of the class in the previous year"})


def _guardian(key):
	name, phone, email, nid, job = GUARDIANS[key]
	if not frappe.db.exists("Guardian", {"national_id": nid}):
		_insert({"doctype": "Guardian", "guardian_name": name, "phone": phone, "email": email, "national_id": nid, "job": job, "address": "Cairo, Egypt"})


def _guardian_id(key):
	return frappe.db.get_value("Guardian", {"national_id": GUARDIANS[key][3]}, "name")


def _student_id(name):
	return frappe.db.get_value("Student", {"student_name": name}, "name")


def _student(key):
	name, gender, dob, grade, sec, g, relation, scholarship, blood, notes = STUDENTS[key]
	if _student_id(name):
		return
	inst = next(s[2] for s in STAGES if s[0] == next(x[1] for x in GRADES if x[0] == grade))
	_insert({"doctype": "Student", "naming_series": "STU-.YYYY.-.####", "student_name": name, "status": "Active", "gender": gender, "birth_date": dob,
		"grade_level": GRADE_ID[grade], "stage": next(x[1] for x in GRADES if x[0] == grade), "institution": inst, "academic_year": _year_name(), "admission_date": add_days(nowdate(), -60),
		"section": _section_id(grade, sec) if sec else None, "scholarship": scholarship, "blood_type": blood, "medical_notes": notes,
		"guardians": [{"guardian": _guardian_id(g), "relation": relation, "is_payer": 1, "emergency": 1}]})


def _application(i):
	"""New applicants through the admission flow: accept, registration fee as an advance, enroll (creates the student)."""
	name, gender, dob, grade, sec, g, final, fee = APPLICATIONS[int(i)]
	if frappe.db.exists("Admission Application", {"applicant_name": name, "academic_year": _year_name()}):
		app = frappe.get_doc("Admission Application", {"applicant_name": name, "academic_year": _year_name()})
	else:
		if g:
			gname, phone, email = GUARDIANS[g][0], GUARDIANS[g][1], GUARDIANS[g][2]
		else:
			gname, phone = APP_GUARDIAN_OTHERS[name]
			email = None
		app = _insert({"doctype": "Admission Application", "naming_series": "APP-.YYYY.-.#####", "applicant_name": name, "status": "New", "birth_date": dob, "gender": gender,
			"previous_school": "Little Stars Nursery" if grade != "KG1" else None, "academic_year": _year_name(), "grade_level": GRADE_ID[grade],
			"application_date": add_days(nowdate(), -75), "guardian_name": gname, "guardian_phone": phone, "guardian_email": email,
			"guardian": _guardian_id(g) if g else None, "registration_fee": fee})
	if final == "Under Review" and app.status == "New":
		app.set_status("Under Review")
	if final == "Enrolled" and app.status != "Enrolled":
		app.set_status("Accepted")
		if not app.registration_paid:
			app.pay_registration(_mode(_company()), fee, reference=f"DEMO-REG-{app.name}")
		stu = app.enroll(section=_section_id(grade, sec))
		inst = next(x[2] for x in STAGES if x[0] == next(y[1] for y in GRADES if y[0] == grade))
		frappe.db.set_value("Student", stu, {"stage": next(y[1] for y in GRADES if y[0] == grade), "institution": inst})
		# the app's enroll button records every guardian as the father: correct it for the mother
		if GUARDIANS[g][0].split()[0] in ("Reham", "Dalia"):
			frappe.db.sql("update `tabStudent Guardian` set relation = 'Mother' where parent = %s", stu)


# ------------------------------------------------------------------ university
def _subject(code):
	name, _c, hours, weekly, day, frm, to, room = next(s for s in SUBJECTS if s[1] == code)
	if not frappe.db.exists("Subject", name):
		_insert({"doctype": "Subject", "subject_name": name, "subject_code": code, "credit_hours": hours, "is_elective": 0})
	if not frappe.db.exists("Course Offering", {"subject": name, "academic_year": _year_name(), "grade_level": GRADE_ID["Year 1"]}):
		_insert({"doctype": "Course Offering", "subject": name, "academic_year": _year_name(), "term_name": "Term 1", "status": "Open", "grade_level": GRADE_ID["Year 1"],
			"capacity": 40, "weekly_hours": weekly, "schedule": [{"day": day, "from_time": frm, "to_time": to, "room": room}]})


def _registration(key):
	student = _student_id(STUDENTS[key][0])
	if frappe.db.exists("Course Registration", {"student": student, "academic_year": _year_name(), "term_name": "Term 1", "status": ["!=", "Cancelled"]}):
		return
	items = [{"course_offering": frappe.db.get_value("Course Offering", {"subject": s[0], "academic_year": _year_name(), "grade_level": GRADE_ID["Year 1"]}, "name")} for s in SUBJECTS]
	_insert({"doctype": "Course Registration", "student": student, "academic_year": _year_name(), "term_name": "Term 1", "status": "Draft", "items": items}).confirm()


# ------------------------------------------------------------------ fees
def _structure(grade):
	tuition, books, uniform, bus, acts, inst, interval, down, credit = FEES[grade]
	name = f"{_year_name()} {grade} Fees"
	if frappe.db.exists("Fee Structure", name):
		return
	items = [{"fee_category": c, "amount": a} for c, a in (("Tuition", tuition), ("Books", books), ("Uniform", uniform), ("Bus", bus), ("Activities", acts)) if a]
	_insert({"doctype": "Fee Structure", "structure_name": name, "academic_year": _year_name(), "grade_level": GRADE_ID[grade], "active": 1, "installments": inst,
		"interval_months": interval, "down_payment_pct": down, "credit_hour_fee": credit, "items": items})


def _students_for_fees():
	"""Every demo student by name, in a fixed order."""
	return [v[0] for v in STUDENTS.values()] + [a[0] for a in APPLICATIONS if a[6] == "Enrolled"]


def _fee(student_name):
	student = _student_id(student_name)
	if not student:
		frappe.throw(f"Student {student_name} does not exist yet")
	if frappe.db.exists("Student Fee", {"student": student, "academic_year": _year_name(), "status": ["!=", "Cancelled"]}):
		return
	fee = _insert({"doctype": "Student Fee", "naming_series": "FEE-.YYYY.-.#####", "student": student, "academic_year": _year_name(), "status": "Draft",
		"posting_date": nowdate(), "first_due_date": add_months(nowdate(), 1)})
	reg = frappe.db.get_value("Course Registration", {"student": student, "academic_year": _year_name(), "status": "Confirmed"}, "name")
	if reg:
		fee.add_credit_hours(reg)
	fee.confirm()


def _payment(student_name):
	"""The down payment of the fee, received in cash through the app's own method (a few families have not paid yet)."""
	key = next((k for k, v in STUDENTS.items() if v[0] == student_name), student_name)
	if key not in STUDENT_SECTION_FEES_PAID:
		return
	student = _student_id(student_name)
	name = frappe.db.get_value("Student Fee", {"student": student, "academic_year": _year_name(), "status": "Invoiced"}, "name")
	if not name:
		return
	ref = f"DEMO-DOWN-{name}"
	if frappe.db.exists("Payment Entry", {"reference_no": ref, "docstatus": 1}):
		return
	fee = frappe.get_doc("Student Fee", name)
	out = flt(frappe.db.get_value("Sales Invoice", fee.sales_invoice, "outstanding_amount"))
	amount = min(flt(fee.down_payment) or flt(fee.total) * 0.25, out)
	if amount > 0:
		fee.receive_payment(_mode(_company()), amount, reference=ref)


# ------------------------------------------------------------------ attendance
def _school_days():
	d, out = getdate(nowdate()), []
	while len(out) < ATTENDANCE_DAYS:
		if d.weekday() not in (4, 5):  # Friday and Saturday are the weekend
			out.append(d)
		d = add_days(d, -1)
	return out


def _attendance(i):
	grade, sec, _cap, _room = SECTIONS[int(i)]
	section = _section_id(grade, sec)
	students = frappe.get_all("Student", filters={"section": section, "status": "Active"}, fields=["name", "student_name"], order_by="student_name")
	if not students:
		return
	emps = _employees()
	for n, day in enumerate(_school_days()):
		if frappe.db.exists("Class Attendance", {"attendance_date": day, "section": section}):
			continue
		rows = []
		for k, s in enumerate(students):
			status = "Present"
			if s.student_name.startswith("Youssef") and n % 3 != 2:
				status = "Absent"  # a pattern of absences, so the absence alert and attendance report have something to show
			elif (n + k) % 7 == 3:
				status = "Late"
			elif (n * 3 + k) % 11 == 5:
				status = "Absent"
			rows.append({"student": s.name, "student_name": s.student_name, "status": status})
		_insert({"doctype": "Class Attendance", "naming_series": "ATT-.YYYY.-.#####", "attendance_date": day, "section": section,
			"taken_by": emps[int(i) % len(emps)] if emps else None, "students": rows})


def _idx(seq):
	return [str(i) for i in range(len(seq))]


STEPS = [
	("Settings", _settings, [1]),
	("Fee categories", _categories, [1]),
	("Institutions", _institution, [i[0] for i in INSTITUTIONS]),
	("Stages", _stage, [s[0] for s in STAGES]),
	("Faculty and department", _faculty, [1]),
	("Academic year", _year, [1]),
	("Grade levels", _grade, [g[0] for g in GRADES]),
	("Class sections", _section, _idx(SECTIONS)),
	("Scholarship", _scholarship, [1]),
	("Guardians", _guardian, list(GUARDIANS)),
	("Students", _student, list(STUDENTS)),
	("Admission applications", _application, _idx(APPLICATIONS)),
	("Subjects and course offerings", _subject, [s[1] for s in SUBJECTS]),
	("Course registrations", _registration, UNI_REGISTRATIONS),
	("Fee structures", _structure, list(FEES)),
	("Student fees (invoiced)", _fee, _students_for_fees()),
	("Fee payments", _payment, _students_for_fees()),
	("Class attendance", _attendance, _idx(SECTIONS)),
]


def run():
	_say("Education demo data")
	failed_any = False
	for label, fn, items in STEPS:
		done, failed = run_each(items, fn, f"Demo education: {label}")
		failed_any = failed_any or bool(failed)
		_say(f"  {label}: {len(done)} ok, {len(failed)} failed")
	if failed_any:
		_say("Some steps failed. Open Error Log (titles start with 'Demo education') and send me the errors.")
	else:
		_say("Done. Open the Education workspace: class strength, fee collection, fees due and attendance summary are filled.")
