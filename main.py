from tkinter import messagebox
import traceback

from db import init_db
from ui_main import App


def main():
    try:
        print("Iniciando banco...")
        init_db()

        print("Abrindo janela...")
        app = App()
        app.mainloop()

    except Exception as e:
        erro = traceback.format_exc()
        print(erro)
        try:
            messagebox.showerror("Erro ao iniciar", erro)
        except Exception:
            pass


if __name__ == "__main__":
    main()