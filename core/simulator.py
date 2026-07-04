"""
simulator.py - Motor principal del simulador de SO.
Orquesta CPU, RAM, colas, planificadores e interrupciones.
"""

from core.cpu import CPU
from core.ram import RAM
from core.page_table import PageTable
from core.queues import SystemQueues
from core.scheduler import LongTermScheduler, MediumTermScheduler, ShortTermScheduler
from core.interrupts import InterruptManager, INT_PAGE_FAULT, INT_IO_REQUEST, INT_IO_COMPLETE, INT_ERROR, INT_TIMER
from core.process import (
    Proceso, crear_procesos_aleatorios,
    ESTADO_LISTO, ESTADO_EJECUTANDO, ESTADO_BLOQUEADO, ESTADO_FINALIZADO, ESTADO_NUEVO,
    DISPOSITIVOS,
)


class Simulator:
    """Motor principal del simulador de sistema operativo."""

    def __init__(self, algoritmo_planificacion="FCFS", algoritmo_reemplazo="FIFO",
                 quantum=5, umbral_x=300, expropiativo=False, timer_interval=10):
        # Componentes del sistema
        self.cpu = CPU()
        self.ram = RAM()
        self.page_table = PageTable()
        self.queues = SystemQueues()
        self.interrupt_manager = InterruptManager()

        # Planificadores
        self.long_term = LongTermScheduler(umbral_x=umbral_x)
        self.medium_term = MediumTermScheduler(
            algoritmo=algoritmo_planificacion,
            quantum=quantum,
            expropiativo=expropiativo,
        )
        self.short_term = ShortTermScheduler(algoritmo_reemplazo=algoritmo_reemplazo)

        # Configuración
        self.timer_interval = timer_interval  # Intervalo de interrupción de reloj
        self.algoritmo_planificacion = algoritmo_planificacion
        self.algoritmo_reemplazo = algoritmo_reemplazo

        # Estado
        self.proceso_ejecutando = None
        self.running = False
        self.log_eventos = []
        self.todos_los_procesos = {}  # {pid: Proceso}

        # Procesos bloqueados con su info de E/S
        self.procesos_bloqueados_io = {}  # {pid: {dispositivo, duracion_restante, interrupcion}}
        # Procesos bloqueados por page fault
        self.procesos_bloqueados_pf = {}  # {pid: {pagina, ticks_restantes}}

    def reset(self):
        """Reinicia todo el simulador."""
        self.cpu.reset()
        self.ram.reset()
        self.page_table.reset()
        self.queues.reset()
        self.interrupt_manager.reset()
        self.proceso_ejecutando = None
        self.running = False
        self.log_eventos.clear()
        self.todos_los_procesos.clear()
        self.procesos_bloqueados_io.clear()
        self.procesos_bloqueados_pf.clear()
        Proceso.reset_pid_counter()

    def agregar_proceso(self, proceso):
        """Agrega un proceso al sistema (cola de totales)."""
        proceso.estado = ESTADO_NUEVO
        self.todos_los_procesos[proceso.pid] = proceso
        self.queues.agregar_a_totales(proceso)
        self._log(f"Proceso P{proceso.pid} creado (tam={proceso.tamano}KB, burst={proceso.burst_total})")

    def agregar_procesos_aleatorios(self, cantidad=20):
        """Agrega múltiples procesos aleatorios."""
        procesos = crear_procesos_aleatorios(cantidad)
        for p in procesos:
            self.agregar_proceso(p)
        return procesos

    def step(self):
        """
        Ejecuta UN tick completo del sistema.
        Retorna lista de eventos que ocurrieron.
        """
        eventos = []

        # 1. Tick de la CPU
        self.cpu.tick()
        tick = self.cpu.ticks

        # 2. Interrupción de reloj (timer)
        if tick % self.timer_interval == 0 and tick > 0:
            self._interrupcion_reloj(eventos)

        # 3. Planificador de largo plazo: admitir procesos
        admitidos = self.long_term.admitir_procesos(self.queues, self.page_table, tick)
        for proceso, errado in admitidos:
            if errado:
                eventos.append(f"[Tick {tick}] P{proceso.pid} ERRADO → finalizados")
                self._log(f"P{proceso.pid} errado, enviado a finalizados")
            else:
                eventos.append(f"[Tick {tick}] P{proceso.pid} admitido a listos")
                self._log(f"P{proceso.pid} admitido (burst={proceso.burst_total})")

        # 4. Actualizar procesos bloqueados por E/S
        self._actualizar_bloqueados_io(eventos, tick)

        # 5. Actualizar procesos bloqueados por page fault
        self._actualizar_bloqueados_pf(eventos, tick)

        # 6. Si no hay proceso ejecutando, seleccionar uno
        if self.proceso_ejecutando is None:
            self._seleccionar_proceso(eventos, tick)

        # 7. Ejecutar proceso actual
        if self.proceso_ejecutando is not None:
            self._ejecutar_tick(eventos, tick)

        return eventos

    def _seleccionar_proceso(self, eventos, tick):
        """Selecciona un proceso de la cola de listos para ejecutar."""
        proceso = self.medium_term.seleccionar_proceso(self.queues)
        if proceso is None:
            return

        self.proceso_ejecutando = proceso
        proceso.estado = ESTADO_EJECUTANDO

        # Verificar la página actual del proceso
        pagina = proceso.obtener_pagina_actual()
        if pagina is None:
            # No hay más páginas, finalizar
            proceso.estado = ESTADO_FINALIZADO
            self.queues.agregar_a_finalizados(proceso)
            self.proceso_ejecutando = None
            eventos.append(f"[Tick {tick}] P{proceso.pid} finalizado (sin páginas)")
            self._log(f"P{proceso.pid} finalizado")
            return

        # Planificador de corto plazo: verificar si la página está en RAM
        if not pagina.esta_en_ram():
            # PAGE FAULT
            self._manejar_page_fault(proceso, pagina, eventos, tick)
        else:
            self.cpu.asignar_proceso(proceso, proceso.pagina_actual_idx)
            eventos.append(f"[Tick {tick}] P{proceso.pid} seleccionado para ejecutar")
            self._log(f"P{proceso.pid} ejecutando (pág {pagina.numero_pagina})")

    def _ejecutar_tick(self, eventos, tick):
        """Ejecuta un tick del proceso actual."""
        proceso = self.proceso_ejecutando
        if proceso is None:
            return

        pagina = proceso.obtener_pagina_actual()
        if pagina is None:
            self._finalizar_proceso(proceso, eventos, tick)
            return

        # Verificar si la página está en RAM
        if not pagina.esta_en_ram():
            self._manejar_page_fault(proceso, pagina, eventos, tick)
            return

        # Verificar si hay interrupción E/S pendiente ANTES de ejecutar
        interrupcion_io = proceso.verificar_interrupcion_io()
        if interrupcion_io is not None:
            self._manejar_io_request(proceso, pagina, interrupcion_io, eventos, tick)
            return

        # Ejecutar tick del proceso
        completado, pagina_completada = proceso.ejecutar_tick()
        self.cpu.program_counter = proceso.pagina_actual_idx

        if completado:
            self._finalizar_proceso(proceso, eventos, tick)
            return

        if pagina_completada:
            eventos.append(f"[Tick {tick}] P{proceso.pid} página {pagina.numero_pagina} completada")
            self._log(f"P{proceso.pid} pág {pagina.numero_pagina} completada")
            # La siguiente página puede no estar en RAM
            nueva_pagina = proceso.obtener_pagina_actual()
            if nueva_pagina and not nueva_pagina.esta_en_ram():
                self._manejar_page_fault(proceso, nueva_pagina, eventos, tick)
                return

        # Verificar quantum para Round Robin
        if self.medium_term.algoritmo == "RR":
            if self.medium_term.verificar_quantum():
                # Quantum expirado
                eventos.append(f"[Tick {tick}] P{proceso.pid} quantum expirado → listos")
                self._log(f"P{proceso.pid} quantum expirado")
                proceso.estado = ESTADO_LISTO
                self.queues.agregar_a_listos(proceso)
                self.proceso_ejecutando = None
                self.cpu.liberar()

    def _manejar_page_fault(self, proceso, pagina, eventos, tick):
        """Maneja un page fault."""
        eventos.append(f"[Tick {tick}] PAGE FAULT P{proceso.pid} pág {pagina.numero_pagina}")
        self._log(f"PAGE FAULT P{proceso.pid} pág {pagina.numero_pagina}")

        self.interrupt_manager.generar_interrupcion(
            INT_PAGE_FAULT, proceso=proceso, pagina=pagina,
            detalle=f"pág {pagina.numero_pagina}"
        )

        # Cargar página en RAM
        exito, victima = self.short_term.cargar_pagina(pagina, self.ram)
        if exito:
            if victima:
                eventos.append(f"[Tick {tick}] Reemplazo: pág {victima.numero_pagina} de P{victima.pid} sacada de RAM")
                self._log(f"Reemplazo: P{victima.pid} pág {victima.numero_pagina} → disco")

        # Bloquear proceso
        proceso.estado = ESTADO_BLOQUEADO
        self.procesos_bloqueados_pf[proceso.pid] = {
            "pagina": pagina,
            "ticks_restantes": 3,  # Tiempo de carga de página
        }

        if proceso == self.proceso_ejecutando:
            self.proceso_ejecutando = None
            self.cpu.liberar()
            # Para RR, descartar quantum
            if self.medium_term.algoritmo == "RR":
                self.medium_term.resetear_quantum()

    def _manejar_io_request(self, proceso, pagina, interrupcion, eventos, tick):
        """Maneja una solicitud de E/S."""
        dispositivo = interrupcion["dispositivo"]
        duracion = interrupcion["duracion"]
        nombre_disp = DISPOSITIVOS[dispositivo]

        interrupcion["activa"] = True

        eventos.append(f"[Tick {tick}] E/S P{proceso.pid} → {nombre_disp} ({duracion} ticks)")
        self._log(f"E/S P{proceso.pid} → {nombre_disp} ({duracion} ticks)")

        self.interrupt_manager.generar_interrupcion(
            INT_IO_REQUEST, proceso=proceso, pagina=pagina,
            dispositivo=dispositivo, duracion=duracion,
            detalle=f"→ {nombre_disp}"
        )

        # Bloquear proceso y mover a cola de E/S
        proceso.estado = ESTADO_BLOQUEADO
        self.queues.agregar_a_io(proceso, dispositivo)

        self.procesos_bloqueados_io[proceso.pid] = {
            "dispositivo": dispositivo,
            "duracion_restante": duracion,
            "interrupcion": interrupcion,
        }

        if proceso == self.proceso_ejecutando:
            self.proceso_ejecutando = None
            self.cpu.liberar()
            if self.medium_term.algoritmo == "RR":
                self.medium_term.resetear_quantum()

    def _actualizar_bloqueados_io(self, eventos, tick):
        """Actualiza los procesos bloqueados por E/S."""
        completados = []
        for pid, info in self.procesos_bloqueados_io.items():
            info["duracion_restante"] -= 1
            if info["duracion_restante"] <= 0:
                completados.append(pid)

        for pid in completados:
            info = self.procesos_bloqueados_io.pop(pid)
            proceso = self.todos_los_procesos[pid]
            dispositivo = info["dispositivo"]
            interrupcion_ref = info["interrupcion"]
            interrupcion_ref["completada"] = True
            interrupcion_ref["activa"] = False
            nombre_disp = DISPOSITIVOS[dispositivo]

            self.queues.remover_de_io(proceso, dispositivo)

            self.interrupt_manager.generar_interrupcion(
                INT_IO_COMPLETE, proceso=proceso, dispositivo=dispositivo,
                detalle=f"E/S {nombre_disp} completada"
            )

            eventos.append(f"[Tick {tick}] E/S completada P{pid} ({nombre_disp})")
            self._log(f"E/S completada P{pid} ({nombre_disp})")

            # Verificar expropiación
            if self.proceso_ejecutando and self.medium_term.expropiativo:
                if self.medium_term.verificar_expropiacion(
                    self.proceso_ejecutando, proceso, self.queues
                ):
                    # Expropiar
                    proc_actual = self.proceso_ejecutando
                    proc_actual.estado = ESTADO_LISTO
                    self.queues.agregar_a_listos(proc_actual)
                    eventos.append(f"[Tick {tick}] Expropiación: P{proc_actual.pid} → listos")
                    self._log(f"Expropiación: P{proc_actual.pid} → listos")

                    proceso.estado = ESTADO_EJECUTANDO
                    self.proceso_ejecutando = proceso
                    self.cpu.asignar_proceso(proceso, proceso.pagina_actual_idx)
                    if self.medium_term.algoritmo == "RR":
                        self.medium_term.resetear_quantum()
                    continue

            # No expropiación: proceso vuelve a la cola de listos
            proceso.estado = ESTADO_LISTO
            self.queues.agregar_a_listos(proceso)

    def _actualizar_bloqueados_pf(self, eventos, tick):
        """Actualiza los procesos bloqueados por page fault."""
        completados = []
        for pid, info in self.procesos_bloqueados_pf.items():
            info["ticks_restantes"] -= 1
            if info["ticks_restantes"] <= 0:
                completados.append(pid)

        for pid in completados:
            info = self.procesos_bloqueados_pf.pop(pid)
            proceso = self.todos_los_procesos[pid]

            eventos.append(f"[Tick {tick}] Page fault resuelto P{pid}")
            self._log(f"Page fault resuelto P{pid}")

            # Verificar expropiación
            if self.proceso_ejecutando and self.medium_term.expropiativo:
                if self.medium_term.verificar_expropiacion(
                    self.proceso_ejecutando, proceso, self.queues
                ):
                    proc_actual = self.proceso_ejecutando
                    proc_actual.estado = ESTADO_LISTO
                    self.queues.agregar_a_listos(proc_actual)
                    eventos.append(f"[Tick {tick}] Expropiación PF: P{proc_actual.pid} → listos")

                    proceso.estado = ESTADO_EJECUTANDO
                    self.proceso_ejecutando = proceso
                    self.cpu.asignar_proceso(proceso, proceso.pagina_actual_idx)
                    if self.medium_term.algoritmo == "RR":
                        self.medium_term.resetear_quantum()
                    continue

            # Sin expropiación: proceso vuelve a la cola de listos
            proceso.estado = ESTADO_LISTO
            self.queues.agregar_a_listos(proceso)

    def _finalizar_proceso(self, proceso, eventos, tick):
        """Finaliza un proceso."""
        proceso.estado = ESTADO_FINALIZADO
        self.queues.agregar_a_finalizados(proceso)

        # Descargar todas las páginas de RAM
        for pagina in proceso.paginas:
            if pagina.esta_en_ram():
                self.ram.descargar_pagina(pagina)

        # Eliminar de la tabla de páginas
        self.page_table.eliminar_proceso(proceso.pid)

        if proceso == self.proceso_ejecutando:
            self.proceso_ejecutando = None
            self.cpu.liberar()

        eventos.append(f"[Tick {tick}] P{proceso.pid} FINALIZADO")
        self._log(f"P{proceso.pid} FINALIZADO (burst total={proceso.burst_total})")

    def _interrupcion_reloj(self, eventos):
        """Maneja la interrupción de reloj (timer)."""
        tick = self.cpu.ticks

        # Resetear bits de referencia de todas las páginas en RAM
        for pagina in self.ram.get_paginas_en_ram():
            pagina.bit_referencia = 0

        self.interrupt_manager.generar_interrupcion(
            INT_TIMER, detalle=f"Tick {tick}"
        )
        eventos.append(f"[Tick {tick}] Interrupción de reloj - bits de referencia reseteados")

    def _log(self, mensaje):
        """Agrega un mensaje al log de eventos."""
        self.log_eventos.append(f"[Tick {self.cpu.ticks}] {mensaje}")

    def hay_procesos_pendientes(self):
        """Retorna True si hay procesos sin finalizar."""
        return (len(self.queues.cola_totales) > 0 or
                len(self.queues.cola_listos) > 0 or
                self.proceso_ejecutando is not None or
                len(self.procesos_bloqueados_io) > 0 or
                len(self.procesos_bloqueados_pf) > 0 or
                any(len(self.queues.get_cola_io(d)) > 0 for d in range(5)))

    def get_estado_sistema(self):
        """Retorna un dict con el estado completo del sistema."""
        return {
            "tick": self.cpu.ticks,
            "cpu_pc": self.cpu.program_counter,
            "cpu_proceso": self.cpu.proceso_actual,
            "ram_marcos_libres": self.ram.get_marcos_libres(),
            "ram_marcos": [(i, p.pid if p else None, p.numero_pagina if p else None)
                          for i, p in enumerate(self.ram.marcos)],
            "proceso_ejecutando": self.proceso_ejecutando,
            "cola_totales": list(self.queues.cola_totales),
            "cola_listos": list(self.queues.cola_listos),
            "cola_finalizados": list(self.queues.cola_finalizados),
            "colas_io": {d: list(self.queues.get_cola_io(d)) for d in range(5)},
            "tabla_paginas": self.page_table.get_todas_las_entradas(),
            "paginas_disco": self.page_table.get_paginas_en_disco(),
            "bloqueados_io": dict(self.procesos_bloqueados_io),
            "bloqueados_pf": dict(self.procesos_bloqueados_pf),
        }
