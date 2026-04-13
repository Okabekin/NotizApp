import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import sys
import threading
import keyboard

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notizen.json")

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"notizen": "", "todos": []}

def save_data(notizen_text, todos):
    data = {"notizen": notizen_text, "todos": todos}
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

class NotizApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Notizen & Todos")
        self.root.geometry("420x500")
        self.root.resizable(True, True)
        self.root.configure(bg="#1e1e2e")

        self.data = load_data()
        self._build_ui()
        self._load_data()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Control-s>", lambda e: self._save())
        self.root.bind("<Escape>", lambda e: self._on_close())

        # Fenster zentrieren
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#1e1e2e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#313244", foreground="#cdd6f4",
                        padding=[12, 6], font=("Segoe UI", 10))
        style.map("TNotebook.Tab",
                  background=[("selected", "#89b4fa")],
                  foreground=[("selected", "#1e1e2e")])

        # Titelleiste
        header = tk.Frame(self.root, bg="#181825", pady=8)
        header.pack(fill=tk.X)
        tk.Label(header, text="Notizen & Todos", bg="#181825", fg="#cdd6f4",
                 font=("Segoe UI", 13, "bold")).pack()
        tk.Label(header, text="Strg+S speichern  •  Esc schließen", bg="#181825",
                 fg="#585b70", font=("Segoe UI", 8)).pack()

        # Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(8, 0))

        # --- Notizen Tab ---
        notiz_frame = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(notiz_frame, text="  Notizen  ")

        self.notiz_text = tk.Text(notiz_frame, bg="#313244", fg="#cdd6f4",
                                   insertbackground="#cdd6f4", relief=tk.FLAT,
                                   font=("Consolas", 11), padx=10, pady=10,
                                   wrap=tk.WORD, undo=True)
        notiz_scroll = tk.Scrollbar(notiz_frame, command=self.notiz_text.yview,
                                     bg="#45475a", troughcolor="#313244")
        self.notiz_text.configure(yscrollcommand=notiz_scroll.set)
        notiz_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.notiz_text.pack(fill=tk.BOTH, expand=True)

        # --- Todos Tab ---
        todo_frame = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(todo_frame, text="  Todos  ")

        # Eingabe
        entry_frame = tk.Frame(todo_frame, bg="#1e1e2e", pady=8)
        entry_frame.pack(fill=tk.X, padx=10)

        self.todo_entry = tk.Entry(entry_frame, bg="#313244", fg="#cdd6f4",
                                    insertbackground="#cdd6f4", relief=tk.FLAT,
                                    font=("Segoe UI", 11))
        self.todo_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        self.todo_entry.bind("<Return>", lambda e: self._add_todo())

        add_btn = tk.Button(entry_frame, text="+", bg="#89b4fa", fg="#1e1e2e",
                            relief=tk.FLAT, font=("Segoe UI", 13, "bold"),
                            width=3, cursor="hand2", command=self._add_todo)
        add_btn.pack(side=tk.LEFT)

        # Liste
        list_frame = tk.Frame(todo_frame, bg="#1e1e2e")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))

        self.todo_canvas = tk.Canvas(list_frame, bg="#1e1e2e", highlightthickness=0)
        todo_scroll = tk.Scrollbar(list_frame, command=self.todo_canvas.yview,
                                    bg="#45475a", troughcolor="#313244")
        self.todo_canvas.configure(yscrollcommand=todo_scroll.set)
        todo_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.todo_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.todo_inner = tk.Frame(self.todo_canvas, bg="#1e1e2e")
        self.todo_canvas_window = self.todo_canvas.create_window(
            (0, 0), window=self.todo_inner, anchor="nw")

        self.todo_inner.bind("<Configure>", self._update_scroll_region)
        self.todo_canvas.bind("<Configure>", self._update_canvas_width)
        self.todo_canvas.bind("<MouseWheel>", self._on_mousewheel)

        # Speichern-Button
        save_btn = tk.Button(self.root, text="Speichern  (Strg+S)", bg="#a6e3a1",
                              fg="#1e1e2e", relief=tk.FLAT, font=("Segoe UI", 10, "bold"),
                              pady=8, cursor="hand2", command=self._save)
        save_btn.pack(fill=tk.X, padx=10, pady=10)

        self.todos = []  # list of {"text": str, "done": bool, "var": BooleanVar}

    def _update_scroll_region(self, event=None):
        self.todo_canvas.configure(scrollregion=self.todo_canvas.bbox("all"))

    def _update_canvas_width(self, event):
        self.todo_canvas.itemconfig(self.todo_canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.todo_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _load_data(self):
        self.notiz_text.insert("1.0", self.data.get("notizen", ""))
        for todo in self.data.get("todos", []):
            self._add_todo_item(todo["text"], todo.get("done", False))

    def _add_todo(self):
        text = self.todo_entry.get().strip()
        if not text:
            return
        self._add_todo_item(text, False)
        self.todo_entry.delete(0, tk.END)
        self._save()

    def _add_todo_item(self, text, done):
        var = tk.BooleanVar(value=done)
        row = tk.Frame(self.todo_inner, bg="#313244", pady=4, padx=8)
        row.pack(fill=tk.X, pady=2)

        cb = tk.Checkbutton(row, variable=var, bg="#313244", activebackground="#45475a",
                             fg="#cdd6f4", selectcolor="#45475a",
                             command=lambda: self._on_check(label, var))
        cb.pack(side=tk.LEFT)

        label = tk.Label(row, text=text, bg="#313244", fg="#cdd6f4",
                          font=("Segoe UI", 10), anchor="w", wraplength=280)
        label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        if done:
            label.configure(fg="#585b70", font=("Segoe UI", 10, "overstrike"))

        del_btn = tk.Button(row, text="✕", bg="#f38ba8", fg="#1e1e2e",
                             relief=tk.FLAT, font=("Segoe UI", 9, "bold"),
                             cursor="hand2",
                             command=lambda r=row, i=len(self.todos): self._delete_todo(r, i))
        del_btn.pack(side=tk.RIGHT)

        todo_data = {"text": text, "done": done, "var": var, "row": row, "label": label}
        # Fix delete button closure
        idx = len(self.todos)
        del_btn.configure(command=lambda r=row, d=todo_data: self._delete_todo_item(r, d))
        self.todos.append(todo_data)

    def _on_check(self, label, var):
        if var.get():
            label.configure(fg="#585b70", font=("Segoe UI", 10, "overstrike"))
        else:
            label.configure(fg="#cdd6f4", font=("Segoe UI", 10))
        self._save()

    def _delete_todo_item(self, row, todo_data):
        row.destroy()
        if todo_data in self.todos:
            self.todos.remove(todo_data)
        self._save()

    def _collect_todos(self):
        return [{"text": t["text"], "done": t["var"].get()} for t in self.todos
                if t["row"].winfo_exists()]

    def _save(self):
        notizen = self.notiz_text.get("1.0", tk.END).rstrip("\n")
        todos = self._collect_todos()
        save_data(notizen, todos)
        # Kurze visuelle Rückmeldung im Titel
        self.root.title("Notizen & Todos  ✓ gespeichert")
        self.root.after(1500, lambda: self.root.title("Notizen & Todos"))

    def _on_close(self):
        self._save()
        self.root.withdraw()

    def show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def run(self):
        self.root.mainloop()


def main():
    app = NotizApp()

    def hotkey_handler():
        app.root.after(0, app.show)

    keyboard.add_hotkey("ctrl+shift+n", hotkey_handler, suppress=False)

    print("NotizApp läuft. Strg+Shift+N drücken zum Öffnen.")
    app.run()
    keyboard.unhook_all()


if __name__ == "__main__":
    main()
