import tkinter as tk
from app.estilo import colores

class Encabezado(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=colores["panel"])
        self._crear_titulo()
        self._crear_estado()

    def _crear_titulo(self):
        bloque = tk.Frame(self, bg=colores["panel"])
        bloque.pack(side="left", padx=16, pady=10)  
        
        tk.Label(
            bloque,
            text="▣",
            bg=colores["panel"],
            fg=colores["azul"],
            font=("Segoe UI", 16),
        ).pack(
            side="left", 
            padx=(0, 10),
        )

        textos = tk.Frame(bloque, bg=colores["panel"])
        textos.pack(side="left")
    
        tk.Label(
            textos,
            text="Camara y expositor en tiempo real",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9,),
        ).pack(
            anchor="w"
        )
    
    def _crear_estado(self):
        contenedor = tk.Frame(self, bg=colores["panel"])
        contenedor.pack(
            side="right",
            padx=16,
            pady=10
        )

        self.badge = tk.Frame(
            contenedor, 
            bg=colores["panel_secundario"],
            highlightthickness=1,
            highlightbackground=colores["borde"],
        )
        self.badge.pack()

        self.punto_estado = tk.Label(
            self.badge,
            text="●",
            bg=colores["panel_secundario"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 7),
        )
        self.punto_estado.pack(side="left", padx=(8, 5), pady=4)

        self.texto_estado = tk.Label(
            self.badge,
            text="camara desconectada",
            bg=colores["panel_secundario"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8),
        )
        self.texto_estado.pack(side="left", padx=(0, 9), pady=4)
    
    def set_estado(self, estado):
        estilos = {
            "desconectada": ("camara desconectada", colores["texto_secundario"]),
            "cargando": ("cargando modelo...", colores["amarillo"]),
            "activa": ("camara conectada", colores["verde"]),
            "error": ("error de modelo", colores["rojo"]),
            "procesando": ("procesando video...", colores["amarillo"]),
            "video_listo": ("video procesado", colores["verde"]),
            "video_error": ("error al procesar video", colores["rojo"]),
            "video_cancelado": (
                "procesamiento cancelado",
                colores["texto_secundario"],
            ),
        }
        texto, color = estilos.get(estado, estilos["desconectada"])
        self.punto_estado.configure(fg=color)
        self.texto_estado.configure(text=texto)