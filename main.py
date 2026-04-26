import sys
import os

# Добавляем текущую директорию в PYTHONPATH для корректного импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import FileManagerApp

if __name__ == "__main__":
    try:
        app = FileManagerApp()
        app.mainloop()
    except KeyboardInterrupt:
        print("Приложение завершено пользователем.")
