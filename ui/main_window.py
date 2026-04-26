import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from core.interfaces import IView, IFileSystemObserver
from core.state import AppState
from services.file_service import FileService, CreateFolderOperation, CopyOperation, MoveOperation, DeleteOperation, RenameOperation
from ui.forms import CreateFolderForm, RenameForm, DeleteConfirmForm, PropertiesForm, AboutForm

class FileManagerApp(tk.Tk, IView, IFileSystemObserver):
    """Основное окно файлового менеджера в стиле Windows Explorer."""
    def __init__(self):
        super().__init__()
        self.state = AppState()
        self.file_service = FileService()
        self.file_service.add_observer(self)
        
        self.title("Проводник (File Manager)")
        self.geometry("1100x700")
        
        self.setup_ui()
        self.load_directory(self.state.current_path)

    def setup_ui(self):
        # Используем нативную тему Windows, если она доступна
        style = ttk.Style(self)
        if 'vista' in style.theme_names():
            style.theme_use('vista')
        elif 'winnative' in style.theme_names():
            style.theme_use('winnative')
            
        # Улучшение дизайна Treeview
        style.configure("Treeview", font=('Segoe UI', 10), rowheight=25)
        style.configure("Treeview.Heading", font=('Segoe UI', 10, 'bold'))
        style.map('Treeview', background=[('selected', '#0078D7')], foreground=[('selected', 'white')])
            
        # Верхняя панель (Адресная строка и кнопки навигации)
        top_frame = tk.Frame(self, padx=5, pady=5, bg="#f0f0f0")
        top_frame.pack(fill=tk.X, side=tk.TOP)
        
        ttk.Button(top_frame, text="Вверх \u2191", width=10, command=self.go_up).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="Обновить \u27F3", width=12, command=self.refresh).pack(side=tk.LEFT, padx=(0, 5))
        
        self.path_entry = ttk.Entry(top_frame)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.path_entry.bind('<Return>', lambda e: self.load_directory(self.path_entry.get()))
        
        self.search_entry = ttk.Entry(top_frame, width=30)
        self.search_entry.insert(0, "Поиск...")
        self.search_entry.bind("<FocusIn>", lambda e: self.search_entry.delete(0, tk.END) if self.search_entry.get() == "Поиск..." else None)
        self.search_entry.bind("<FocusOut>", lambda e: self.search_entry.insert(0, "Поиск...") if not self.search_entry.get() else None)
        self.search_entry.bind('<Return>', lambda e: self.cmd_search())
        self.search_entry.pack(side=tk.RIGHT)

        # Панель инструментов (Действия)
        actions_frame = tk.Frame(self, padx=5, pady=2)
        actions_frame.pack(fill=tk.X, side=tk.TOP)
        
        ttk.Button(actions_frame, text="Создать папку", command=self.cmd_mkdir).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions_frame, text="Копировать", command=self.cmd_copy).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions_frame, text="Переместить", command=self.cmd_move).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions_frame, text="Удалить", command=self.cmd_delete).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions_frame, text="Переименовать", command=self.cmd_rename).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions_frame, text="Свойства", command=self.cmd_properties).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(actions_frame, text="Справка", command=self.cmd_about).pack(side=tk.RIGHT, padx=2)
        
        # Основная область: Боковая панель + Список файлов
        self.paned_window = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Боковая панель (Быстрый доступ)
        self.sidebar_tree = ttk.Treeview(self.paned_window, show="tree")
        self.paned_window.add(self.sidebar_tree, weight=1)
        self._populate_sidebar()
        self.sidebar_tree.bind('<<TreeviewSelect>>', self.on_sidebar_select)
        
        # Область списка файлов
        main_area = tk.Frame(self.paned_window)
        self.paned_window.add(main_area, weight=4)
        
        # Treeview
        columns = ("Name", "Date", "Type", "Size")
        self.tree = ttk.Treeview(main_area, columns=columns, show="headings", selectmode="extended")
        
        self.tree.heading("Name", text="Имя")
        self.tree.heading("Date", text="Дата изменения")
        self.tree.heading("Type", text="Тип")
        self.tree.heading("Size", text="Размер")
        
        self.tree.column("Name", width=350, minwidth=150)
        self.tree.column("Date", width=150, minwidth=100)
        self.tree.column("Type", width=120, minwidth=80)
        self.tree.column("Size", width=100, minwidth=80, anchor=tk.E)
        
        scrollbar = ttk.Scrollbar(main_area, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.tree.bind('<Double-1>', self.on_double_click)
        self.tree.bind("<Button-3>", self.show_context_menu)
        
        # Контекстное меню
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Открыть", command=self.cmd_open)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Копировать", command=self.cmd_copy)
        self.context_menu.add_command(label="Переместить", command=self.cmd_move)
        self.context_menu.add_command(label="Удалить", command=self.cmd_delete)
        self.context_menu.add_command(label="Переименовать", command=self.cmd_rename)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Свойства", command=self.cmd_properties)
        
        # Строка состояния
        status_frame = tk.Frame(self)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var = tk.StringVar(value="Готово")
        self.status_files_var = tk.StringVar(value="Элементов: 0")
        self.status_selected_var = tk.StringVar(value="")
        
        ttk.Label(status_frame, textvariable=self.status_var).pack(side=tk.LEFT, padx=10, pady=2)
        ttk.Label(status_frame, textvariable=self.status_selected_var).pack(side=tk.RIGHT, padx=10, pady=2)
        ttk.Label(status_frame, textvariable=self.status_files_var).pack(side=tk.RIGHT, padx=10, pady=2)

    def _populate_sidebar(self):
        paths = [
            ("Рабочий стол", os.path.expanduser("~/Desktop")),
            ("Документы", os.path.expanduser("~/Documents")),
            ("Загрузки", os.path.expanduser("~/Downloads")),
            ("Пользователь", os.path.expanduser("~")),
        ]
        quick_id = self.sidebar_tree.insert("", "end", text="Быстрый доступ", open=True)
        for name, path in paths:
            if os.path.exists(path):
                self.sidebar_tree.insert(quick_id, "end", text=name, values=(path,))
                
        if os.name == 'nt':
            drives_id = self.sidebar_tree.insert("", "end", text="Этот компьютер", open=True)
            import string
            from ctypes import windll
            bitmask = windll.kernel32.GetLogicalDrives()
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    drive_path = f"{letter}:\\"
                    self.sidebar_tree.insert(drives_id, "end", text=f"Локальный диск ({letter}:)", values=(drive_path,))
                bitmask >>= 1
                
    def on_sidebar_select(self, event):
        selected = self.sidebar_tree.selection()
        if not selected: return
        item = self.sidebar_tree.item(selected[0])
        values = item.get("values")
        if values:
            path = values[0]
            if os.path.exists(path):
                self.load_directory(path)

    def show_error(self, message: str):
        messagebox.showerror("Ошибка", message, parent=self)
        
    def show_info(self, message: str):
        messagebox.showinfo("Информация", message, parent=self)

    # --- Реализация IFileSystemObserver ---
    def on_directory_changed(self, new_path: str):
        if self.state.current_path == new_path or self.state.current_path == os.path.dirname(new_path):
            self.refresh()

    # --- Логика навигации ---
    def load_directory(self, path: str):
        if not os.path.exists(path) or not os.path.isdir(path):
            self.show_error(f"Каталог не найден:\n{path}")
            return
            
        self.state.current_path = os.path.abspath(path)
        self.path_entry.delete(0, tk.END)
        self.path_entry.insert(0, self.state.current_path)
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        try:
            dirs, files = self.file_service.get_directory_contents(self.state.current_path)
        except PermissionError:
            self.show_error("Отказано в доступе")
            return
            
        self.tree.tag_configure('evenrow', background='#f9f9f9')
        self.tree.tag_configure('oddrow', background='#ffffff')
        
        count = 0
        for d in dirs:
            info = self.file_service.get_file_info(d.path)
            tag = 'evenrow' if count % 2 == 0 else 'oddrow'
            self.tree.insert("", "end", text=d.path, values=(f"\ud83d\udcc1 {d.name}", info['modified'], "Папка с файлами", ""), tags=(tag,))
            count += 1
            
        for f in files:
            info = self.file_service.get_file_info(f.path)
            ext = info['ext'].upper() or "ФАЙЛ"
            tag = 'evenrow' if count % 2 == 0 else 'oddrow'
            self.tree.insert("", "end", text=f.path, values=(f"\ud83d\udcc4 {f.name}", info['modified'], f"{ext} файл", info['size_str']), tags=(tag,))
            count += 1
            
        self.status_var.set("Готово")
        self.status_files_var.set(f"Элементов: {count}")
        self.status_selected_var.set("")
            
    def go_up(self):
        parent = os.path.dirname(self.state.current_path)
        self.load_directory(parent)
        
    def refresh(self):
        self.load_directory(self.state.current_path)
        
    def get_selected_path(self):
        selected = self.tree.selection()
        if not selected: return None
        return self.tree.item(selected[0], "text")
        
    def on_select(self, event):
        selected = self.tree.selection()
        count = len(selected)
        if count == 0:
            self.status_selected_var.set("")
            return
        
        self.status_selected_var.set(f"Выбрано элементов: {count}")
            
    def on_double_click(self, event):
        self.cmd_open()
            
    def cmd_open(self):
        path = self.get_selected_path()
        if not path: return
        
        if os.path.isdir(path):
            self.load_directory(path)
        else:
            try:
                os.startfile(path)
            except AttributeError:
                import subprocess, sys
                opener = "open" if sys.platform == "darwin" else "xdg-open"
                subprocess.call([opener, path])
            except Exception as e:
                self.show_error(f"Не удалось открыть файл:\n{e}")

    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.tk_popup(event.x_root, event.y_root)

    # --- Команды ---
    def cmd_mkdir(self):
        CreateFolderForm(self, self.state, self.file_service)
        
    def cmd_copy(self):
        path = self.get_selected_path()
        if not path: return
        dest = filedialog.askdirectory(title="Выберите папку назначения", parent=self)
        if dest:
            try:
                op = CopyOperation(path, dest)
                self.file_service.execute_operation(op, notify_path=dest)
            except Exception as e:
                self.show_error(f"Ошибка копирования: {str(e)}")
                
    def cmd_move(self):
        path = self.get_selected_path()
        if not path: return
        dest = filedialog.askdirectory(title="Выберите папку назначения", parent=self)
        if dest:
            try:
                op = MoveOperation(path, dest)
                self.file_service.execute_operation(op, notify_path=self.state.current_path)
            except Exception as e:
                self.show_error(f"Ошибка перемещения: {str(e)}")
                
    def cmd_delete(self):
        selected = self.tree.selection()
        if not selected: return
        
        paths = [self.tree.item(item_id, "text") for item_id in selected]
        DeleteConfirmForm(self, self.state, self.file_service, paths)
                
    def cmd_rename(self):
        path = self.get_selected_path()
        if not path: return
        
        RenameForm(self, self.state, self.file_service, path)

    def cmd_properties(self):
        path = self.get_selected_path()
        if not path: return
        info = self.file_service.get_file_info(path)
        PropertiesForm(self, path, info)
        
    def cmd_about(self):
        AboutForm(self)

    def cmd_search(self):
        query = self.search_entry.get().lower()
        if not query or query == "поиск...": 
            return
            
        self.status_var.set("Поиск...")
        self.update_idletasks()
        
        def on_search_done(results):
            self.after(0, lambda: self._on_search_done_ui(results))
            
        self.file_service.search_async(self.state.current_path, query, on_search_done)
        
    def _on_search_done_ui(self, results):
        self.status_var.set("Готово")
        
        # Очистить список и вывести результаты
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        self.tree.tag_configure('evenrow', background='#f9f9f9')
        self.tree.tag_configure('oddrow', background='#ffffff')
        
        count = 0
        for path in results:
            try:
                info = self.file_service.get_file_info(path)
                is_dir = os.path.isdir(path)
                icon = "\ud83d\udcc1" if is_dir else "\ud83d\udcc4"
                ext = "Папка с файлами" if is_dir else f"{info['ext'].upper() or 'ФАЙЛ'} файл"
                
                tag = 'evenrow' if count % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", text=path, values=(f"{icon} {info['name']}", info['modified'], ext, info['size_str']), tags=(tag,))
                count += 1
            except Exception:
                pass
                
        self.status_files_var.set(f"Найдено: {count}")
