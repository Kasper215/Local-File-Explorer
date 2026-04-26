import os

class AppState:
    """Класс для хранения глобального состояния приложения."""
    def __init__(self):
        self.current_path = os.path.abspath(os.path.expanduser("~"))
