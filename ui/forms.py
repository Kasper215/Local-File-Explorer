import os
import tkinter as tk
from tkinter import ttk

from services.file_service import CreateFolderOperation, RenameOperation, DeleteOperation

class CreateFolderForm(tk.Toplevel):
    """Окно создания новой папки."""
    def __init__(self, parent, state, file_service):
        super().__init__(parent)
        self.parent = parent
        self.state = state
        self.file_service = file_service
        
        self.title("Создать папку")
        self.geometry("300x120")
        
        tk.Label(self, text="Имя папки:").pack(pady=10)
        self.entry = ttk.Entry(self)
        self.entry.pack(pady=5, fill=tk.X, padx=20)
        self.entry.focus()
        
        ttk.Button(self, text="Создать", command=self.on_create).pack(pady=10)
        self.transient(parent)
        self.grab_set()
        
    def on_create(self):
        name = self.entry.get()
        if not name: return
        try:
            op = CreateFolderOperation(self.state.current_path, name)
            self.file_service.execute_operation(op, notify_path=self.state.current_path)
            self.destroy()
        except Exception as e:
            self.parent.show_error(f"Ошибка: {str(e)}")

class RenameForm(tk.Toplevel):
    """Окно переименования файла или папки."""
    def __init__(self, parent, state, file_service, target_path):
        super().__init__(parent)
        self.parent = parent
        self.state = state
        self.file_service = file_service
        self.target_path = target_path
        
        self.title("Переименовать")
        self.geometry("350x150")
        
        tk.Label(self, text=f"Текущее имя: {os.path.basename(target_path)}").pack(pady=10)
        tk.Label(self, text="Новое имя:").pack()
        self.entry = ttk.Entry(self)
        self.entry.pack(pady=5, fill=tk.X, padx=20)
        self.entry.focus()
        
        ttk.Button(self, text="Переименовать", command=self.on_rename).pack(pady=10)
        self.transient(parent)
        self.grab_set()
        
    def on_rename(self):
        name = self.entry.get()
        if not name: return
        try:
            op = RenameOperation(self.target_path, name)
            self.file_service.execute_operation(op, notify_path=self.state.current_path)
            self.destroy()
        except Exception as e:
            self.parent.show_error(f"Ошибка: {str(e)}")

class DeleteConfirmForm(tk.Toplevel):
    """Окно подтверждения удаления."""
    def __init__(self, parent, state, file_service, target_paths):
        super().__init__(parent)
        self.parent = parent
        self.state = state
        self.file_service = file_service
        self.target_paths = target_paths
        
        self.title("Подтверждение удаления")
        self.geometry("350x150")
        
        count = len(target_paths)
        msg = f"Вы уверены, что хотите удалить выбранные элементы ({count} шт.)?"
        tk.Label(self, text=msg, wraplength=300).pack(pady=20)
        
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="Удалить", command=self.on_delete).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side=tk.LEFT, padx=10)
        
        self.transient(parent)
        self.grab_set()
        
    def on_delete(self):
        try:
            for path in self.target_paths:
                op = DeleteOperation(path)
                self.file_service.execute_operation(op, notify_path=self.state.current_path)
            self.destroy()
        except Exception as e:
            self.parent.show_error(f"Ошибка удаления: {str(e)}")

class PropertiesForm(tk.Toplevel):
    """Окно свойств файла или папки."""
    def __init__(self, parent, path, info):
        super().__init__(parent)
        self.title("Свойства")
        self.geometry("300x250")
        
        name = os.path.basename(path)
        is_dir = os.path.isdir(path)
        item_type = "Папка с файлами" if is_dir else f"Файл {info.get('ext', '')}".strip()
        
        frame = tk.Frame(self, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)
        
        labels = [
            ("Имя:", name),
            ("Тип:", item_type),
            ("Расположение:", os.path.dirname(path)),
            ("Размер:", info.get('size_str', '-')),
            ("Создан:", info.get('created', '-')),
            ("Изменен:", info.get('modified', '-'))
        ]
        
        for i, (lbl_text, val_text) in enumerate(labels):
            tk.Label(frame, text=lbl_text, anchor="e", width=15).grid(row=i, column=0, sticky="e", pady=2, padx=5)
            val = ttk.Entry(frame, state="readonly")
            val.grid(row=i, column=1, sticky="ew", pady=2)
            val.config(state=tk.NORMAL)
            val.insert(0, str(val_text))
            val.config(state="readonly")
            
        frame.columnconfigure(1, weight=1)
        
        ttk.Button(self, text="ОК", command=self.destroy).pack(pady=10)
        
        self.transient(parent)
        self.grab_set()

class AboutForm(tk.Toplevel):
    """Окно информации о программе."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("О программе")
        self.geometry("300x150")
        
        tk.Label(self, text="Проводник (Local File Explorer)", font=("Segoe UI", 12, "bold")).pack(pady=(20, 5))
        tk.Label(self, text="Версия 1.0").pack()
        tk.Label(self, text="Разработано в рамках учебного проекта.").pack(pady=10)
        
        ttk.Button(self, text="Закрыть", command=self.destroy).pack(pady=5)
        
        self.transient(parent)
        self.grab_set()
