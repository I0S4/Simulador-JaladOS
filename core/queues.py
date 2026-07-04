"""
queues.py - Sistema de 8 colas del simulador de SO.
"""

from collections import deque


class SystemQueues:
    """Gestiona las 8 colas del sistema operativo."""

    def __init__(self):
        self.cola_totales = deque()      # Procesos creados, pendientes de admisión
        self.cola_listos = deque()       # Procesos admitidos, esperando CPU
        self.cola_teclado = deque()      # Procesos bloqueados - teclado
        self.cola_impresora = deque()    # Procesos bloqueados - impresora
        self.cola_disco = deque()        # Procesos bloqueados - disco
        self.cola_monitor = deque()      # Procesos bloqueados - monitor
        self.cola_audifonos = deque()    # Procesos bloqueados - audífonos
        self.cola_finalizados = deque()  # Procesos terminados

        # Mapa de dispositivo a cola
        self._colas_io = {
            0: self.cola_teclado,
            1: self.cola_impresora,
            2: self.cola_disco,
            3: self.cola_monitor,
            4: self.cola_audifonos,
        }

        self._nombres_io = {
            0: "teclado",
            1: "impresora",
            2: "disco",
            3: "monitor",
            4: "audifonos",
        }

    def reset(self):
        """Reinicia todas las colas."""
        self.cola_totales.clear()
        self.cola_listos.clear()
        self.cola_teclado.clear()
        self.cola_impresora.clear()
        self.cola_disco.clear()
        self.cola_monitor.clear()
        self.cola_audifonos.clear()
        self.cola_finalizados.clear()

    def agregar_a_totales(self, proceso):
        """Agrega un proceso a la cola de totales."""
        self.cola_totales.append(proceso)

    def agregar_a_listos(self, proceso):
        """Agrega un proceso a la cola de listos."""
        proceso.estado = "listo"
        self.cola_listos.append(proceso)

    def agregar_a_io(self, proceso, dispositivo):
        """Agrega un proceso a la cola del dispositivo E/S especificado."""
        proceso.estado = "bloqueado"
        proceso.io_dispositivo_actual = dispositivo
        self._colas_io[dispositivo].append(proceso)

    def agregar_a_finalizados(self, proceso):
        """Agrega un proceso a la cola de finalizados."""
        proceso.estado = "finalizado"
        self.cola_finalizados.append(proceso)

    def remover_de_listos(self, proceso):
        """Remueve un proceso específico de la cola de listos."""
        try:
            self.cola_listos.remove(proceso)
        except ValueError:
            pass

    def remover_de_io(self, proceso, dispositivo):
        """Remueve un proceso de una cola de E/S."""
        try:
            self._colas_io[dispositivo].remove(proceso)
        except ValueError:
            pass

    def remover_de_totales(self, proceso):
        """Remueve un proceso de la cola de totales."""
        try:
            self.cola_totales.remove(proceso)
        except ValueError:
            pass

    def get_burst_total_listos(self):
        """Retorna la suma de burst_restante de todos los procesos en la cola de listos."""
        return sum(p.burst_restante for p in self.cola_listos)

    def get_nombre_dispositivo(self, dispositivo):
        """Retorna el nombre del dispositivo."""
        return self._nombres_io.get(dispositivo, "desconocido")

    def get_cola_io(self, dispositivo):
        """Retorna la cola del dispositivo E/S."""
        return self._colas_io.get(dispositivo, deque())

    def __repr__(self):
        return (f"Colas(totales={len(self.cola_totales)}, listos={len(self.cola_listos)}, "
                f"finalizados={len(self.cola_finalizados)})")
