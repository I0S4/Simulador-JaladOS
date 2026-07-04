"""
interrupts.py - Sistema de interrupciones del simulador de SO.
"""


# Tipos de interrupción
INT_PAGE_FAULT = "page_fault"
INT_IO_REQUEST = "io_request"
INT_IO_COMPLETE = "io_complete"
INT_ERROR = "error"
INT_TIMER = "timer"


class Interrupcion:
    """Representa una interrupción del sistema."""

    def __init__(self, tipo, proceso=None, pagina=None, dispositivo=None, duracion=0, detalle=""):
        self.tipo = tipo
        self.proceso = proceso
        self.pagina = pagina
        self.dispositivo = dispositivo
        self.duracion = duracion
        self.detalle = detalle

    def __repr__(self):
        pid = self.proceso.pid if self.proceso else "?"
        return f"Interrupcion({self.tipo}, PID={pid}, {self.detalle})"


class InterruptManager:
    """Gestiona las interrupciones del sistema."""

    def __init__(self):
        self.cola_interrupciones = []
        self.log = []  # Historial de interrupciones

    def reset(self):
        """Reinicia el gestor de interrupciones."""
        self.cola_interrupciones.clear()
        self.log.clear()

    def generar_interrupcion(self, tipo, proceso=None, pagina=None, dispositivo=None, duracion=0, detalle=""):
        """Genera una nueva interrupción."""
        interrupcion = Interrupcion(tipo, proceso, pagina, dispositivo, duracion, detalle)
        self.cola_interrupciones.append(interrupcion)
        self.log.append(interrupcion)
        return interrupcion

    def hay_interrupciones(self):
        """Retorna True si hay interrupciones pendientes."""
        return len(self.cola_interrupciones) > 0

    def obtener_siguiente(self):
        """Obtiene y remueve la siguiente interrupción de la cola."""
        if self.cola_interrupciones:
            return self.cola_interrupciones.pop(0)
        return None

    def get_log_reciente(self, n=50):
        """Retorna las últimas n entradas del log."""
        return self.log[-n:]
