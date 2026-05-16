#!/usr/bin/env python3
"""
GESTOR DE ARCHIVOS AUTOMATIZADO
================================
Sistema profesional para monitorear carpetas, organizar archivos
automáticamente y ejecutar operaciones batch.

Autor: Portfolio Profesional
Versión: 2.0
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import json
import os
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List
import hashlib
import fnmatch

# ============================================================================
# CONFIGURACIÓN VISUAL
# ============================================================================

class ThemeColors:
    """Paleta de colores profesional."""
    BG_DARK = "#1e1e1e"
    BG_SURFACE = "#2d2d2d"
    BG_LIGHTER = "#3d3d3d"
    ACCENT_BLUE = "#2196F3"
    ACCENT_GREEN = "#4CAF50"
    ACCENT_RED = "#f44336"
    ACCENT_ORANGE = "#FF9800"
    ACCENT_PURPLE = "#9C27B0"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#b0b0b0"

# ============================================================================
# GESTOR DE ARCHIVOS (Lógica)
# ============================================================================

class GestorArchivos:
    """Gestiona operaciones de archivos y monitoreo."""
    
    def __init__(self):
        self.reglas = []
        self.monitoreo_activo = False
        self.hilo_monitoreo = None
        self.carpetas_monitoreadas = []
        self.estadisticas = {
            'archivos_movidos': 0,
            'archivos_renombrados': 0,
            'archivos_eliminados': 0,
            'total_operaciones': 0
        }
        self.callback_log = None
        self.cargar_configuracion()
    
    def cargar_configuracion(self):
        """Carga configuración guardada."""
        try:
            if os.path.exists('file_manager_config.json'):
                with open('file_manager_config.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.reglas = config.get('reglas', [])
                    self.carpetas_monitoreadas = config.get('carpetas', [])
        except:
            self.reglas = []
    
    def guardar_configuracion(self):
        """Guarda configuración actual."""
        config = {
            'reglas': self.reglas,
            'carpetas': self.carpetas_monitoreadas
        }
        with open('file_manager_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
    
    def agregar_carpeta(self, ruta):
        """Agrega carpeta para monitoreo."""
        if ruta not in self.carpetas_monitoreadas:
            self.carpetas_monitoreadas.append(ruta)
            self.guardar_configuracion()
    
    def agregar_regla(self, regla):
        """Agrega regla de organización."""
        self.reglas.append(regla)
        self.guardar_configuracion()
    
    def obtener_archivos(self, carpeta, patron="*"):
        """Obtiene archivos en carpeta según patrón."""
        archivos = []
        try:
            for archivo in Path(carpeta).rglob(patron):
                if archivo.is_file():
                    archivos.append({
                        'nombre': archivo.name,
                        'ruta': str(archivo),
                        'tamaño': archivo.stat().st_size,
                        'extension': archivo.suffix.lower(),
                        'modificado': datetime.fromtimestamp(
                            archivo.stat().st_mtime
                        ).isoformat()
                    })
        except Exception as e:
            self.log(f"Error al leer carpeta: {e}")
        return archivos
    
    def organizar_por_tipo(self, carpeta_origen):
        """Organiza archivos por tipo."""
        try:
            archivos = self.obtener_archivos(carpeta_origen)
            for archivo in archivos:
                ext = archivo['extension'].lstrip('.')
                if not ext:
                    ext = 'sin_extension'
                
                carpeta_destino = os.path.join(carpeta_origen, ext.upper())
                os.makedirs(carpeta_destino, exist_ok=True)
                
                ruta_destino = os.path.join(carpeta_destino, archivo['nombre'])
                shutil.move(archivo['ruta'], ruta_destino)
                self.estadisticas['archivos_movidos'] += 1
                self.estadisticas['total_operaciones'] += 1
                
            self.log(f"✅ Organizados {len(archivos)} archivos por tipo")
            return True
        except Exception as e:
            self.log(f"❌ Error organizando: {e}")
            return False
    
    def organizar_por_fecha(self, carpeta_origen):
        """Organiza archivos por año/mes."""
        try:
            archivos = self.obtener_archivos(carpeta_origen)
            for archivo in archivos:
                fecha = datetime.fromisoformat(archivo['modificado'])
                carpeta_destino = os.path.join(
                    carpeta_origen,
                    str(fecha.year),
                    f"{fecha.month:02d}"
                )
                os.makedirs(carpeta_destino, exist_ok=True)
                
                ruta_destino = os.path.join(carpeta_destino, archivo['nombre'])
                shutil.move(archivo['ruta'], ruta_destino)
                self.estadisticas['archivos_movidos'] += 1
                self.estadisticas['total_operaciones'] += 1
                
            self.log(f"✅ Organizados {len(archivos)} archivos por fecha")
            return True
        except Exception as e:
            self.log(f"❌ Error organizando: {e}")
            return False
    
    def limpiar_duplicados(self, carpeta):
        """Encuentra y elimina archivos duplicados."""
        try:
            hashes = {}
            duplicados = 0
            
            for archivo in Path(carpeta).rglob('*'):
                if archivo.is_file():
                    with open(archivo, 'rb') as f:
                        hash_archivo = hashlib.md5(f.read()).hexdigest()
                    
                    if hash_archivo in hashes:
                        archivo.unlink()
                        duplicados += 1
                        self.estadisticas['archivos_eliminados'] += 1
                    else:
                        hashes[hash_archivo] = archivo
            
            self.log(f"✅ Eliminados {duplicados} archivos duplicados")
            return True
        except Exception as e:
            self.log(f"❌ Error eliminando duplicados: {e}")
            return False
    
    def iniciar_monitoreo(self):
        """Inicia monitoreo de carpetas."""
        if not self.monitoreo_activo:
            self.monitoreo_activo = True
            self.hilo_monitoreo = threading.Thread(
                target=self._ciclo_monitoreo,
                daemon=True
            )
            self.hilo_monitoreo.start()
    
    def detener_monitoreo(self):
        """Detiene monitoreo."""
        self.monitoreo_activo = False
    
    def _ciclo_monitoreo(self):
        """Ciclo de monitoreo continuo."""
        while self.monitoreo_activo:
            try:
                for carpeta in self.carpetas_monitoreadas:
                    for regla in self.reglas:
                        if regla['tipo'] == 'tipo_archivo':
                            self.organizar_por_tipo(carpeta)
                        elif regla['tipo'] == 'fecha':
                            self.organizar_por_fecha(carpeta)
                
                time.sleep(60)  # Verificar cada minuto
            except Exception as e:
                self.log(f"Error en monitoreo: {e}")
                time.sleep(120)
    
    def log(self, mensaje):
        """Envía mensaje al callback de log."""
        if self.callback_log:
            self.callback_log(mensaje)

# ============================================================================
# INTERFAZ GRÁFICA
# ============================================================================

class AplicacionGestorArchivos:
    """Interfaz gráfica del gestor de archivos."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("📁 Gestor de Archivos Automatizado")
        self.root.geometry("1100x750")
        self.root.configure(bg=ThemeColors.BG_DARK)
        
        self.configurar_estilos()
        self.gestor = GestorArchivos()
        self.gestor.callback_log = self.agregar_log
        self.carpeta_actual = os.path.expanduser("~")
        
        self.construir_interfaz()
        self.gestor.iniciar_monitoreo()
        
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
    
    def configurar_estilos(self):
        """Configura estilos visuales."""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('.',
                       background=ThemeColors.BG_DARK,
                       foreground=ThemeColors.TEXT_PRIMARY,
                       fieldbackground=ThemeColors.BG_SURFACE)
        
        style.configure('Treeview',
                       background=ThemeColors.BG_SURFACE,
                       foreground=ThemeColors.TEXT_PRIMARY,
                       fieldbackground=ThemeColors.BG_SURFACE,
                       rowheight=30)
        
        style.configure('Treeview.Heading',
                       background=ThemeColors.BG_LIGHTER,
                       foreground=ThemeColors.ACCENT_BLUE,
                       font=('Segoe UI', 10, 'bold'))
    
    def construir_interfaz(self):
        """Construye interfaz completa."""
        # Panel principal
        main_panel = tk.Frame(self.root, bg=ThemeColors.BG_DARK)
        main_panel.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Título
        tk.Label(
            main_panel,
            text="📁 Gestor de Archivos Automatizado",
            font=('Segoe UI', 18, 'bold'),
            bg=ThemeColors.BG_DARK,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(anchor='w', pady=(0, 15))
        
        # Panel superior - Controles
        self.crear_panel_control(main_panel)
        
        # Panel central - Contenido
        content_panel = tk.Frame(main_panel, bg=ThemeColors.BG_DARK)
        content_panel.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Panel izquierdo - Árbol de archivos
        left_panel = tk.Frame(content_panel, bg=ThemeColors.BG_SURFACE)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.crear_explorador_archivos(left_panel)
        
        # Panel derecho - Herramientas
        right_panel = tk.Frame(content_panel, bg=ThemeColors.BG_SURFACE)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 0))
        
        self.crear_panel_herramientas(right_panel)
        
        # Panel inferior - Logs
        self.crear_panel_logs(main_panel)
    
    def crear_panel_control(self, parent):
        """Crea panel de control superior."""
        control_frame = tk.Frame(parent, bg=ThemeColors.BG_SURFACE)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Carpeta actual
        tk.Label(
            control_frame,
            text="📂 Carpeta:",
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY,
            font=('Segoe UI', 10)
        ).pack(side=tk.LEFT, padx=(15, 5))
        
        self.lbl_carpeta = tk.Label(
            control_frame,
            text=self.carpeta_actual,
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.ACCENT_BLUE,
            font=('Segoe UI', 10, 'underline'),
            cursor='hand2'
        )
        self.lbl_carpeta.pack(side=tk.LEFT, padx=5)
        self.lbl_carpeta.bind('<Button-1>', self.seleccionar_carpeta)
        
        # Botones de acción rápida
        btn_frame = tk.Frame(control_frame, bg=ThemeColors.BG_SURFACE)
        btn_frame.pack(side=tk.RIGHT, padx=15, pady=10)
        
        acciones = [
            ("📁 Explorar", self.seleccionar_carpeta),
            ("🔄 Refrescar", self.refrescar_archivos),
            ("📊 Estadísticas", self.mostrar_estadisticas)
        ]
        
        for texto, comando in acciones:
            tk.Button(
                btn_frame,
                text=texto,
                bg=ThemeColors.BG_LIGHTER,
                fg=ThemeColors.TEXT_PRIMARY,
                font=('Segoe UI', 9),
                relief='flat',
                padx=12, pady=5,
                cursor='hand2',
                command=comando
            ).pack(side=tk.LEFT, padx=3)
    
    def crear_explorador_archivos(self, parent):
        """Crea explorador de archivos."""
        tk.Label(
            parent,
            text="📋 Archivos",
            font=('Segoe UI', 12, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(pady=(10, 5), padx=10, anchor='w')
        
        # Treeview de archivos
        columnas = ('Nombre', 'Tamaño', 'Tipo', 'Modificado')
        self.tree_archivos = ttk.Treeview(
            parent,
            columns=columnas,
            show='headings',
            height=15
        )
        
        for col in columnas:
            self.tree_archivos.heading(col, text=col)
        self.tree_archivos.column('Nombre', width=250)
        self.tree_archivos.column('Tamaño', width=100)
        self.tree_archivos.column('Tipo', width=100)
        self.tree_archivos.column('Modificado', width=150)
        
        scrollbar = ttk.Scrollbar(parent, orient='vertical', 
                                command=self.tree_archivos.yview)
        self.tree_archivos.configure(yscrollcommand=scrollbar.set)
        
        self.tree_archivos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                              padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=10)
        
        self.cargar_archivos()
    
    def crear_panel_herramientas(self, parent):
        """Crea panel de herramientas."""
        tk.Label(
            parent,
            text="🔧 Herramientas",
            font=('Segoe UI', 12, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(pady=(10, 15), padx=10, anchor='w')
        
        # Botones de herramientas
        herramientas = [
            ("📑 Organizar por Tipo", self.organizar_por_tipo),
            ("📅 Organizar por Fecha", self.organizar_por_fecha),
            ("🔄 Limpiar Duplicados", self.limpiar_duplicados),
            ("📦 Comprimir Carpeta", self.comprimir_carpeta),
            ("📊 Analizar Espacio", self.analizar_espacio)
        ]
        
        for texto, comando in herramientas:
            btn = tk.Button(
                parent,
                text=texto,
                bg=ThemeColors.BG_LIGHTER,
                fg=ThemeColors.TEXT_PRIMARY,
                font=('Segoe UI', 10),
                relief='flat',
                padx=15, pady=10,
                cursor='hand2',
                command=comando,
                anchor='w',
                width=25
            )
            btn.pack(pady=5, padx=15)
        
        # Reglas rápidas
        tk.Label(
            parent,
            text="📋 Reglas Rápidas",
            font=('Segoe UI', 11, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY
        ).pack(pady=(20, 10), padx=10, anchor='w')
        
        self.lista_reglas = tk.Listbox(
            parent,
            bg=ThemeColors.BG_DARK,
            fg=ThemeColors.TEXT_PRIMARY,
            font=('Segoe UI', 9),
            relief='flat',
            height=6
        )
        self.lista_reglas.pack(fill=tk.X, padx=15, pady=(0, 10))
        
        btn_regla = tk.Button(
            parent,
            text="➕ Agregar Regla",
            bg=ThemeColors.ACCENT_GREEN,
            fg='white',
            font=('Segoe UI', 10),
            relief='flat',
            padx=15, pady=8,
            cursor='hand2',
            command=self.agregar_regla
        )
        btn_regla.pack(pady=5, padx=15)
    
    def crear_panel_logs(self, parent):
        """Crea panel de logs."""
        log_frame = tk.Frame(parent, bg=ThemeColors.BG_SURFACE)
        log_frame.pack(fill=tk.BOTH, pady=(10, 0))
        
        tk.Label(
            log_frame,
            text="📜 Log de Operaciones",
            font=('Segoe UI', 11, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY
        ).pack(pady=(10, 5), padx=10, anchor='w')
        
        self.text_log = scrolledtext.ScrolledText(
            log_frame,
            height=8,
            bg=ThemeColors.BG_DARK,
            fg=ThemeColors.ACCENT_GREEN,
            font=('Cascadia Code', 9),
            relief='flat',
            bd=5
        )
        self.text_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
    
    def cargar_archivos(self):
        """Carga archivos en el Treeview."""
        for item in self.tree_archivos.get_children():
            self.tree_archivos.delete(item)
        
        archivos = self.gestor.obtener_archivos(self.carpeta_actual)
        
        for archivo in archivos:
            tamaño = archivo['tamaño']
            if tamaño < 1024:
                tamaño_str = f"{tamaño} B"
            elif tamaño < 1024*1024:
                tamaño_str = f"{tamaño/1024:.1f} KB"
            else:
                tamaño_str = f"{tamaño/(1024*1024):.1f} MB"
            
            fecha = datetime.fromisoformat(archivo['modificado'])
            fecha_str = fecha.strftime('%d/%m/%Y %H:%M')
            
            self.tree_archivos.insert('', tk.END,
                values=(archivo['nombre'], tamaño_str, 
                       archivo['extension'], fecha_str))
    
    def seleccionar_carpeta(self, event=None):
        """Abre diálogo para seleccionar carpeta."""
        carpeta = filedialog.askdirectory(
            initialdir=self.carpeta_actual,
            title="Seleccionar Carpeta"
        )
        if carpeta:
            self.carpeta_actual = carpeta
            self.lbl_carpeta.config(text=carpeta)
            self.gestor.agregar_carpeta(carpeta)
            self.cargar_archivos()
            self.agregar_log(f"📂 Carpeta seleccionada: {carpeta}")
    
    def refrescar_archivos(self):
        """Refresca la lista de archivos."""
        self.cargar_archivos()
        self.agregar_log("🔄 Lista de archivos actualizada")
    
    def organizar_por_tipo(self):
        """Organiza archivos por tipo."""
        if messagebox.askyesno("Confirmar", 
                              "¿Organizar archivos por tipo en esta carpeta?"):
            self.gestor.organizar_por_tipo(self.carpeta_actual)
            self.cargar_archivos()
    
    def organizar_por_fecha(self):
        """Organiza archivos por fecha."""
        if messagebox.askyesno("Confirmar",
                              "¿Organizar archivos por fecha (año/mes)?"):
            self.gestor.organizar_por_fecha(self.carpeta_actual)
            self.cargar_archivos()
    
    def limpiar_duplicados(self):
        """Elimina archivos duplicados."""
        if messagebox.askyesno("⚠️ Confirmar",
                              "¿Buscar y eliminar archivos duplicados?\n"
                              "Esta acción NO se puede deshacer."):
            self.gestor.limpiar_duplicados(self.carpeta_actual)
            self.cargar_archivos()
    
    def comprimir_carpeta(self):
        """Comprime carpeta actual."""
        nombre_zip = f"{self.carpeta_actual}/backup_{datetime.now().strftime('%Y%m%d')}"
        try:
            shutil.make_archive(nombre_zip, 'zip', self.carpeta_actual)
            self.agregar_log(f"✅ Carpeta comprimida: {nombre_zip}.zip")
            messagebox.showinfo("Éxito", "Carpeta comprimida correctamente")
        except Exception as e:
            self.agregar_log(f"❌ Error al comprimir: {e}")
            messagebox.showerror("Error", str(e))
    
    def analizar_espacio(self):
        """Analiza uso de espacio."""
        try:
            total_size = 0
            for archivo in Path(self.carpeta_actual).rglob('*'):
                if archivo.is_file():
                    total_size += archivo.stat().st_size
            
            if total_size < 1024*1024:
                size_str = f"{total_size/1024:.1f} KB"
            elif total_size < 1024*1024*1024:
                size_str = f"{total_size/(1024*1024):.1f} MB"
            else:
                size_str = f"{total_size/(1024*1024*1024):.1f} GB"
            
            mensaje = f"📊 Tamaño total de '{self.carpeta_actual}': {size_str}"
            self.agregar_log(mensaje)
            messagebox.showinfo("Análisis de Espacio", mensaje)
        except Exception as e:
            self.agregar_log(f"❌ Error analizando: {e}")
    
    def mostrar_estadisticas(self):
        """Muestra estadísticas de operaciones."""
        stats = self.gestor.estadisticas
        mensaje = (
            f"📊 Estadísticas de Operaciones\n\n"
            f"📁 Archivos movidos: {stats['archivos_movidos']}\n"
            f"✏️ Archivos renombrados: {stats['archivos_renombrados']}\n"
            f"🗑️ Archivos eliminados: {stats['archivos_eliminados']}\n"
            f"📊 Total operaciones: {stats['total_operaciones']}"
        )
        messagebox.showinfo("Estadísticas", mensaje)
    
    def agregar_regla(self):
        """Agrega una regla de organización."""
        regla = {
            'tipo': 'tipo_archivo',
            'carpeta': self.carpeta_actual,
            'activo': True
        }
        self.gestor.agregar_regla(regla)
        self.lista_reglas.insert(tk.END, 
                                f"Regla: Organizar por tipo en {self.carpeta_actual}")
        self.agregar_log("➕ Nueva regla agregada")
    
    def agregar_log(self, mensaje):
        """Agrega mensaje al log."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.text_log.insert(tk.END, f"[{timestamp}] {mensaje}\n")
        self.text_log.see(tk.END)
    
    def cerrar(self):
        """Cierra la aplicación."""
        self.gestor.detener_monitoreo()
        self.root.destroy()
    
    def ejecutar(self):
        """Inicia la aplicación."""
        self.root.mainloop()

# ============================================================================
# PUNTO DE ENTRADA
# ============================================================================

if __name__ == "__main__":
    app = AplicacionGestorArchivos()
    app.ejecutar()