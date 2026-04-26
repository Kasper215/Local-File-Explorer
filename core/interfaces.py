from abc import ABC, abstractmethod

class IFileOperation(ABC):
    """Интерфейс для выполнения файловых операций."""
    @abstractmethod
    def execute(self) -> bool:
        pass

class IView(ABC):
    """Интерфейс представления для взаимодействия с пользователем."""
    @abstractmethod
    def show_error(self, message: str):
        pass
    
    @abstractmethod
    def show_info(self, message: str):
        pass

class IFileSystemObserver(ABC):
    """Интерфейс наблюдателя за изменениями в файловой системе."""
    @abstractmethod
    def on_directory_changed(self, new_path: str):
        pass
