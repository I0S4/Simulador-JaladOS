"""
scheduler.py - Planificadores del simulador de SO.
Implementa planificadores de largo, mediano y corto plazo.
"""

from core.process import ESTADO_LISTO, ESTADO_EJECUTANDO, ESTADO_BLOQUEADO, ESTADO_FINALIZADO


class LongTermScheduler:
    """
    Planificador de largo plazo.
    Admite procesos de cola_totales → cola_listos.
    Si la suma de burst en listos > umbral X, no admite más.
    """

    def __init__(self, umbral_x=300):
        self.umbral_x = umbral_x

    def admitir_procesos(self, queues, page_table, tick_actual):
        """
        Intenta admitir procesos de totales a listos.
        Retorna lista de procesos admitidos.
        """
        admitidos = []
        while queues.cola_totales:
            burst_total_listos = queues.get_burst_total_listos()
            if burst_total_listos >= self.umbral_x:
                break  # No admitir más

            proceso = queues.cola_totales[0]

            # Verificar si cabe
            if burst_total_listos + proceso.burst_restante > self.umbral_x:
                break

            # Admitir proceso
            queues.cola_totales.popleft()

            # Verificar si es errado
            if proceso.errado:
                proceso.estado = ESTADO_FINALIZADO
                queues.agregar_a_finalizados(proceso)
                page_table.registrar_proceso(proceso)
                admitidos.append((proceso, True))  # True = errado
                continue

            proceso.estado = ESTADO_LISTO
            proceso.tiempo_llegada = tick_actual
            queues.agregar_a_listos(proceso)
            page_table.registrar_proceso(proceso)
            admitidos.append((proceso, False))

        return admitidos


class MediumTermScheduler:
    """
    Planificador de mediano plazo.
    Selecciona un proceso de la cola de listos usando el algoritmo configurado.
    """

    def __init__(self, algoritmo="FCFS", quantum=5, expropiativo=False):
        self.algoritmo = algoritmo  # "FCFS", "SJF", "RR", "PRIORIDADES"
        self.quantum = quantum
        self.quantum_restante = quantum
        self.expropiativo = expropiativo

    def seleccionar_proceso(self, queues):
        """
        Selecciona un proceso de la cola de listos según el algoritmo.
        Retorna el proceso seleccionado o None.
        """
        if not queues.cola_listos:
            return None

        if self.algoritmo == "FCFS":
            return self._seleccionar_fcfs(queues)
        elif self.algoritmo == "SJF":
            return self._seleccionar_sjf(queues)
        elif self.algoritmo == "RR":
            return self._seleccionar_rr(queues)
        elif self.algoritmo == "PRIORIDADES":
            return self._seleccionar_prioridades(queues)
        return None

    def _seleccionar_fcfs(self, queues):
        """FCFS: El primer proceso en llegar."""
        proceso = queues.cola_listos.popleft()
        proceso.estado = ESTADO_EJECUTANDO
        return proceso

    def _seleccionar_sjf(self, queues):
        """SJF: El proceso con menor burst_restante."""
        lista = list(queues.cola_listos)
        proceso = min(lista, key=lambda p: p.burst_restante)
        queues.remover_de_listos(proceso)
        proceso.estado = ESTADO_EJECUTANDO
        return proceso

    def _seleccionar_rr(self, queues):
        """Round Robin: FCFS con quantum."""
        proceso = queues.cola_listos.popleft()
        proceso.estado = ESTADO_EJECUTANDO
        self.quantum_restante = self.quantum
        return proceso

    def _seleccionar_prioridades(self, queues):
        """Prioridades: El proceso con menor burst (mayor prioridad)."""
        lista = list(queues.cola_listos)
        proceso = min(lista, key=lambda p: p.prioridad)
        queues.remover_de_listos(proceso)
        proceso.estado = ESTADO_EJECUTANDO
        return proceso

    def verificar_quantum(self):
        """
        Para Round Robin: verifica si se agotó el quantum.
        Retorna True si se agotó.
        """
        if self.algoritmo != "RR":
            return False
        self.quantum_restante -= 1
        return self.quantum_restante <= 0

    def resetear_quantum(self):
        """Resetea el quantum para Round Robin."""
        self.quantum_restante = self.quantum

    def verificar_expropiacion(self, proceso_ejecutando, proceso_desbloqueado, queues):
        """
        Verifica si debe ocurrir expropiación cuando un proceso se desbloquea.
        Retorna True si se debe expropiar.
        """
        if not self.expropiativo:
            return False

        if self.algoritmo == "SJF":
            return proceso_desbloqueado.burst_restante < proceso_ejecutando.burst_restante
        elif self.algoritmo == "PRIORIDADES":
            return proceso_desbloqueado.prioridad < proceso_ejecutando.prioridad

        return False


class ShortTermScheduler:
    """
    Planificador de corto plazo.
    Gestiona la carga de páginas en RAM y los algoritmos de reemplazo.
    """

    def __init__(self, algoritmo_reemplazo="FIFO"):
        self.algoritmo_reemplazo = algoritmo_reemplazo  # "FIFO", "SEGUNDA_OPORTUNIDAD"

    def cargar_pagina(self, pagina, ram):
        """
        Intenta cargar una página en RAM.
        Retorna: (exito, pagina_victima)
        - exito: True si se cargó
        - pagina_victima: la página que fue reemplazada (o None)
        """
        if ram.hay_espacio():
            ram.cargar_pagina(pagina)
            return True, None

        # No hay espacio, aplicar algoritmo de reemplazo
        if self.algoritmo_reemplazo == "FIFO":
            victima = ram.reemplazo_fifo(pagina)
            return True, victima
        elif self.algoritmo_reemplazo == "SEGUNDA_OPORTUNIDAD":
            victima = ram.reemplazo_segunda_oportunidad(pagina)
            return True, victima

        return False, None
