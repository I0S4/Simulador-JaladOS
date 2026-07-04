"""
process.py - Módulo de Proceso y Página del simulador de SO.
"""

import random
import math

# Estados posibles de un proceso
ESTADO_NUEVO = "nuevo"
ESTADO_LISTO = "listo"
ESTADO_EJECUTANDO = "ejecutando"
ESTADO_BLOQUEADO = "bloqueado"
ESTADO_FINALIZADO = "finalizado"

# Tamaño de marco en KB
TAMANO_MARCO = 32

# Dispositivos E/S
DISPOSITIVOS = {0: "teclado", 1: "impresora", 2: "disco", 3: "monitor", 4: "audifonos"}


class Pagina:
    """Representa una página de un proceso."""

    def __init__(self, pid, numero_pagina, tamano_kb, burst_total_pag, cantidad_interrupciones_pag):
        self.pid = pid
        self.numero_pagina = numero_pagina
        self.tamano = tamano_kb  # Tamaño real de esta página en KB (puede ser < TAMANO_MARCO por fragmentación)
        self.bit_validez = 0     # 0 = en disco, 1 = en RAM
        self.bit_referencia = 0  # 0 = no referenciada, 1 = referenciada
        self.tamano_pagina = TAMANO_MARCO  # Tamaño máximo del marco
        self.numero_desplazamiento = numero_pagina * TAMANO_MARCO
        self.burst_total_pag = burst_total_pag
        self.burst_restante_pag = burst_total_pag
        self.cantidad_interrupciones_pag = cantidad_interrupciones_pag
        self.marco_asignado = None  # Índice del marco en RAM (None si está en disco)

        # Interrupciones E/S programadas para esta página
        # Lista de dicts: {tick_en_pagina, dispositivo, duracion, duracion_restante, activa}
        self.interrupciones_io = []
        self._interrupciones_io_generadas = False

    def generar_interrupciones_io(self):
        """Genera las interrupciones E/S para esta página."""
        if self._interrupciones_io_generadas:
            return
        self._interrupciones_io_generadas = True

        for _ in range(self.cantidad_interrupciones_pag):
            # Tick en el que ocurre la interrupción dentro de la página
            if self.burst_total_pag > 1:
                tick_en_pag = random.randint(0, self.burst_total_pag - 1)
            else:
                tick_en_pag = 0

            # Dispositivo aleatorio
            dispositivo = random.randint(0, 4)

            # Duración de la interrupción
            if self.burst_total_pag > 20:
                duracion = random.randint(15, 20)
            else:
                duracion = random.randint(5, 15)

            self.interrupciones_io.append({
                "tick_en_pagina": tick_en_pag,
                "dispositivo": dispositivo,
                "duracion": duracion,
                "duracion_restante": duracion,
                "activa": False,
                "completada": False,
            })

        # Ordenar por tick en el que ocurren
        self.interrupciones_io.sort(key=lambda x: x["tick_en_pagina"])

    def esta_en_ram(self):
        """Retorna True si la página está en RAM."""
        return self.bit_validez == 1

    def cargar_en_ram(self, marco_idx):
        """Marca la página como cargada en RAM."""
        self.bit_validez = 1
        self.marco_asignado = marco_idx

    def descargar_de_ram(self):
        """Marca la página como descargada de RAM (en disco)."""
        self.bit_validez = 0
        self.marco_asignado = None

    def __repr__(self):
        return (f"Pagina(pid={self.pid}, pag={self.numero_pagina}, "
                f"validez={self.bit_validez}, ref={self.bit_referencia}, "
                f"burst_rest={self.burst_restante_pag})")


