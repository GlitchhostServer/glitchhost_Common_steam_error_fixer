import sys


def main() -> int:
    # Kommandozeilen-Hilfen für die Linux-Installation (ohne GUI)
    if "--install-linux" in sys.argv or "--uninstall-linux" in sys.argv:
        from . import linux_install

        if "--uninstall-linux" in sys.argv:
            linux_install.uninstall()
            print("Entfernt.")
            return 0
        program = linux_install.install()
        print(f"Installiert: {program}")
        linux_install.restart(program)
        return 0

    from PySide6.QtWidgets import QApplication

    from . import APP_NAME, __version__, i18n, linux_install
    from .gui import MainWindow, initial_language

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName(linux_install.APP_ID)  # passt zum Startmenü-Eintrag
    i18n.set_language(initial_language())

    # Linux: anbieten, das Programm ins Startmenü zu installieren (danach Neustart)
    if linux_install.offer_install():
        return 0

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
