"""
page_table.py - Tabla de páginas del simulador de SO.
Arreglo bidimensional indexado por (pid, numero_pagina).
"""


class PageTable:
    """
    Tabla de páginas del sistema.
    Mapea (pid, numero_pagina) → referencia a la página.
    """

    def __init__(self):
        # Diccionario: {pid: {numero_pagina: Pagina}}
        self._tabla = {}

    def reset(self):
        """Reinicia la tabla de páginas."""
        self._tabla = {}

    def registrar_proceso(self, proceso):
        """Registra todas las páginas de un proceso en la tabla."""
        self._tabla[proceso.pid] = {}
        for pagina in proceso.paginas:
            self._tabla[proceso.pid][pagina.numero_pagina] = pagina

    def eliminar_proceso(self, pid):
        """Elimina un proceso de la tabla de páginas."""
        if pid in self._tabla:
            del self._tabla[pid]

    def lookup(self, pid, numero_pagina):
        """
        Busca una página en la tabla.
        Retorna la Página o None si no existe.
        """
        if pid in self._tabla and numero_pagina in self._tabla[pid]:
            return self._tabla[pid][numero_pagina]
        return None

    def get_paginas_proceso(self, pid):
        """Retorna todas las páginas de un proceso."""
        if pid in self._tabla:
            return list(self._tabla[pid].values())
        return []

    def get_todas_las_entradas(self):
        """Retorna todas las entradas de la tabla como lista de tuplas (pid, pagina)."""
        entradas = []
        for pid in sorted(self._tabla.keys()):
            for num_pag in sorted(self._tabla[pid].keys()):
                entradas.append((pid, self._tabla[pid][num_pag]))
        return entradas

    def get_paginas_en_disco(self):
        """Retorna todas las páginas que están en disco (bit_validez = 0)."""
        en_disco = []
        for pid in sorted(self._tabla.keys()):
            for num_pag in sorted(self._tabla[pid].keys()):
                pagina = self._tabla[pid][num_pag]
                if pagina.bit_validez == 0:
                    en_disco.append(pagina)
        return en_disco

    def __repr__(self):
        total = sum(len(pags) for pags in self._tabla.values())
        return f"PageTable({total} páginas, {len(self._tabla)} procesos)"
