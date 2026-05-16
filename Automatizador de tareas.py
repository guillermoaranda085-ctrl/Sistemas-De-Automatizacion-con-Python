#!/usr/bin/env python3
"""
AUTOMATIZADOR DE TAREAS PROGRAMADAS
=====================================
Sistema profesional para crear, programar y ejecutar tareas automatizadas.
Incluye: calendario, historial, notificaciones y persistencia JSON.

Autor: Portfolio Profesional
Versión: 2.0
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
import threading
import subprocess
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid
import sys

# ============================================================================
# CONFIGURACIÓN Y COLORES PROFESIONALES
# ============================================================================

class ThemeColors:
    """Paleta de colores profesional para tema oscuro."""
    BG_DARK = "#1e1e1e"
    BG_SURFACE = "#2d2d2d"
    BG_LIGHTER = "#3d3d3d"
    ACCENT_BLUE = "#2196F3"
    ACCENT_GREEN = "#4CAF50"
    ACCENT_RED = "#f44336"
    ACCENT_ORANGE = "#FF9800"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#b0b0b0"
    BORDER = "#404040"
    TREE_ROW1 = "#2d2d2d"
    TREE_ROW2 = "#353535"

# ============================================================================
# MODELO DE DATOS
# ============================================================================

class TareaProgramada:
    """Representa una tarea con toda su configuración."""
    
    def __init__(self, nombre="", comando="", hora="08:00", 
                 dias=None, activa=True, descripcion=""):
        self.id = str(uuid.uuid4())[:8]
        self.nombre = nombre
        self.descripcion = descripcion
        self.comando = comando
        self.hora = hora
        self.dias = dias if dias else []
        self.activa = activa
        self.ultima_ejecucion = None
        self.historial = []
        self.fecha_creacion = datetime.now().isoformat()
        
    def to_dict(self):
        """Serializar a diccionario."""
        return {
            'id': self.id,
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'comando': self.comando,
            'hora': self.hora,
            'dias': self.dias,
            'activa': self.activa,
            'ultima_ejecucion': self.ultima_ejecucion,
            'historial': self.historial[-50:],  # Últimos 50 registros
            'fecha_creacion': self.fecha_creacion
        }
    
    @classmethod
    def from_dict(cls, data):
        """Crear desde diccionario."""
        tarea = cls(
            nombre=data.get('nombre', ''),
            comando=data.get('comando', ''),
            hora=data.get('hora', '08:00'),
            dias=data.get('dias', []),
            activa=data.get('activa', True),
            descripcion=data.get('descripcion', '')
        )
        tarea.id = data.get('id', tarea.id)
        tarea.ultima_ejecucion = data.get('ultima_ejecucion')
        tarea.historial = data.get('historial', [])
        tarea.fecha_creacion = data.get('fecha_creacion', tarea.fecha_creacion)
        return tarea

# ============================================================================
# GESTOR DE TAREAS (Lógica de Negocio)
# ============================================================================

class GestorTareas:
    """Gestiona todas las operaciones de tareas y planificación."""
    
    def __init__(self, archivo_datos="tareas_data.json"):
        self.archivo_datos = archivo_datos
        self.tareas = []
        self.ejecutando = False
        self.hilo_planificador = None
        self.callback_notificacion = None
        self.cargar_tareas()
        
    def cargar_tareas(self):
        """Carga tareas desde archivo JSON."""
        try:
            if os.path.exists(self.archivo_datos):
                with open(self.archivo_datos, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                    self.tareas = [TareaProgramada.from_dict(t) for t in datos]
        except Exception as e:
            print(f"Error cargando tareas: {e}")
            self.tareas = []
    
    def guardar_tareas(self):
        """Guarda tareas en archivo JSON."""
        try:
            with open(self.archivo_datos, 'w', encoding='utf-8') as f:
                json.dump([t.to_dict() for t in self.tareas], 
                         f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando tareas: {e}")
    
    def agregar_tarea(self, tarea):
        """Agrega nueva tarea con validaciones."""
        if not tarea.nombre.strip():
            raise ValueError("El nombre es obligatorio")
        if not tarea.comando.strip():
            raise ValueError("El comando es obligatorio")
        
        try:
            datetime.strptime(tarea.hora, '%H:%M')
        except ValueError:
            raise ValueError("Formato de hora inválido (HH:MM)")
        
        self.tareas.append(tarea)
        self.guardar_tareas()
        
    def eliminar_tarea(self, tarea_id):
        """Elimina tarea por ID."""
        self.tareas = [t for t in self.tareas if t.id != tarea_id]
        self.guardar_tareas()
    
    def actualizar_tarea(self, tarea_id, datos):
        """Actualiza una tarea existente."""
        for tarea in self.tareas:
            if tarea.id == tarea_id:
                tarea.nombre = datos.get('nombre', tarea.nombre)
                tarea.comando = datos.get('comando', tarea.comando)
                tarea.hora = datos.get('hora', tarea.hora)
                tarea.dias = datos.get('dias', tarea.dias)
                tarea.activa = datos.get('activa', tarea.activa)
                tarea.descripcion = datos.get('descripcion', tarea.descripcion)
                self.guardar_tareas()
                return True
        return False
    
    def ejecutar_tarea(self, tarea):
        """Ejecuta una tarea en hilo separado."""
        def _ejecutar():
            try:
                inicio = time.time()
                
                # Ejecutar comando
                proceso = subprocess.run(
                    tarea.comando,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                duracion = time.time() - inicio
                estado = 'éxito' if proceso.returncode == 0 else 'error'
                salida = proceso.stdout or proceso.stderr or "Sin salida"
                
                # Registrar en historial
                tarea.historial.append({
                    'fecha': datetime.now().isoformat(),
                    'estado': estado,
                    'salida': salida[:200],
                    'duracion': f"{duracion:.2f}s",
                    'codigo': proceso.returncode
                })
                
                tarea.ultima_ejecucion = datetime.now().isoformat()
                self.guardar_tareas()
                
                # Notificar
                if self.callback_notificacion:
                    self.callback_notificacion(tarea, estado, salida[:100])
                    
            except subprocess.TimeoutExpired:
                if self.callback_notificacion:
                    self.callback_notificacion(tarea, "timeout", "Tiempo excedido")
            except Exception as e:
                if self.callback_notificacion:
                    self.callback_notificacion(tarea, "error", str(e))
        
        threading.Thread(target=_ejecutar, daemon=True).start()
    
    def iniciar_planificador(self):
        """Inicia el planificador automático."""
        if not self.ejecutando:
            self.ejecutando = True
            self.hilo_planificador = threading.Thread(
                target=self._ciclo_planificador, 
                daemon=True
            )
            self.hilo_planificador.start()
    
    def detener_planificador(self):
        """Detiene el planificador."""
        self.ejecutando = False
    
    def _ciclo_planificador(self):
        """Verifica y ejecuta tareas programadas."""
        dias_semana = ['lunes', 'martes', 'miércoles', 
                       'jueves', 'viernes', 'sábado', 'domingo']
        
        while self.ejecutando:
            try:
                ahora = datetime.now()
                hora_actual = ahora.strftime('%H:%M')
                dia_actual = dias_semana[ahora.weekday()]
                
                for tarea in self.tareas:
                    if not tarea.activa:
                        continue
                    
                    if tarea.hora == hora_actual and dia_actual in tarea.dias:
                        # Verificar que no se haya ejecutado en el último minuto
                        if tarea.ultima_ejecucion:
                            ultima = datetime.fromisoformat(tarea.ultima_ejecucion)
                            if (ahora - ultima).seconds < 60:
                                continue
                        
                        self.ejecutar_tarea(tarea)
                
                time.sleep(30)  # Verificar cada 30 segundos
                
            except Exception as e:
                print(f"Error en planificador: {e}")
                time.sleep(60)

# ============================================================================
# INTERFAZ GRÁFICA PROFESIONAL
# ============================================================================

class AplicacionTareas:
    """Interfaz gráfica principal del automatizador."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("⏰ Automatizador de Tareas Profesional")
        self.root.geometry("1000x700")
        self.root.configure(bg=ThemeColors.BG_DARK)
        
        # Configurar tema oscuro manualmente (sin sv-ttk)
        self.configurar_estilos()
        
        # Inicializar gestor
        self.gestor = GestorTareas()
        self.gestor.callback_notificacion = self.mostrar_notificacion
        self.tarea_seleccionada = None
        
        # Construir interfaz
        self.construir_interfaz()
        self.cargar_lista_tareas()
        
        # Iniciar planificador
        self.gestor.iniciar_planificador()
        
        # Manejar cierre
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar_aplicacion)
        
    def configurar_estilos(self):
        """Configura estilos visuales personalizados."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Estilo general
        style.configure('.',
                       background=ThemeColors.BG_DARK,
                       foreground=ThemeColors.TEXT_PRIMARY,
                       fieldbackground=ThemeColors.BG_SURFACE,
                       font=('Segoe UI', 10))
        
        # Botones
        style.configure('Accent.TButton',
                       background=ThemeColors.ACCENT_BLUE,
                       foreground='white',
                       padding=(15, 8))
        
        style.configure('Success.TButton',
                       background=ThemeColors.ACCENT_GREEN,
                       foreground='white')
        
        style.configure('Danger.TButton',
                       background=ThemeColors.ACCENT_RED,
                       foreground='white')
        
        # Treeview
        style.configure('Treeview',
                       background=ThemeColors.BG_SURFACE,
                       foreground=ThemeColors.TEXT_PRIMARY,
                       fieldbackground=ThemeColors.BG_SURFACE,
                       rowheight=35)
        
        style.configure('Treeview.Heading',
                       background=ThemeColors.BG_LIGHTER,
                       foreground=ThemeColors.TEXT_PRIMARY,
                       font=('Segoe UI', 11, 'bold'))
        
        # Frames
        style.configure('Card.TFrame',
                       background=ThemeColors.BG_SURFACE,
                       relief='flat')
        
        # Entradas
        style.configure('TEntry',
                       fieldbackground=ThemeColors.BG_LIGHTER,
                       foreground=ThemeColors.TEXT_PRIMARY)
    
    def construir_interfaz(self):
        """Construye todos los elementos de la interfaz."""
        # Contenedor principal
        main_container = tk.Frame(self.root, bg=ThemeColors.BG_DARK)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Título
        titulo_frame = tk.Frame(main_container, bg=ThemeColors.BG_DARK)
        titulo_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(
            titulo_frame,
            text="⏰ Automatizador de Tareas Programadas",
            font=('Segoe UI', 18, 'bold'),
            bg=ThemeColors.BG_DARK,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(side=tk.LEFT)
        
        # Panel izquierdo - Formulario
        left_panel = tk.Frame(main_container, bg=ThemeColors.BG_DARK)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        self.crear_formulario(left_panel)
        
        # Panel derecho - Lista y controles
        right_panel = tk.Frame(main_container, bg=ThemeColors.BG_DARK)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        self.crear_lista_tareas(right_panel)
        self.crear_panel_control(right_panel)
        
    def crear_formulario(self, parent):
        """Crea el formulario de tareas."""
        form_card = tk.Frame(parent, bg=ThemeColors.BG_SURFACE, 
                            relief='flat', bd=0)
        form_card.pack(fill=tk.BOTH, expand=True)
        
        # Título del formulario
        tk.Label(
            form_card,
            text="📝 Configuración de Tarea",
            font=('Segoe UI', 14, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(pady=(15, 20))
        
        # Campos del formulario
        campos = [
            ("Nombre:", "entry_nombre"),
            ("Descripción:", "entry_descripcion"),
            ("Comando:", "entry_comando"),
        ]
        
        for texto, attr in campos:
            frame = tk.Frame(form_card, bg=ThemeColors.BG_SURFACE)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            tk.Label(
                frame, text=texto,
                bg=ThemeColors.BG_SURFACE,
                fg=ThemeColors.TEXT_SECONDARY,
                font=('Segoe UI', 10),
                width=15, anchor='w'
            ).pack(side=tk.LEFT)
            
            entry = tk.Entry(
                frame,
                bg=ThemeColors.BG_LIGHTER,
                fg=ThemeColors.TEXT_PRIMARY,
                insertbackground=ThemeColors.TEXT_PRIMARY,
                font=('Segoe UI', 10),
                relief='flat',
                bd=5
            )
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
            setattr(self, attr, entry)
        
        # Hora
        hora_frame = tk.Frame(form_card, bg=ThemeColors.BG_SURFACE)
        hora_frame.pack(fill=tk.X, padx=20, pady=5)
        
        tk.Label(
            hora_frame, text="Hora (HH:MM):",
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY,
            font=('Segoe UI', 10),
            width=15, anchor='w'
        ).pack(side=tk.LEFT)
        
        self.entry_hora = tk.Entry(
            hora_frame,
            bg=ThemeColors.BG_LIGHTER,
            fg=ThemeColors.TEXT_PRIMARY,
            insertbackground=ThemeColors.TEXT_PRIMARY,
            font=('Segoe UI', 10),
            width=10,
            relief='flat',
            bd=5
        )
        self.entry_hora.pack(side=tk.LEFT)
        self.entry_hora.insert(0, "08:00")
        
        # Días de la semana
        dias_frame = tk.Frame(form_card, bg=ThemeColors.BG_SURFACE)
        dias_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(
            dias_frame, text="Días:",
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY,
            font=('Segoe UI', 10),
            width=15, anchor='w'
        ).pack(side=tk.LEFT)
        
        self.dias_vars = {}
        dias_semana = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
        dias_container = tk.Frame(dias_frame, bg=ThemeColors.BG_SURFACE)
        dias_container.pack(side=tk.LEFT)
        
        for dia in dias_semana:
            var = tk.BooleanVar(value=dia in ['Lun', 'Mar', 'Mié', 'Jue', 'Vie'])
            self.dias_vars[dia] = var
            
            tk.Checkbutton(
                dias_container,
                text=dia,
                variable=var,
                bg=ThemeColors.BG_SURFACE,
                fg=ThemeColors.TEXT_PRIMARY,
                selectcolor=ThemeColors.BG_LIGHTER,
                activebackground=ThemeColors.BG_SURFACE,
                activeforeground=ThemeColors.ACCENT_BLUE,
                font=('Segoe UI', 9)
            ).pack(side=tk.LEFT, padx=3)
        
        # Botones del formulario
        btn_frame = tk.Frame(form_card, bg=ThemeColors.BG_SURFACE)
        btn_frame.pack(pady=20)
        
        self.btn_agregar = tk.Button(
            btn_frame,
            text="➕ Agregar Tarea",
            bg=ThemeColors.ACCENT_BLUE,
            fg='white',
            font=('Segoe UI', 10, 'bold'),
            relief='flat',
            padx=20, pady=8,
            cursor='hand2',
            command=self.agregar_tarea
        )
        self.btn_agregar.pack(side=tk.LEFT, padx=5)
        
        self.btn_actualizar = tk.Button(
            btn_frame,
            text="✏️ Actualizar",
            bg=ThemeColors.ACCENT_GREEN,
            fg='white',
            font=('Segoe UI', 10),
            relief='flat',
            padx=15, pady=8,
            cursor='hand2',
            command=self.actualizar_tarea
        )
        self.btn_actualizar.pack(side=tk.LEFT, padx=5)
        
        self.btn_limpiar = tk.Button(
            btn_frame,
            text="🔄 Limpiar",
            bg=ThemeColors.BG_LIGHTER,
            fg=ThemeColors.TEXT_PRIMARY,
            font=('Segoe UI', 10),
            relief='flat',
            padx=15, pady=8,
            cursor='hand2',
            command=self.limpiar_formulario
        )
        self.btn_limpiar.pack(side=tk.LEFT, padx=5)
    
    def crear_lista_tareas(self, parent):
        """Crea la lista de tareas con Treeview."""
        list_frame = tk.Frame(parent, bg=ThemeColors.BG_SURFACE)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        tk.Label(
            list_frame,
            text="📋 Tareas Programadas",
            font=('Segoe UI', 12, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.ACCENT_BLUE
        ).pack(pady=(10, 5))
        
        # Treeview
        columnas = ('Nombre', 'Hora', 'Estado', 'Última Ejecución')
        self.tree = ttk.Treeview(
            list_frame,
            columns=columnas,
            show='headings',
            height=12
        )
        
        for col in columnas:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        
        self.tree.column('Nombre', width=200)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', 
                                 command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, 
                      padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=10)
        
        # Eventos
        self.tree.bind('<<TreeviewSelect>>', self.seleccionar_tarea)
        
    def crear_panel_control(self, parent):
        """Crea panel de control y ejecución."""
        control_frame = tk.Frame(parent, bg=ThemeColors.BG_SURFACE)
        control_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Botones de acción
        btn_frame = tk.Frame(control_frame, bg=ThemeColors.BG_SURFACE)
        btn_frame.pack(pady=15)
        
        tk.Button(
            btn_frame,
            text="▶️ Ejecutar Seleccionada",
            bg=ThemeColors.ACCENT_GREEN,
            fg='white',
            font=('Segoe UI', 10, 'bold'),
            relief='flat',
            padx=20, pady=10,
            cursor='hand2',
            command=self.ejecutar_tarea_seleccionada
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🗑️ Eliminar",
            bg=ThemeColors.ACCENT_RED,
            fg='white',
            font=('Segoe UI', 10),
            relief='flat',
            padx=15, pady=10,
            cursor='hand2',
            command=self.eliminar_tarea
        ).pack(side=tk.LEFT, padx=5)
        
        # Historial de ejecución
        hist_frame = tk.Frame(control_frame, bg=ThemeColors.BG_SURFACE)
        hist_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        tk.Label(
            hist_frame,
            text="📜 Historial de Ejecución",
            font=('Segoe UI', 11, 'bold'),
            bg=ThemeColors.BG_SURFACE,
            fg=ThemeColors.TEXT_SECONDARY
        ).pack(anchor='w')
        
        self.text_historial = scrolledtext.ScrolledText(
            hist_frame,
            height=8,
            bg=ThemeColors.BG_DARK,
            fg=ThemeColors.ACCENT_GREEN,
            font=('Cascadia Code', 9),
            relief='flat',
            bd=5
        )
        self.text_historial.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
    
    def cargar_lista_tareas(self):
        """Carga las tareas en el Treeview."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for tarea in self.gestor.tareas:
            estado = "✅ Activa" if tarea.activa else "⏸️ Pausada"
            ultima = "Nunca"
            if tarea.ultima_ejecucion:
                try:
                    fecha = datetime.fromisoformat(tarea.ultima_ejecucion)
                    ultima = fecha.strftime('%d/%m/%Y %H:%M')
                except:
                    pass
            
            self.tree.insert('', tk.END, 
                           values=(tarea.nombre, tarea.hora, estado, ultima),
                           tags=(tarea.id,))
    
    def seleccionar_tarea(self, event):
        """Maneja la selección de tarea en la lista."""
        seleccion = self.tree.selection()
        if seleccion:
            item = self.tree.item(seleccion[0])
            tarea_id = item['tags'][0]
            
            # Buscar tarea
            for tarea in self.gestor.tareas:
                if tarea.id == tarea_id:
                    self.tarea_seleccionada = tarea
                    self.cargar_tarea_en_formulario(tarea)
                    self.mostrar_historial(tarea)
                    break
    
    def cargar_tarea_en_formulario(self, tarea):
        """Carga datos de tarea en el formulario."""
        self.entry_nombre.delete(0, tk.END)
        self.entry_nombre.insert(0, tarea.nombre)
        
        self.entry_descripcion.delete(0, tk.END)
        self.entry_descripcion.insert(0, tarea.descripcion)
        
        self.entry_comando.delete(0, tk.END)
        self.entry_comando.insert(0, tarea.comando)
        
        self.entry_hora.delete(0, tk.END)
        self.entry_hora.insert(0, tarea.hora)
        
        # Días
        for dia, var in self.dias_vars.items():
            var.set(False)
        for dia in tarea.dias:
            dias_map = {
                'lunes': 'Lun', 'martes': 'Mar', 'miércoles': 'Mié',
                'jueves': 'Jue', 'viernes': 'Vie', 'sábado': 'Sáb', 'domingo': 'Dom'
            }
            dia_corto = dias_map.get(dia)
            if dia_corto and dia_corto in self.dias_vars:
                self.dias_vars[dia_corto].set(True)
    
    def mostrar_historial(self, tarea):
        """Muestra historial de ejecución."""
        self.text_historial.delete(1.0, tk.END)
        
        if not tarea.historial:
            self.text_historial.insert(1.0, "Sin historial de ejecución")
            return
        
        for reg in tarea.historial[-10:]:  # Últimos 10
            fecha = datetime.fromisoformat(reg['fecha']).strftime('%d/%m/%Y %H:%M:%S')
            emoji = "✅" if reg['estado'] == 'éxito' else "❌"
            self.text_historial.insert(tk.END, 
                f"{emoji} {fecha} - {reg['estado']} ({reg['duracion']})\n")
            self.text_historial.insert(tk.END, f"   {reg['salida'][:100]}\n")
            self.text_historial.insert(tk.END, "-" * 50 + "\n")
        
        self.text_historial.see(tk.END)
    
    def validar_formulario(self):
        """Valida los campos del formulario."""
        nombre = self.entry_nombre.get().strip()
        comando = self.entry_comando.get().strip()
        hora = self.entry_hora.get().strip()
        
        if not nombre:
            messagebox.showwarning("Validación", "El nombre es obligatorio")
            return False
        
        if not comando:
            messagebox.showwarning("Validación", "El comando es obligatorio")
            return False
        
        try:
            datetime.strptime(hora, '%H:%M')
        except ValueError:
            messagebox.showerror("Error", "Formato de hora inválido (HH:MM)")
            return False
        
        dias_map = {
            'Lun': 'lunes', 'Mar': 'martes', 'Mié': 'miércoles',
            'Jue': 'jueves', 'Vie': 'viernes', 'Sáb': 'sábado', 'Dom': 'domingo'
        }
        dias = [dias_map[d] for d, v in self.dias_vars.items() if v.get()]
        
        if not dias:
            messagebox.showwarning("Validación", "Seleccione al menos un día")
            return False
        
        return True
    
    def agregar_tarea(self):
        """Agrega una nueva tarea."""
        if not self.validar_formulario():
            return
        
        try:
            dias_map = {
                'Lun': 'lunes', 'Mar': 'martes', 'Mié': 'miércoles',
                'Jue': 'jueves', 'Vie': 'viernes', 'Sáb': 'sábado', 'Dom': 'domingo'
            }
            dias = [dias_map[d] for d, v in self.dias_vars.items() if v.get()]
            
            tarea = TareaProgramada(
                nombre=self.entry_nombre.get().strip(),
                descripcion=self.entry_descripcion.get().strip(),
                comando=self.entry_comando.get().strip(),
                hora=self.entry_hora.get().strip(),
                dias=dias
            )
            
            self.gestor.agregar_tarea(tarea)
            self.cargar_lista_tareas()
            self.limpiar_formulario()
            
            messagebox.showinfo("Éxito", f"Tarea '{tarea.nombre}' creada correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al crear tarea: {str(e)}")
    
    def actualizar_tarea(self):
        """Actualiza tarea seleccionada."""
        if not self.tarea_seleccionada:
            messagebox.showwarning("Selección", "Seleccione una tarea primero")
            return
        
        if not self.validar_formulario():
            return
        
        try:
            dias_map = {
                'Lun': 'lunes', 'Mar': 'martes', 'Mié': 'miércoles',
                'Jue': 'jueves', 'Vie': 'viernes', 'Sáb': 'sábado', 'Dom': 'domingo'
            }
            dias = [dias_map[d] for d, v in self.dias_vars.items() if v.get()]
            
            datos = {
                'nombre': self.entry_nombre.get().strip(),
                'descripcion': self.entry_descripcion.get().strip(),
                'comando': self.entry_comando.get().strip(),
                'hora': self.entry_hora.get().strip(),
                'dias': dias
            }
            
            self.gestor.actualizar_tarea(self.tarea_seleccionada.id, datos)
            self.cargar_lista_tareas()
            
            messagebox.showinfo("Éxito", "Tarea actualizada correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al actualizar: {str(e)}")
    
    def eliminar_tarea(self):
        """Elimina tarea seleccionada."""
        if not self.tarea_seleccionada:
            messagebox.showwarning("Selección", "Seleccione una tarea primero")
            return
        
        if messagebox.askyesno("Confirmar", 
                               f"¿Eliminar tarea '{self.tarea_seleccionada.nombre}'?"):
            self.gestor.eliminar_tarea(self.tarea_seleccionada.id)
            self.cargar_lista_tareas()
            self.limpiar_formulario()
            messagebox.showinfo("Éxito", "Tarea eliminada")
    
    def ejecutar_tarea_seleccionada(self):
        """Ejecuta la tarea seleccionada manualmente."""
        if not self.tarea_seleccionada:
            messagebox.showwarning("Selección", "Seleccione una tarea primero")
            return
        
        self.gestor.ejecutar_tarea(self.tarea_seleccionada)
        messagebox.showinfo("Ejecutando", 
                          f"Tarea '{self.tarea_seleccionada.nombre}' iniciada")
    
    def mostrar_notificacion(self, tarea, estado, mensaje):
        """Muestra notificación de ejecución."""
        self.root.after(0, lambda: self._actualizar_historial_ui(tarea, estado, mensaje))
    
    def _actualizar_historial_ui(self, tarea, estado, mensaje):
        """Actualiza UI con resultado de ejecución."""
        ahora = datetime.now().strftime('%H:%M:%S')
        emoji = "✅" if estado == 'éxito' else "❌"
        
        self.text_historial.insert(tk.END, 
            f"{emoji} [{ahora}] {tarea.nombre}: {estado}\n")
        self.text_historial.insert(tk.END, f"   {mensaje}\n")
        self.text_historial.insert(tk.END, "-" * 50 + "\n")
        self.text_historial.see(tk.END)
        
        self.cargar_lista_tareas()
    
    def limpiar_formulario(self):
        """Limpia todos los campos."""
        self.entry_nombre.delete(0, tk.END)
        self.entry_descripcion.delete(0, tk.END)
        self.entry_comando.delete(0, tk.END)
        self.entry_hora.delete(0, tk.END)
        self.entry_hora.insert(0, "08:00")
        
        for var in self.dias_vars.values():
            var.set(False)
        for dia in ['Lun', 'Mar', 'Mié', 'Jue', 'Vie']:
            if dia in self.dias_vars:
                self.dias_vars[dia].set(True)
        
        self.tarea_seleccionada = None
        self.text_historial.delete(1.0, tk.END)
    
    def cerrar_aplicacion(self):
        """Cierra la aplicación correctamente."""
        self.gestor.detener_planificador()
        self.root.destroy()
    
    def ejecutar(self):
        """Inicia la aplicación."""
        self.root.mainloop()

# ============================================================================
# PUNTO DE ENTRADA
# ============================================================================

if __name__ == "__main__":
    app = AplicacionTareas()
    app.ejecutar()