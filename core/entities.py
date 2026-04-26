import os
from abc import ABC, abstractmethod

class FileSystemEntity(ABC):
    """Абстрактный базовый класс для сущностей файловой системы (файлов и папок)."""
    def __init__(self, path: str):
        self.path = path
        
    @property
    @abstractmethod
    def name(self) -> str:
        pass
        
    @property
    @abstractmethod
    def size(self) -> int:
        pass
        
    @property
    @abstractmethod
    def is_directory(self) -> bool:
        pass

class FileEntity(FileSystemEntity):
    """Класс, представляющий файл."""
    @property
    def name(self) -> str:
        return os.path.basename(self.path)
        
    @property
    def size(self) -> int:
        try:
            return os.path.getsize(self.path)
        except OSError:
            return 0
            
    @property
    def is_directory(self) -> bool:
        return False

class FolderEntity(FileSystemEntity):
    """Класс, представляющий папку."""
    @property
    def name(self) -> str:
        return os.path.basename(self.path) or self.path
        
    @property
    def size(self) -> int:
        return 0 # Для папок размер не вычисляется в простом листинге
            
    @property
    def is_directory(self) -> bool:
        return True
