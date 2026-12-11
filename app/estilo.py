import tkinter as tk
from tkinter import ttk

# colores principales para la app
colores = {
    "fondo": "#0B1120",
    "panel": "#111B2E",
    "panel_secundario": "#17243A",
    "panel_hover": "#2563EB",
    "azul": "#3B82F6",
    "azul_hover": "#2563EB",
    "verde": "#22C55E",
    "rojo": "#EF4444",
    "amarillo": "#F59E0B",
    "texto": "#F1F5F9",
    "texto_secundario": "#94A3B8",
    "borde": "#26354D",
    "video_fondo": "#050A12",
}

dimensiones = {
    "sidebar_ancho": 230,
    "padding": 16,
    "preview_ratio": 16 / 9,
}

def aplicar_estilo(root):
    estilo = ttk.Style(root)
    estilo.theme_use("clam")

    root.configure(bg=colores["fondo"])

    # frames
    estilo.configure(
        "TFrame", 
        background=colores["fondo"]
    )
    
    root.option_add("*TCombobox*Listbox.background", colores["panel_secundario"])
    root.option_add("*TCombobox*Listbox.foreground", colores["texto"])
    root.option_add("*TCombobox*Listbox.selectBackground", colores["azul"])
    root.option_add("*TCombobox*Listbox.selectForeground", colores["texto"])

    estilo.configure(
        "Config.TCombobox",
        fieldbackground=colores["panel_secundario"],
        background=colores["panel_secundario"],
        foreground=colores["texto"],
        arrowcolor=colores["texto"],
        bordercolor=colores["borde"],
        lighcolor=colores["borde"],
        darkcolor=colores["borde"],
        font=("Segoe UI", 10),
        padding=6,
    )
    estilo.map(
        "Config.TCombobox",
        fieldbackground=[("readonly", colores["panel_secundario"])],
        foreground=[("readonly", colores["texto"])],
        selectbackground=[("readonly", colores["panel_secundario"])],
        selectforeground=[("readonly", colores["texto"])],
        background=[("active", colores)]
    )
    
    estilo.configure(
        "Video.Horizontal.TProgressbar",
        troughcolor=colores["panel_secundario"],
        background=colores["azul"],
        bordercolor=colores["verde"],
        lighcolor=colores["azul"],
        darkcolor=colores["azul"],
        thickness=8,
    )

    # botones
    fuente_boton = ("Segoe UI", 10, "bold")
    
    estilo.configure(
        "Primario.TButton",
        background=colores["azul"],
        foreground=colores["texto"],
        font=fuente_boton,
        borderwidth=0,
        relief="flat",
        padding=(16,10),
    )
    estilo.map(
        "Primario.TButton",
        background=[
            ("active", colores["azul_hover"]),
            ("disabled", colores["panel_secundario"]),
        ],
        foreground=[(
            "disabled",
            colores["texto_secundario"]
        )],
    )
    estilo.configure(
        "Secundario.TButton",
        background=colores["panel_secundario"],
        fareground=colores["texto"],
        font=fuente_boton,
        borderwidth=0,
        relief="flat",
        padding=(16, 10),
    )
    estilo.map(
        "Secundario.TButton",
        background=[(
            "active",
            colores["panel_hover"]
        )],
        fareground=[(
            "disabled",
            colores["texto_secundario"],
        )]
    )

    return estilo