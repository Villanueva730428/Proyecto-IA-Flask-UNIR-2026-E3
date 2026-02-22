"""Aplicación principal (punto de entrada).

Reglas de este paso (según agents.md):
- Iniciar Flask e implementar SOLO el endpoint GET /tareas (en el Blueprint).
- No implementar otros endpoints todavía.

Este archivo:
- Crea la aplicación Flask.
- Registra el Blueprint de tareas.
- (Opcional) expone una ruta raíz "/" para verificación rápida.
"""

import os
import secrets

from flask import Flask, jsonify

from rutas.rutas_ai import plano_rutas_ai
from rutas.rutas_debug import plano_rutas_debug
from rutas.rutas_tareas import plano_rutas_tareas
from rutas.rutas_user_stories import plano_rutas_user_stories


def crear_aplicacion() -> Flask:
	"""Crea y configura la aplicación Flask.

	Se expone como factory para permitir tests con `pytest` sin necesidad de
	levantar un servidor real.
	"""
	aplicacion = Flask(__name__)

	# Necesario para sesiones/flashes (E3 UI). En dev permite arrancar sin configuración extra.
	aplicacion.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(16)

	# Registro del Blueprint que contiene endpoints CRUD.
	aplicacion.register_blueprint(plano_rutas_tareas)

	# Registro del Blueprint de IA (Entregable 2).
	aplicacion.register_blueprint(plano_rutas_ai)

	# Registro de rutas temporales de depuración (Entregable 3 - FASE 1).
	aplicacion.register_blueprint(plano_rutas_debug)

	# Registro de rutas web de E3 (FASE 4).
	aplicacion.register_blueprint(plano_rutas_user_stories)

	@aplicacion.get("/")
	def inicio():
		"""Ruta raíz opcional para verificar que la app está levantada."""
		return jsonify({"estado": "aplicacion_en_ejecucion"}), 200

	return aplicacion


# Instancia principal de la aplicación Flask (compatibilidad con ejecución directa).
aplicacion = crear_aplicacion()


if __name__ == "__main__":
	# Ejecuta el servidor de desarrollo.
	# debug=True permite recarga automática y mensajes de error útiles.
	aplicacion.run(debug=True)
