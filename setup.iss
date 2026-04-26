[Setup]
; Уникальный идентификатор приложения (сгенерирован Inno Setup)
AppId={{5C16C976-1B90-4822-BB63-2F9A3485E923}
AppName=Local File Explorer
AppVersion=1.0
AppPublisher=Educational Project
; Позволяет пользователю выбрать папку установки (по умолчанию Program Files)
DefaultDirName={autopf}\Local File Explorer
DefaultGroupName=Local File Explorer
; Разрешить пользователю менять папку меню пуск
AllowNoIcons=yes
; Куда будет сохранен готовый инсталлятор
OutputDir=Output
OutputBaseFilename=LocalFileExplorer_Setup
; Сжатие
Compression=lzma
SolidCompression=yes
; Поддержка 64-битных систем
ArchitecturesInstallIn64BitMode=x64
; Показать страницу с выбором папки установки явно
DisableDirPage=no

[Tasks]
; Добавляем галочку для создания ярлыка на рабочем столе
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Копируем все файлы из папки dist\LocalFileExplorer, которую создаст PyInstaller
Source: "dist\LocalFileExplorer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Ярлык в меню пуск
Name: "{group}\Local File Explorer"; Filename: "{app}\LocalFileExplorer.exe"
; Ярлык в меню пуск для удаления программы
Name: "{group}\{cm:UninstallProgram,Local File Explorer}"; Filename: "{uninstallexe}"
; Ярлык на рабочем столе (если пользователь выбрал соответствующую галочку)
Name: "{autodesktop}\Local File Explorer"; Filename: "{app}\LocalFileExplorer.exe"; Tasks: desktopicon

[Run]
; Запуск программы после установки
Filename: "{app}\LocalFileExplorer.exe"; Description: "{cm:LaunchProgram,Local File Explorer}"; Flags: nowait postinstall skipifsilent
