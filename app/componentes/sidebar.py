import tkinter as tk
from app.estilo import colores, dimensiones

class Sidebar(tk.Frame):
    def __init__(self, parent):
        super().__init__(
            parent,
            width=dimensiones["sidebar_ancho"],
            bg=colores["panel"],
        )
        self.pack_propagate(False)
        self._items = {}
        self._crear_logo()
        self._crear_navegacion()
        self._crear_pie()
        
    
    def _crear_logo(self):
        contenedor = tk.Frame(
        self, 
        bg=colores["panel"]
    )   
        contenedor.pack(
            fill="x",
            padx=18,
            pady=(24, 28)    
        )

        tk.Label(
            contenedor,
            text="◉",
            bg=colores["panel"],
            fg=colores["azul"],
            font=("Segoe UI", 20),
        ).pack(side="left")

        tk.Label(
            contenedor,
            text="Presenter",
            bg=colores["panel"],
            fg=colores["texto"],
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=(8, 0))

    def _crear_navegacion(self):
        tk.Label(
            self,
            text="MENU",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=22, pady=(0, 6))

        self._crear_item("▣", "Seguimiento")

    def _crear_item(self, icono, texto):
        fila = tk.Frame(self, bg=colores["azul"])
        fila.pack(fill="x", padx=10, pady=2)

        tk.Label( 
            fila,
            text=icono, 
            bg=colores["azul"],
            fg=colores["texto"], 
            font=("Segoe UI", 12)
        ).pack(side="left", padx=(12, 10), pady=10)

        tk.Label( 
            fila,
            text=texto,
            bg=colores["azul"],
            fg=colores["texto"],
            font=("Segoe UI", 11),
        ).pack(side="left")
        

    def _crear_pie(self):
        tk.Label(
            self,
            text="V0.1 Presenter",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(side="bottom", pady=(0, 16))

        tk.Frame(
            self,
            bg=colores["borde"],
            height=1,
        ).pack(
            side="bottom",
            fill="x",
            padx=16,
            pady=(0, 12),
        )