class Proceso:
    """Representa un proceso del sistema."""

    _next_pid = 1  # Contador global de PIDs

    @classmethod
    def reset_pid_counter(cls):
        cls._next_pid = 1

    def __init__(self, tamano_kb, burst_total=None):
        self.pid = Proceso._next_pid
        Proceso._next_pid += 1

        self.estado = ESTADO_NUEVO
        self.tamano = tamano_kb  # Tamaño en KB
        self.burst_total = burst_total if burst_total else random.randint(5, 50)
        self.burst_restante = self.burst_total
        self.program_counter = 0  # Dirección Virtual = n_pagina actual
        self.prioridad = self.burst_total  # Menor burst = mayor prioridad (valor menor = más prioritario)
        self.tiempo_llegada = 0  # Se establece al entrar a la cola de listos
        self.errado = False

        # Calcular cantidad de interrupciones
        self.cantidad_interrupciones = self._calcular_interrupciones()

        # Verificar si es un proceso errado
        if random.randint(1, 1000) <= 5:
            self.errado = True

        # Generar páginas
        self.paginas = []
        self._generar_paginas()

        # Estado de ejecución actual
        self.pagina_actual_idx = 0  # Índice de la página que se ejecuta actualmente
        self.ticks_en_pagina_actual = 0  # Instrucciones ejecutadas en la página actual

        # Para E/S
        self.io_dispositivo_actual = None  # Dispositivo que espera el proceso
        self.io_duracion_restante = 0      # Ticks restantes de la interrupción E/S
        self.interrupcion_io_actual = None  # Referencia a la interrupción activa

    def _calcular_interrupciones(self):
        """Calcula la cantidad de interrupciones según las fórmulas especificadas."""
        seed1 = random.randint(0, 999999)
        seed2 = random.randint(0, 999999)
        while seed2 == seed1:
            seed2 = random.randint(0, 999999)

        r1 = random.Random(seed1)
        r2 = random.Random(seed2)

        if self.tamano > 512 and self.burst_total > 20:
            return r1.randint(8, 10) + r2.randint(8, 10)
        elif self.tamano > 512:
            return r1.randint(8, 10) + r2.randint(5, 8)
        elif self.burst_total > 20:
            return r1.randint(5, 8) + r2.randint(8, 10)
        else:
            return r1.randint(5, 8) + r2.randint(5, 8)

    def _generar_paginas(self):
        """Genera las páginas del proceso con distribución de burst e interrupciones."""
        num_paginas = math.ceil(self.tamano / TAMANO_MARCO)
        if num_paginas == 0:
            num_paginas = 1

        # Distribuir burst entre páginas
        burst_por_pagina = []
        burst_restante_dist = self.burst_total
        for i in range(num_paginas):
            if i == num_paginas - 1:
                burst_por_pagina.append(burst_restante_dist)
            else:
                # Distribuir proporcionalmente con algo de aleatoriedad
                promedio = max(1, burst_restante_dist // (num_paginas - i))
                asignado = max(1, random.randint(max(1, promedio - 2), promedio + 2))
                asignado = min(asignado, burst_restante_dist - (num_paginas - i - 1))
                burst_por_pagina.append(asignado)
                burst_restante_dist -= asignado

        # Distribuir interrupciones entre páginas
        interrupciones_por_pagina = [0] * num_paginas
        interrupciones_restantes = self.cantidad_interrupciones
        for i in range(interrupciones_restantes):
            idx = i % num_paginas
            interrupciones_por_pagina[idx] += 1

        # Crear páginas
        tamano_restante = self.tamano
        for i in range(num_paginas):
            tamano_pag = min(TAMANO_MARCO, tamano_restante)
            tamano_restante -= tamano_pag

            pagina = Pagina(
                pid=self.pid,
                numero_pagina=i,
                tamano_kb=tamano_pag,
                burst_total_pag=burst_por_pagina[i],
                cantidad_interrupciones_pag=interrupciones_por_pagina[i],
            )
            pagina.generar_interrupciones_io()
            self.paginas.append(pagina)

    def obtener_pagina_actual(self):
        """Retorna la página que se está ejecutando actualmente."""
        if self.pagina_actual_idx < len(self.paginas):
            return self.paginas[self.pagina_actual_idx]
        return None

    def avanzar_a_siguiente_pagina(self):
        """Avanza el program counter a la siguiente página."""
        self.pagina_actual_idx += 1
        self.ticks_en_pagina_actual = 0
        if self.pagina_actual_idx < len(self.paginas):
            self.program_counter = self.pagina_actual_idx
            return True
        return False  # No hay más páginas

    def ejecutar_tick(self):
        """
        Ejecuta un tick del proceso.
        Retorna: (completado, pagina_completada)
        - completado: True si todo el proceso terminó
        - pagina_completada: True si la página actual terminó
        """
        pagina = self.obtener_pagina_actual()
        if pagina is None:
            return True, False

        pagina.burst_restante_pag -= 1
        self.burst_restante -= 1
        self.ticks_en_pagina_actual += 1
        pagina.bit_referencia = 1

        pagina_completada = False
        if pagina.burst_restante_pag <= 0:
            pagina_completada = True
            # Avanzar a la siguiente página si hay
            if not self.avanzar_a_siguiente_pagina():
                # No hay más páginas, proceso completado
                self.estado = ESTADO_FINALIZADO
                return True, True

        if self.burst_restante <= 0:
            self.estado = ESTADO_FINALIZADO
            return True, pagina_completada

        return False, pagina_completada

    def verificar_interrupcion_io(self):
        """
        Verifica si en el tick actual debe ocurrir una interrupción E/S.
        Retorna la interrupción o None.
        """
        pagina = self.obtener_pagina_actual()
        if pagina is None:
            return None

        ticks_ejecutados_en_pag = pagina.burst_total_pag - pagina.burst_restante_pag
        for interrupcion in pagina.interrupciones_io:
            if (not interrupcion["completada"] and
                not interrupcion["activa"] and
                interrupcion["tick_en_pagina"] == ticks_ejecutados_en_pag):
                return interrupcion
        return None

    def __repr__(self):
        return (f"Proceso(pid={self.pid}, estado={self.estado}, "
                f"tamano={self.tamano}KB, burst_rest={self.burst_restante})")


def crear_proceso_aleatorio():
    """Crea un proceso con tamaño aleatorio entre 32 y 1024 KB (múltiplos de 32 preferidos)."""
    tamano = random.randint(1, 32) * 32  # 32 a 1024 en pasos de 32
    burst = random.randint(5, 50)
    return Proceso(tamano_kb=tamano, burst_total=burst)


def crear_procesos_aleatorios(cantidad=20):
    """Crea múltiples procesos con características aleatorias."""
    procesos = []
    for _ in range(cantidad):
        procesos.append(crear_proceso_aleatorio())
    return procesos
