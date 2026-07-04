"""
ram.py - Módulo de la RAM del simulador de SO.
Gestiona los marcos físicos de la memoria.
"""

from collections import deque


# Constantes de RAM
RAM_TOTAL_KB = 1024
TAMANO_MARCO_KB = 32
TOTAL_MARCOS = RAM_TOTAL_KB // TAMANO_MARCO_KB  # 32 marcos


class RAM:
    """Representa la memoria RAM del sistema con marcos de tamaño fijo."""

    def __init__(self):
        # Cada marco es None (libre) o una referencia a una Página
        self.marcos = [None] * TOTAL_MARCOS
        # Cola FIFO para algoritmos de reemplazo
        self.cola_fifo = deque()

    def reset(self):
        """Reinicia la RAM."""
        self.marcos = [None] * TOTAL_MARCOS
        self.cola_fifo = deque()

    def hay_espacio(self):
        """Retorna True si hay al menos un marco libre."""
        return None in self.marcos

    def get_marcos_libres(self):
        """Retorna la cantidad de marcos libres."""
        return self.marcos.count(None)

    def get_marco_libre(self):
        """Retorna el índice del primer marco libre, o -1 si no hay."""
        for i, marco in enumerate(self.marcos):
            if marco is None:
                return i
        return -1

    def cargar_pagina(self, pagina):
        """
        Carga una página en un marco libre de la RAM.
        Retorna el índice del marco o -1 si no hay espacio.
        """
        marco_idx = self.get_marco_libre()
        if marco_idx == -1:
            return -1

        self.marcos[marco_idx] = pagina
        pagina.cargar_en_ram(marco_idx)
        self.cola_fifo.append(pagina)
        return marco_idx

    def descargar_pagina(self, pagina):
        """Descarga una página de la RAM."""
        if pagina.marco_asignado is not None and pagina.marco_asignado < TOTAL_MARCOS:
            self.marcos[pagina.marco_asignado] = None
            pagina.descargar_de_ram()
            # Remover de cola FIFO si está
            try:
                self.cola_fifo.remove(pagina)
            except ValueError:
                pass

    def reemplazo_fifo(self, nueva_pagina):
        """
        Aplica algoritmo FIFO de reemplazo de página.
        Saca la página más antigua y coloca la nueva.
        Retorna la página sacada.
        """
        if not self.cola_fifo:
            return None

        pagina_victima = self.cola_fifo.popleft()
        marco_idx = pagina_victima.marco_asignado

        # Descargar víctima
        pagina_victima.descargar_de_ram()

        # Cargar nueva página
        self.marcos[marco_idx] = nueva_pagina
        nueva_pagina.cargar_en_ram(marco_idx)
        self.cola_fifo.append(nueva_pagina)

        return pagina_victima

    def reemplazo_segunda_oportunidad(self, nueva_pagina):
        """
        Aplica algoritmo de Segunda Oportunidad (reloj) de reemplazo de página.
        Verifica bit R: si 0 → saca la página, si 1 → resetea a 0 y pasa al final.
        Retorna la página sacada.
        """
        if not self.cola_fifo:
            return None

        intentos = 0
        max_intentos = len(self.cola_fifo) * 2  # Prevenir loop infinito

        while intentos < max_intentos:
            pagina_candidata = self.cola_fifo[0]

            if pagina_candidata.bit_referencia == 0:
                # Bit R = 0: sacar esta página
                self.cola_fifo.popleft()
                marco_idx = pagina_candidata.marco_asignado
                pagina_candidata.descargar_de_ram()

                # Cargar nueva página
                self.marcos[marco_idx] = nueva_pagina
                nueva_pagina.cargar_en_ram(marco_idx)
                self.cola_fifo.append(nueva_pagina)

                return pagina_candidata
            else:
                # Bit R = 1: resetear a 0 y mover al final
                pagina_candidata.bit_referencia = 0
                self.cola_fifo.popleft()
                self.cola_fifo.append(pagina_candidata)

            intentos += 1

        # Si todos tienen bit R = 1, forzar FIFO
        return self.reemplazo_fifo(nueva_pagina)

    def get_paginas_en_ram(self):
        """Retorna lista de páginas actualmente en RAM."""
        return [p for p in self.marcos if p is not None]

    def __repr__(self):
        ocupados = TOTAL_MARCOS - self.get_marcos_libres()
        return f"RAM({ocupados}/{TOTAL_MARCOS} marcos ocupados)"
