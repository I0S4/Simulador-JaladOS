"""
cpu.py - Módulo de la CPU del simulador de SO.
Contiene el program counter y los ticks ejecutados.
"""


class CPU:
    """Representa la CPU del sistema."""

    def __init__(self):
        self.program_counter = 0  # Dirección virtual = n_pagina (sin offset)
        self.ticks = 0            # Ticks ejecutados desde que se cargó el SO
        self.proceso_actual = None  # PID del proceso en ejecución
        self._offset_en_pagina = 0  # Valor adicional: instrucciones ejecutadas dentro de la página actual

    def reset(self):
        """Reinicia la CPU a su estado inicial."""
        self.program_counter = 0
        self.ticks = 0
        self.proceso_actual = None
        self._offset_en_pagina = 0

    def asignar_proceso(self, proceso, pagina_idx):
        """Asigna un proceso a la CPU y establece el program counter."""
        self.proceso_actual = proceso.pid
        self.program_counter = pagina_idx
        self._offset_en_pagina = pagina_idx  # Se usa el índice de la página actual

    def tick(self):
        """Ejecuta un tick de la CPU. Retorna True si se completó."""
        self.ticks += 1
        return True

    def liberar(self):
        """Libera la CPU (ningún proceso en ejecución)."""
        self.proceso_actual = None
        self.program_counter = 0
        self._offset_en_pagina = 0

    def __repr__(self):
        return (f"CPU(PC={self.program_counter}, ticks={self.ticks}, "
                f"proceso={self.proceso_actual})")
