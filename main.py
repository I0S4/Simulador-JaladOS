"""
Simulador de Sistema Operativo con Gestión de Memoria Paginada.
Punto de entrada principal.
"""

import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.app import run_app


if __name__ == "__main__":
    run_app()
