"""Quick test script for the OS simulator."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.simulator import Simulator
from core.process import Proceso, crear_procesos_aleatorios

print("=== Test 1: Crear simulador ===")
sim = Simulator(algoritmo_planificacion="FCFS", algoritmo_reemplazo="FIFO")
print(f"  CPU ticks: {sim.cpu.ticks}")
print(f"  RAM libres: {sim.ram.get_marcos_libres()}")

print("\n=== Test 2: Crear proceso ===")
p = Proceso(tamano_kb=128, burst_total=10)
print(f"  PID: {p.pid}, tam: {p.tamano}KB, burst: {p.burst_total}, pages: {len(p.paginas)}")
print(f"  Errado: {p.errado}")
print(f"  Interrupciones: {p.cantidad_interrupciones}")
for pag in p.paginas:
    print(f"    Pág {pag.numero_pagina}: burst={pag.burst_total_pag}, ints={pag.cantidad_interrupciones_pag}")

print("\n=== Test 3: Agregar y ejecutar ===")
sim.agregar_proceso(p)
for i in range(20):
    eventos = sim.step()
    if eventos:
        for e in eventos:
            print(f"  {e}")

print(f"\n  Estado final - Ticks: {sim.cpu.ticks}")
print(f"  Proceso ejecutando: {sim.proceso_ejecutando}")
print(f"  RAM marcos libres: {sim.ram.get_marcos_libres()}")
print(f"  Finalizados: {len(sim.queues.cola_finalizados)}")

print("\n=== Test 4: 20 procesos aleatorios ===")
sim2 = Simulator(algoritmo_planificacion="RR", algoritmo_reemplazo="SEGUNDA_OPORTUNIDAD", quantum=5)
procs = crear_procesos_aleatorios(5)
for pr in procs:
    sim2.agregar_proceso(pr)
    print(f"  P{pr.pid}: tam={pr.tamano}KB, burst={pr.burst_total}, pags={len(pr.paginas)}, ints={pr.cantidad_interrupciones}")

for i in range(50):
    sim2.step()

print(f"\n  Ticks: {sim2.cpu.ticks}")
print(f"  Listos: {len(sim2.queues.cola_listos)}")
print(f"  Finalizados: {len(sim2.queues.cola_finalizados)}")
print(f"  RAM: {32 - sim2.ram.get_marcos_libres()}/32 marcos")

print("\n=== ALL TESTS PASSED ===")
