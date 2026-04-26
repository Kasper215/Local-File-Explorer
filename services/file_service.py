import os
import shutil
import datetime
import threading
from typing import List, Tuple, Callable

from core.entities import FolderEntity, FileEntity
from core.interfaces import IFileOperation, IFileSystemObserver

class CreateFolderOperation(IFileOperation):
    def __init__(self, parent_path: str, name: str):
        self.parent_path = parent_path
        self.name = name
        
    def execute(self) -> bool:
        invalid_chars = '<>:"/\\|?*'
        if any(char in invalid_chars for char in self.name):
            raise ValueError("Имя папки содержит недопустимые символы")
            
        new_path = os.path.join(self.parent_path, self.name)
        if os.path.exists(new_path):
            raise FileExistsError("Папка с таким именем уже существует")
        os.mkdir(new_path)
        return True

class CopyOperation(IFileOperation):
    def __init__(self, source_path: str, dest_dir: str):
        self.source_path = source_path
        self.dest_dir = dest_dir
        
    def execute(self) -> bool:
        name = os.path.basename(self.source_path)
        dest_path = os.path.join(self.dest_dir, name)
        if os.path.isdir(self.source_path):
            shutil.copytree(self.source_path, dest_path)
        else:
            shutil.copy2(self.source_path, dest_path)
        return True

class MoveOperation(IFileOperation):
    def __init__(self, source_path: str, dest_dir: str):
        self.source_path = source_path
        self.dest_dir = dest_dir
        
    def execute(self) -> bool:
        shutil.move(self.source_path, self.dest_dir)
        return True

class DeleteOperation(IFileOperation):
    def __init__(self, path: str):
        self.path = path
        
    def execute(self) -> bool:
        if os.path.isdir(self.path):
            shutil.rmtree(self.path)
        else:
            os.remove(self.path)
        return True

class RenameOperation(IFileOperation):
    def __init__(self, path: str, new_name: str):
        self.path = path
        self.new_name = new_name
        
    def execute(self) -> bool:
        invalid_chars = '<>:"/\\|?*'
        if any(char in invalid_chars for char in self.new_name):
            raise ValueError("Имя содержит недопустимые символы")
            
        new_path = os.path.join(os.path.dirname(self.path), self.new_name)
        if os.path.exists(new_path):
            raise FileExistsError("Элемент с таким именем уже существует")
        os.rename(self.path, new_path)
        return True

class FileService:
    """Сервис для работы с файловой системой, инкапсулирует бизнес-логику."""
    def __init__(self):
        self._observers: List[IFileSystemObserver] = []

    def add_observer(self, observer: IFileSystemObserver):
        """Добавляет наблюдателя за файловой системой."""
        if observer not in self._observers:
            self._observers.append(observer)

    def notify_observers(self, path: str):
        """Уведомляет всех наблюдателей об изменении в каталоге."""
        for observer in self._observers:
            observer.on_directory_changed(path)

    def execute_operation(self, operation: IFileOperation, notify_path: str = None) -> bool:
        """Выполняет операцию и при успехе уведомляет наблюдателей."""
        result = operation.execute()
        if result and notify_path:
            self.notify_observers(notify_path)
        return result

    @staticmethod
    def get_directory_contents(path: str) -> Tuple[List[FolderEntity], List[FileEntity]]:
        """Возвращает списки папок и файлов в указанной директории."""
        items = os.listdir(path)
        dirs = []
        files = []
        
        for item_name in items:
            full_path = os.path.join(path, item_name)
            if os.path.isdir(full_path):
                dirs.append(FolderEntity(full_path))
            else:
                files.append(FileEntity(full_path))
                
        # Сортировка по имени (регистронезависимо)
        dirs.sort(key=lambda x: x.name.lower())
        files.sort(key=lambda x: x.name.lower())
        
        return dirs, files

    # Операции теперь выполняются через классы Operation и execute_operation

    @staticmethod
    def get_file_info(path: str) -> dict:
        """Получает расширенную информацию о файле или папке."""
        try:
            name = os.path.basename(path)
            is_dir = os.path.isdir(path)
            ext = "" if is_dir else os.path.splitext(name)[1]
            
            stat = os.stat(path)
            size = 0 if is_dir else stat.st_size
            
            created = datetime.datetime.fromtimestamp(stat.st_ctime).strftime("%d.%m.%Y %H:%M")
            modified = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M")
            
            size_str = "-" if is_dir else f"{size / 1024:.1f} KB"
            
            return {
                "name": name,
                "ext": ext,
                "size": size,
                "size_str": size_str,
                "created": created,
                "modified": modified
            }
        except OSError:
            return {
                "name": os.path.basename(path),
                "ext": "",
                "size": 0,
                "size_str": "-",
                "created": "-",
                "modified": "-"
            }

    @staticmethod
    def search_async(start_path: str, query: str, on_complete: Callable[[List[str]], None]):
        """Асинхронный поиск файлов с возвратом результатов через callback."""
        def do_search():
            results = []
            try:
                for root, dirs, files in os.walk(start_path):
                    for name in files + dirs:
                        if query in name.lower():
                            results.append(os.path.join(root, name))
                            if len(results) > 100:  # Ограничение результатов
                                break
                    if len(results) > 100:
                        break
            except OSError:
                pass # Пропускаем ошибки доступа (например, PermissionError)
                
            on_complete(results)
            
        threading.Thread(target=do_search, daemon=True).start()
