import io
import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from PIL import Image, ImageTk

from db import listar_registros, buscar_por_id
from models import Registro
from services import (
    criar_novo_registro_vazio,
    validar_registro,
    salvar_registro,
    regenerar_qr,
    remover_registro,
)

try:
    import win32clipboard
    from win32con import CF_DIB
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False


class App(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Cadastro com QR Code")
        self.geometry("1300x640")
        self.resizable(False, False)
        self.configure(bg="#e9eef5")

        self.registro_atual = criar_novo_registro_vazio()
        self.qr_photo = None

        self._configurar_estilos()
        self._criar_widgets()
        self._preencher_formulario(self.registro_atual)
        self.carregar_tabela()

    def _configurar_estilos(self):
        style = ttk.Style(self)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("App.TFrame", background="#e9eef5")

        style.configure(
            "Card.TLabelframe",
            background="#f7f9fc",
            borderwidth=1,
            relief="solid"
        )
        style.configure(
            "Card.TLabelframe.Label",
            background="#f7f9fc",
            foreground="#1f2937",
            font=("Segoe UI", 11, "bold")
        )

        style.configure(
            "Title.TLabel",
            background="#e9eef5",
            foreground="#1f2937",
            font=("Segoe UI", 16, "bold")
        )

        style.configure(
            "Field.TLabel",
            background="#f7f9fc",
            foreground="#334155",
            font=("Segoe UI", 10, "bold")
        )

        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 10)
        )
        style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 10),
            padding=(14, 10)
        )

        style.configure(
            "Treeview",
            rowheight=28,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold")
        )

        style.configure(
            "Info.TLabel",
            background="#f7f9fc",
            foreground="#334155",
            font=("Segoe UI", 10)
        )

    def _criar_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        root = ttk.Frame(self, padding=14, style="App.TFrame")
        root.grid(row=0, column=0, sticky="nsew")
        root.columnconfigure(0, weight=4)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(2, weight=1)

        titulo = ttk.Label(root, text="Cadastro de Projetos com QR Code", style="Title.TLabel")
        titulo.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        topo = ttk.Frame(root, style="App.TFrame")
        topo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        topo.columnconfigure(1, weight=1)

        ttk.Label(topo, text="Buscar:", style="Field.TLabel").grid(row=0, column=0, padx=(0, 8))
        self.entry_busca = ttk.Entry(topo, font=("Segoe UI", 10))
        self.entry_busca.grid(row=0, column=1, sticky="ew")
        self.entry_busca.bind("<KeyRelease>", lambda e: self.carregar_tabela())

        ttk.Button(
            topo,
            text="Limpar Busca",
            command=self.limpar_busca,
            style="Secondary.TButton"
        ).grid(row=0, column=2, padx=(10, 0))

        frame_esq = ttk.LabelFrame(root, text="Cadastro", padding=14, style="Card.TLabelframe")
        frame_esq.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        frame_esq.columnconfigure(1, weight=1)
        frame_esq.rowconfigure(6, weight=1)

        self.var_codigo_id = tk.StringVar()
        self.var_data = tk.StringVar()
        self.var_cliente = tk.StringVar()
        self.var_produto = tk.StringVar()
        self.var_projetista = tk.StringVar()

        self._criar_campo(frame_esq, "ID:", self.var_codigo_id, 0, readonly=True)
        self._criar_campo(frame_esq, "Data:", self.var_data, 1)
        self._criar_campo(frame_esq, "Cliente/Obra:", self.var_cliente, 2)
        self._criar_campo(frame_esq, "Produto:", self.var_produto, 3)
        self._criar_campo(frame_esq, "Projetista:", self.var_projetista, 4)

        self.entry_data.bind("<KeyRelease>", self._mascara_data)
        self.entry_data.bind("<FocusOut>", self._mascara_data)

        botoes = ttk.Frame(frame_esq, style="App.TFrame")
        botoes.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(14, 12))

        botoes.columnconfigure((0, 1, 2, 3), weight=1)

        ttk.Button(
            botoes,
            text="Novo",
            command=self.novo_registro,
            style="Secondary.TButton"
        ).grid(row=0, column=0, padx=4, sticky="ew")

        ttk.Button(
            botoes,
            text="Salvar",
            command=self.salvar_registro_ui,
            style="Primary.TButton"
        ).grid(row=0, column=1, padx=4, sticky="ew")

        ttk.Button(
            botoes,
            text="Excluir",
            command=self.excluir_registro_ui,
            style="Secondary.TButton"
        ).grid(row=0, column=2, padx=4, sticky="ew")

        ttk.Button(
            botoes,
            text="Regenerar QR",
            command=self.regenerar_qr_ui,
            style="Secondary.TButton"
        ).grid(row=0, column=3, padx=4, sticky="ew")

        tabela_frame = ttk.Frame(frame_esq, style="App.TFrame")
        tabela_frame.grid(row=6, column=0, columnspan=2, sticky="nsew")
        tabela_frame.columnconfigure(0, weight=1)
        tabela_frame.rowconfigure(0, weight=1)

        colunas = ("codigo_id", "data", "cliente_obra", "produto", "projetista")
        self.tree = ttk.Treeview(tabela_frame, columns=colunas, show="headings", height=15)

        self.tree.heading("codigo_id", text="ID")
        self.tree.heading("data", text="Data")
        self.tree.heading("cliente_obra", text="Cliente/Obra")
        self.tree.heading("produto", text="Produto")
        self.tree.heading("projetista", text="Projetista")

        self.tree.column("codigo_id", width=120, anchor="center")
        self.tree.column("data", width=110, anchor="center")
        self.tree.column("cliente_obra", width=288, anchor="w")
        self.tree.column("produto", width=220, anchor="w")
        self.tree.column("projetista", width=144, anchor="w")

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        scroll = ttk.Scrollbar(tabela_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

        frame_dir = ttk.LabelFrame(root, text="QR Code", padding=14, style="Card.TLabelframe")
        frame_dir.grid(row=2, column=1, sticky="n")
        frame_dir.columnconfigure(0, weight=1)

        self.qr_container = tk.Frame(
            frame_dir,
            width=280,
            height=280,
            bg="#ffffff",
            highlightbackground="#cbd5e1",
            highlightthickness=1
        )
        self.qr_container.grid(row=0, column=0, sticky="n")
        self.qr_container.grid_propagate(False)

        self.label_qr = tk.Label(
            self.qr_container,
            text="QR Code",
            bg="#ffffff",
            fg="#64748b",
            font=("Segoe UI", 11, "bold")
        )
        self.label_qr.place(relx=0.5, rely=0.5, anchor="center")

        acoes_qr = ttk.Frame(frame_dir, style="App.TFrame")
        acoes_qr.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        acoes_qr.columnconfigure(0, weight=1)
        acoes_qr.columnconfigure(1, weight=1)

        ttk.Button(
            acoes_qr,
            text="Copiar QR Code",
            command=self.copiar_qr_para_area_transferencia,
            style="Secondary.TButton"
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ttk.Button(
            acoes_qr,
            text="Salvar QR Code",
            command=self.salvar_qr_como,
            style="Secondary.TButton"
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self.label_info = ttk.Label(frame_dir, text="", justify="left", style="Info.TLabel")
        self.label_info.grid(row=2, column=0, sticky="ew", pady=(12, 0))

    def _criar_campo(self, parent, texto, variavel, linha, readonly=False):
        ttk.Label(parent, text=texto, style="Field.TLabel").grid(
            row=linha, column=0, sticky="w", pady=6, padx=(0, 10)
        )

        entry = ttk.Entry(parent, textvariable=variavel, font=("Segoe UI", 10))
        if readonly:
            entry.configure(state="readonly")
        entry.grid(row=linha, column=1, sticky="ew", pady=6, ipady=4)

        if texto == "Data:":
            self.entry_data = entry

        return entry

    def limpar_busca(self):
        self.entry_busca.delete(0, tk.END)
        self.carregar_tabela()

    def _somente_digitos(self, texto: str) -> str:
        return "".join(ch for ch in texto if ch.isdigit())

    def _formatar_data(self, valor: str) -> str:
        digitos = self._somente_digitos(valor)[:8]

        if len(digitos) <= 2:
            return digitos
        if len(digitos) <= 4:
            return f"{digitos[:2]}/{digitos[2:]}"
        return f"{digitos[:2]}/{digitos[2:4]}/{digitos[4:]}"

    def _mascara_data(self, event=None):
        atual = self.var_data.get()
        formatado = self._formatar_data(atual)
        if atual != formatado:
            self.var_data.set(formatado)

    def _registro_do_formulario(self) -> Registro:
        return Registro(
            id=self.registro_atual.id,
            codigo_id=self.var_codigo_id.get().strip(),
            data=self.var_data.get().strip(),
            cliente_obra=self.var_cliente.get().strip(),
            produto=self.var_produto.get().strip(),
            projetista=self.var_projetista.get().strip(),
            qr_path=self.registro_atual.qr_path
        )

    def _preencher_formulario(self, registro: Registro):
        self.var_codigo_id.set(registro.codigo_id)
        self.var_data.set(registro.data)
        self.var_cliente.set(registro.cliente_obra)
        self.var_produto.set(registro.produto)
        self.var_projetista.set(registro.projetista)

        if registro.qr_path and os.path.exists(registro.qr_path):
            self.exibir_qr(registro.qr_path)
        else:
            self.label_qr.config(image="", text="QR Code")
            self.qr_photo = None

        self.atualizar_info()

    def novo_registro(self):
        self.registro_atual = criar_novo_registro_vazio()
        self._preencher_formulario(self.registro_atual)
        self.tree.selection_remove(*self.tree.selection())

    def salvar_registro_ui(self):
        registro = self._registro_do_formulario()

        erro = validar_registro(
            data=registro.data,
            cliente_obra=registro.cliente_obra,
            produto=registro.produto,
            projetista=registro.projetista
        )
        if erro:
            messagebox.showwarning("Validação", erro)
            return

        try:
            registro_salvo = salvar_registro(registro)
            self.carregar_tabela()
            if registro_salvo.id is not None:
                self.tree.selection_set(str(registro_salvo.id))
                self.tree.focus(str(registro_salvo.id))
            messagebox.showinfo("Sucesso", "Registro salvo com sucesso.")
            self.novo_registro()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar registro:\n{e}")

    def excluir_registro_ui(self):
        if self.registro_atual.id is None:
            messagebox.showwarning("Atenção", "Selecione um registro para excluir.")
            return

        confirmar = messagebox.askyesno("Confirmar", "Deseja realmente excluir este registro?")
        if not confirmar:
            return

        try:
            remover_registro(self.registro_atual.id)
            self.novo_registro()
            self.carregar_tabela()
            messagebox.showinfo("Sucesso", "Registro excluído com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao excluir registro:\n{e}")

    def regenerar_qr_ui(self):
        registro = self._registro_do_formulario()

        erro = validar_registro(
            data=registro.data,
            cliente_obra=registro.cliente_obra,
            produto=registro.produto,
            projetista=registro.projetista
        )
        if erro:
            messagebox.showwarning("Validação", erro)
            return

        try:
            self.registro_atual = regenerar_qr(registro)
            self._preencher_formulario(self.registro_atual)
            if self.registro_atual.id is not None:
                self.carregar_tabela()
                self.tree.selection_set(str(self.registro_atual.id))
                self.tree.focus(str(self.registro_atual.id))
            messagebox.showinfo("Sucesso", "QR Code gerado com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao regenerar QR:\n{e}")

    def carregar_tabela(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        filtro = self.entry_busca.get().strip()
        registros = listar_registros(filtro)

        for reg in registros:
            self.tree.insert(
                "",
                tk.END,
                iid=str(reg.id),
                values=(
                    reg.codigo_id,
                    reg.data,
                    reg.cliente_obra,
                    reg.produto,
                    reg.projetista
                )
            )

    def on_tree_select(self, event=None):
        selecionado = self.tree.selection()
        if not selecionado:
            return

        registro_id = int(selecionado[0])
        registro = buscar_por_id(registro_id)
        if not registro:
            return

        self.registro_atual = registro
        self._preencher_formulario(self.registro_atual)

    def exibir_qr(self, caminho_imagem: str):
        try:
            img = Image.open(caminho_imagem)
            img = img.resize((280, 280))
            self.qr_photo = ImageTk.PhotoImage(img)
            self.label_qr.config(image=self.qr_photo, text="")
        except Exception:
            self.label_qr.config(image="", text="Erro ao carregar QR")
            self.qr_photo = None

    def copiar_qr_para_area_transferencia(self):
        if not WIN32_AVAILABLE:
            messagebox.showwarning(
                "Dependência não instalada",
                "Para copiar a imagem do QR no Windows, instale:\n\npip install pywin32"
            )
            return

        if not self.registro_atual.qr_path or not os.path.exists(self.registro_atual.qr_path):
            messagebox.showwarning("Atenção", "Nenhum QR Code disponível para copiar.")
            return

        try:
            image = Image.open(self.registro_atual.qr_path).convert("RGB")
            output = io.BytesIO()
            image.save(output, "BMP")
            data = output.getvalue()[14:]
            output.close()

            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardData(CF_DIB, data)
            finally:
                win32clipboard.CloseClipboard()

            messagebox.showinfo("Sucesso", "QR Code copiado para a área de transferência.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao copiar QR Code:\n{e}")

    def salvar_qr_como(self):
        if not self.registro_atual.qr_path or not os.path.exists(self.registro_atual.qr_path):
            messagebox.showwarning("Atenção", "Nenhum QR Code disponível para salvar.")
            return

        nome_sugerido = f"QR_{self.var_codigo_id.get().strip()}.png"

        caminho_destino = filedialog.asksaveasfilename(
            title="Salvar QR Code",
            defaultextension=".png",
            initialfile=nome_sugerido,
            filetypes=[("Imagem PNG", "*.png")]
        )

        if not caminho_destino:
            return

        try:
            shutil.copyfile(self.registro_atual.qr_path, caminho_destino)
            messagebox.showinfo("Sucesso", "QR Code salvo com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar QR Code:\n{e}")

    def atualizar_info(self):
        texto = (
            f"ID: {self.var_codigo_id.get()}\n"
            f"Data: {self.var_data.get()}\n"
            f"Cliente/Obra: {self.var_cliente.get()}\n"
            f"Produto: {self.var_produto.get()}\n"
            f"Projetista: {self.var_projetista.get()}"
        )
        self.label_info.config(text=texto)