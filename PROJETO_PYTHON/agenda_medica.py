import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime

DB_FILE = "agenda_medica.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS specialties (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialty_id INTEGER NOT NULL,
        FOREIGN KEY (specialty_id) REFERENCES specialties(id) ON DELETE RESTRICT
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        birthdate TEXT
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        date TEXT NOT NULL,  -- YYYY-MM-DD
        time TEXT NOT NULL,  -- HH:MM
        reason TEXT,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE RESTRICT
    );
    """)
    cur.execute("INSERT OR IGNORE INTO specialties (id, name) VALUES (1, 'Clínica Geral'), (2, 'Pediatria'), (3, 'Cardiologia');")
    cur.execute("INSERT OR IGNORE INTO doctors (id, name, specialty_id) VALUES (1, 'Dra. Ana Silva', 1), (2, 'Dr. Carlos Souza', 3);")
    cur.execute("INSERT OR IGNORE INTO patients (id, name, phone, email, birthdate) VALUES (1, 'João Pereira', '81999990000', 'joao@example.com', '1990-05-10');")
    conn.commit()
    conn.close()

def fetch_all(query, params=()):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def execute(query, params=()):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    conn.commit()
    lastrow = cur.lastrowid
    conn.close()
    return lastrow

class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Agenda Médica - Projeto Faculdade")
        self.geometry("900x600")
        self.minsize(800, 500)

        self.create_menus()

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (HomeFrame, PatientsFrame, DoctorsFrame, AppointmentsFrame, HelpFrame):
            frame = F(parent=container, controller=self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("HomeFrame")

    def create_menus(self):
        menubar = tk.Menu(self)

        nav_menu = tk.Menu(menubar, tearoff=0)
        nav_menu.add_command(label="Início", command=lambda: self.show_frame("HomeFrame"))
        nav_menu.add_command(label="Pacientes", command=lambda: self.show_frame("PatientsFrame"))
        nav_menu.add_command(label="Médicos", command=lambda: self.show_frame("DoctorsFrame"))
        nav_menu.add_command(label="Agendamentos", command=lambda: self.show_frame("AppointmentsFrame"))
        menubar.add_cascade(label="Navegação", menu=nav_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Sobre / Créditos", command=lambda: self.show_frame("HelpFrame"))
        help_menu.add_command(label="Documentação (exemplo)", command=self.show_documentation)
        menubar.add_cascade(label="Ajuda", menu=help_menu)

        menubar.add_command(label="Sair", command=self.quit)

        self.config(menu=menubar)

    def show_frame(self, name):
        frame = self.frames[name]
        if hasattr(frame, "refresh"):
            frame.refresh()
        frame.tkraise()

    def show_documentation(self):
        messagebox.showinfo("Documentação", "Projeto exemplo para disciplina de aplicação Rápida em Python.\nFuncionalidades: CRUD pacientes, médicos, agendamentos.\nBanco: SQLite.")

class HomeFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        title = ttk.Label(self, text="Agenda Médica", font=("Segoe UI", 20))
        title.pack(pady=20)
        info = ttk.Label(self, text="Use o menu Navegação para acessar Pacientes, Médicos e Agendamentos.\nDados iniciais foram pré-carregados.", justify="center")
        info.pack(pady=10)

class PatientsFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        header = ttk.Label(self, text="Pacientes", font=("Segoe UI", 16))
        header.pack(pady=10)

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=5)
        ttk.Button(toolbar, text="Novo Paciente", command=self.add_patient).pack(side="left")
        ttk.Button(toolbar, text="Editar Selecionado", command=self.edit_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Excluir Selecionado", command=self.delete_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Atualizar", command=self.refresh).pack(side="right")

        cols = ("cod usuario", "nome", "telefone", "email", "Data de Aniversario")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=150 if c!="id" else 50)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = fetch_all("SELECT id, name, phone, email, birthdate FROM patients ORDER BY name;")
        for r in rows:
            self.tree.insert("", "end", values=(r["id"], r["name"], r["phone"], r["email"], r["birthdate"]))

    def add_patient(self):
        dialog = PatientDialog(self, title="Novo Paciente")
        self.wait_window(dialog.top)
        if dialog.result:
            name, phone, email, birthdate = dialog.result
            execute("INSERT INTO patients (name, phone, email, birthdate) VALUES (?, ?, ?, ?);",
                    (name, phone, email, birthdate))
            self.refresh()

    def edit_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um paciente para editar.")
            return
        item = self.tree.item(sel[0])["values"]
        pid = item[0]
        # fetch data
        row = fetch_all("SELECT * FROM patients WHERE id = ?;", (pid,))
        if not row:
            messagebox.showerror("Erro", "Paciente não encontrado.")
            return
        row = row[0]
        dialog = PatientDialog(self, title="Editar Paciente", data=(row["name"], row["phone"], row["email"], row["birthdate"]))
        self.wait_window(dialog.top)
        if dialog.result:
            name, phone, email, birthdate = dialog.result
            execute("UPDATE patients SET name=?, phone=?, email=?, birthdate=? WHERE id = ?;",
                    (name, phone, email, birthdate, pid))
            self.refresh()

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um paciente para excluir.")
            return
        item = self.tree.item(sel[0])["values"]
        pid, name = item[0], item[1]
        if messagebox.askyesno("Confirmar", f"Excluir paciente {name}? Isso removerá agendamentos associados."):
            try:
                execute("DELETE FROM patients WHERE id = ?;", (pid,))
                self.refresh()
            except sqlite3.IntegrityError as e:
                messagebox.showerror("Erro", f"Não foi possível excluir: {e}")

class PatientDialog:
    def __init__(self, parent, title="Paciente", data=None):
        self.top = tk.Toplevel(parent)
        self.top.transient(parent)
        self.top.grab_set()
        self.top.title(title)
        self.result = None

        ttk.Label(self.top, text="Nome:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.e_name = ttk.Entry(self.top, width=40)
        self.e_name.grid(row=0, column=1, padx=5, pady=5)
        ttk.Label(self.top, text="Telefone:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.e_phone = ttk.Entry(self.top, width=30)
        self.e_phone.grid(row=1, column=1, padx=5, pady=5)
        ttk.Label(self.top, text="Email:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.e_email = ttk.Entry(self.top, width=40)
        self.e_email.grid(row=2, column=1, padx=5, pady=5)
        ttk.Label(self.top, text="Data Nasc (YYYY-MM-DD):").grid(row=3, column=0, sticky="e", padx=5, pady=5)
        self.e_birth = ttk.Entry(self.top, width=20)
        self.e_birth.grid(row=3, column=1, padx=5, pady=5, sticky="w")

        btn_frame = ttk.Frame(self.top)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Salvar", command=self.on_save).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self.top.destroy).pack(side="left", padx=5)

        if data:
            self.e_name.insert(0, data[0])
            self.e_phone.insert(0, data[1] or "")
            self.e_email.insert(0, data[2] or "")
            self.e_birth.insert(0, data[3] or "")

    def on_save(self):
        name = self.e_name.get().strip()
        if not name:
            messagebox.showwarning("Preencher", "Nome é obrigatório.")
            return
        phone = self.e_phone.get().strip()
        email = self.e_email.get().strip()
        birth = self.e_birth.get().strip()
        self.result = (name, phone, email, birth)
        self.top.destroy()

class DoctorsFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        header = ttk.Label(self, text="Médicos", font=("Segoe UI", 16))
        header.pack(pady=10)

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=5)
        ttk.Button(toolbar, text="Novo Médico", command=self.add_doctor).pack(side="left")
        ttk.Button(toolbar, text="Editar Selecionado", command=self.edit_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Excluir Selecionado", command=self.delete_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Gerenciar Especialidades", command=self.manage_specialties).pack(side="left", padx=10)
        ttk.Button(toolbar, text="Atualizar", command=self.refresh).pack(side="right")

        cols = ("cod. medico", "nome", "especialidade")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=200 if c!="id" else 50)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = fetch_all("""
            SELECT d.id, d.name, s.name as specialty
            FROM doctors d JOIN specialties s ON d.specialty_id = s.id
            ORDER BY d.name;
        """)
        for r in rows:
            self.tree.insert("", "end", values=(r["id"], r["name"], r["specialty"]))

    def add_doctor(self):
        dialog = DoctorDialog(self, title="Novo Médico")
        self.wait_window(dialog.top)
        if dialog.result:
            name, specialty_id = dialog.result
            execute("INSERT INTO doctors (name, specialty_id) VALUES (?, ?);", (name, specialty_id))
            self.refresh()

    def edit_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um médico para editar.")
            return
        item = self.tree.item(sel[0])["values"]
        did = item[0]
        row = fetch_all("SELECT * FROM doctors WHERE id = ?;", (did,))
        if not row:
            messagebox.showerror("Erro", "Médico não encontrado.")
            return
        row = row[0]
        dialog = DoctorDialog(self, title="Editar Médico", data=(row["name"], row["specialty_id"] if "specialty_id" in row.keys() else None))
        self.wait_window(dialog.top)
        if dialog.result:
            name, specialty_id = dialog.result
            execute("UPDATE doctors SET name=?, specialty_id=? WHERE id=?;", (name, specialty_id, did))
            self.refresh()

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um médico para excluir.")
            return
        item = self.tree.item(sel[0])["values"]
        did, name = item[0], item[1]
        if messagebox.askyesno("Confirmar", f"Excluir médico {name}?"):
            try:
                execute("DELETE FROM doctors WHERE id = ?;", (did,))
                self.refresh()
            except sqlite3.IntegrityError as e:
                messagebox.showerror("Erro", f"Não foi possível excluir: {e}")

    def manage_specialties(self):
        SpecialtiesDialog(self).show()
        self.refresh()

class DoctorDialog:
    def __init__(self, parent, title="Médico", data=None):
        self.top = tk.Toplevel(parent)
        self.top.transient(parent)
        self.top.grab_set()
        self.top.title(title)
        self.result = None

        ttk.Label(self.top, text="Nome:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.e_name = ttk.Entry(self.top, width=40)
        self.e_name.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.top, text="Especialidade:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.combo_spec = ttk.Combobox(self.top, state="readonly")
        specs = fetch_all("SELECT id, name FROM specialties ORDER BY name;")
        self.spec_map = {s["name"]: s["id"] for s in specs}
        self.combo_spec['values'] = list(self.spec_map.keys()) if self.spec_map else []
        self.combo_spec.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        btn_frame = ttk.Frame(self.top)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Salvar", command=self.on_save).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self.top.destroy).pack(side="left", padx=5)

        if data:
            self.e_name.insert(0, data[0])
            if len(data) > 1 and data[1]:
                for name, sid in self.spec_map.items():
                    if sid == data[1]:
                        self.combo_spec.set(name)
                        break

    def on_save(self):
        name = self.e_name.get().strip()
        if not name:
            messagebox.showwarning("Preencher", "Nome é obrigatório.")
            return
        spec_name = self.combo_spec.get().strip()
        if not spec_name:
            messagebox.showwarning("Preencher", "Escolha uma especialidade.")
            return
        spec_id = self.spec_map[spec_name]
        self.result = (name, spec_id)
        self.top.destroy()

class SpecialtiesDialog:
    def __init__(self, parent):
        self.parent = parent

    def show(self):
        top = tk.Toplevel(self.parent)
        top.title("Gerenciar Especialidades")
        top.geometry("400x300")
        # List
        tree = ttk.Treeview(top, columns=("id", "name"), show="headings")
        tree.heading("id", text="ID")
        tree.heading("name", text="Nome")
        tree.column("id", width=50)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        def refresh():
            for r in tree.get_children():
                tree.delete(r)
            rows = fetch_all("SELECT id, name FROM specialties ORDER BY name;")
            for r in rows:
                tree.insert("", "end", values=(r["id"], r["name"]))

        def add_spec():
            name = simpledialog.askstring("Nova Especialidade", "Nome da especialidade:", parent=top)
            if name:
                try:
                    execute("INSERT INTO specialties (name) VALUES (?);", (name.strip(),))
                    refresh()
                except sqlite3.IntegrityError:
                    messagebox.showerror("Erro", "Especialidade já existe.")

        def del_spec():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Selecionar", "Selecione uma especialidade.")
                return
            item = tree.item(sel[0])["values"]
            sid, name = item[0], item[1]
            if messagebox.askyesno("Confirmar", f"Excluir especialidade {name}?"):
                try:
                    execute("DELETE FROM specialties WHERE id = ?;", (sid,))
                    refresh()
                except sqlite3.IntegrityError as e:
                    messagebox.showerror("Erro", f"Não foi possível excluir: {e}")

        btns = ttk.Frame(top)
        btns.pack(fill="x", padx=10, pady=5)
        ttk.Button(btns, text="Adicionar", command=add_spec).pack(side="left")
        ttk.Button(btns, text="Excluir Selecionada", command=del_spec).pack(side="left", padx=5)
        ttk.Button(btns, text="Fechar", command=top.destroy).pack(side="right")
        refresh()
        top.grab_set()
        top.wait_window()

class AppointmentsFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        header = ttk.Label(self, text="Agendamentos", font=("Segoe UI", 16))
        header.pack(pady=10)

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=5)
        ttk.Button(toolbar, text="Novo Agendamento", command=self.add_appointment).pack(side="left")
        ttk.Button(toolbar, text="Editar Selecionado", command=self.edit_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Excluir Selecionado", command=self.delete_selected).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Atualizar", command=self.refresh).pack(side="right")

        cols = ("cod. agendamento", "data", "horario", "paciente", "medico", "motivo")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=140 if c not in ("id","reason") else 80)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.refresh()

    def refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        rows = fetch_all("""
            SELECT a.id, a.date, a.time, p.name as patient, d.name as doctor, a.reason
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d ON a.doctor_id = d.id
            ORDER BY a.date, a.time;
        """)
        for r in rows:
            self.tree.insert("", "end", values=(r["id"], r["date"], r["time"], r["patient"], r["doctor"], r["reason"]))

    def add_appointment(self):
        dialog = AppointmentDialog(self, title="Novo Agendamento")
        self.wait_window(dialog.top)
        if dialog.result:
            patient_id, doctor_id, date, time, reason = dialog.result
            try:
                execute("INSERT INTO appointments (patient_id, doctor_id, date, time, reason) VALUES (?, ?, ?, ?, ?);",
                        (patient_id, doctor_id, date, time, reason))
                self.refresh()
            except sqlite3.IntegrityError as e:
                messagebox.showerror("Erro", f"Não foi possível agendar: {e}")

    def edit_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um agendamento para editar.")
            return
        item = self.tree.item(sel[0])["values"]
        aid = item[0]
        row = fetch_all("SELECT * FROM appointments WHERE id = ?;", (aid,))
        if not row:
            messagebox.showerror("Erro", "Agendamento não encontrado.")
            return
        r = row[0]
        dialog = AppointmentDialog(self, title="Editar Agendamento", data=(r["patient_id"], r["doctor_id"], r["date"], r["time"], r["reason"]))
        self.wait_window(dialog.top)
        if dialog.result:
            patient_id, doctor_id, date, time, reason = dialog.result
            try:
                execute("UPDATE appointments SET patient_id=?, doctor_id=?, date=?, time=?, reason=? WHERE id=?;",
                        (patient_id, doctor_id, date, time, reason, aid))
                self.refresh()
            except sqlite3.IntegrityError as e:
                messagebox.showerror("Erro", f"Não foi possível atualizar: {e}")

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selecionar", "Selecione um agendamento para excluir.")
            return
        item = self.tree.item(sel[0])["values"]
        aid = item[0]
        if messagebox.askyesno("Confirmar", "Excluir agendamento selecionado?"):
            execute("DELETE FROM appointments WHERE id = ?;", (aid,))
            self.refresh()

class AppointmentDialog:
    def __init__(self, parent, title="Agendamento", data=None):
        self.top = tk.Toplevel(parent)
        self.top.transient(parent)
        self.top.grab_set()
        self.top.title(title)
        self.result = None

        ttk.Label(self.top, text="Paciente:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        patients = fetch_all("SELECT id, name FROM patients ORDER BY name;")
        self.pat_map = {p["name"]: p["id"] for p in patients}
        self.combo_patient = ttk.Combobox(self.top, values=list(self.pat_map.keys()), state="readonly", width=40)
        self.combo_patient.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.top, text="Médico:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        docs = fetch_all("SELECT id, name FROM doctors ORDER BY name;")
        self.doc_map = {d["name"]: d["id"] for d in docs}
        self.combo_doc = ttk.Combobox(self.top, values=list(self.doc_map.keys()), state="readonly", width=40)
        self.combo_doc.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(self.top, text="Data (YYYY-MM-DD):").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.e_date = ttk.Entry(self.top)
        self.e_date.grid(row=2, column=1, padx=5, pady=5, sticky="w")
        ttk.Label(self.top, text="Hora (HH:MM):").grid(row=3, column=0, sticky="e", padx=5, pady=5)
        self.e_time = ttk.Entry(self.top)
        self.e_time.grid(row=3, column=1, padx=5, pady=5, sticky="w")
        ttk.Label(self.top, text="Motivo:").grid(row=4, column=0, sticky="ne", padx=5, pady=5)
        self.e_reason = tk.Text(self.top, width=40, height=4)
        self.e_reason.grid(row=4, column=1, padx=5, pady=5)

        btn_frame = ttk.Frame(self.top)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Salvar", command=self.on_save).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self.top.destroy).pack(side="left", padx=5)

        if data:
            pid, did, date, time, reason = data

            for name, id_ in self.pat_map.items():
                if id_ == pid:
                    self.combo_patient.set(name)
                    break
            for name, id_ in self.doc_map.items():
                if id_ == did:
                    self.combo_doc.set(name)
                    break
            self.e_date.insert(0, date)
            self.e_time.insert(0, time)
            self.e_reason.insert("1.0", reason or "")

    def on_save(self):
        p_name = self.combo_patient.get()
        d_name = self.combo_doc.get()
        if not p_name or not d_name:
            messagebox.showwarning("Preencher", "Paciente e Médico são obrigatórios.")
            return
        date = self.e_date.get().strip()
        time = self.e_time.get().strip()
 
        try:
            datetime.strptime(date, "%Y-%m-%d")
            datetime.strptime(time, "%H:%M")
        except Exception:
            messagebox.showwarning("Formato", "Data ou hora em formato incorreto.")
            return
        reason = self.e_reason.get("1.0", "end").strip()
        patient_id = self.pat_map[p_name]
        doctor_id = self.doc_map[d_name]
        self.result = (patient_id, doctor_id, date, time, reason)
        self.top.destroy()

class HelpFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        header = ttk.Label(self, text="Ajuda / Créditos", font=("Segoe UI", 16))
        header.pack(pady=10)
        text = ("Projeto: Agenda Médica\n\n"
                "Funcionalidades incluídas:\n"
                "- Cadastro de pacientes e médicos\n"
                "- Gerenciamento de especialidades\n"
                "- Agendamento com ligação entre pacientes e médicos\n"
                "- Exclusão em cascata para pacientes (apaga agendamentos)\n\n"
                "Aluno: José Lucas Wesllen Oliveira Ralf\n"
                "RA: 201751167003")
               
        lbl = ttk.Label(self, text=text, justify="left")
        lbl.pack(padx=10, pady=10, anchor="w")

if __name__ == "__main__":
    init_db()
    app = MainApp()
    app.mainloop()