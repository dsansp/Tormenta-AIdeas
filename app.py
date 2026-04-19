"""
Backend Flask para Sistema de Juicio Multi-Modelo
====================================================
Expone endpoints para ejecutar el sistema de juicio desde el frontend.
"""

from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
import json
import threading
import queue
import time
from datetime import datetime
from typing import List, Dict, Optional

# Importar desde agents_judegement.py
from agents_judegement import (
    MultiModelJudge, 
    agents_judgement,
    PROVIDERS,
    DEFAULT_PARTICIPANT_MODELS,
    DEFAULT_JUDGE_MODEL
)
from ollama_models import omodels
from openrouter_models import rmodels

app = Flask(__name__)
CORS(app)


# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

def get_all_available_models() -> List[Dict]:
    """Obtiene todos los modelos disponibles de todos los proveedores."""
    all_models = []
    
    # Modelos de Ollama
    for model in omodels.ALL:
        all_models.append({
            "id": model["model"],
            "name": model["name"],
            "provider": model["provider"]
        })
    
    # Modelos de OpenRouter
    for model in rmodels.ALL:
        all_models.append({
            "id": model["model"],
            "name": model["name"],
            "provider": model["provider"]
        })
    
    return all_models


def get_available_providers() -> List[Dict]:
    """Obtiene los proveedores disponibles y su estado."""
    providers = []
    for name, config in PROVIDERS.items():
        providers.append({
            "name": name,
            "base_url": config["base_url"],
            "has_api_key": bool(config["api_key"])
        })
    return providers


# ============================================================================
# RUTAS DE LA APLICACIÓN
# ============================================================================

@app.route('/')
def index():
    """Sirve la página principal."""
    return render_template('index.html')


@app.route('/api/models', methods=['GET'])
def get_models():
    """Retorna todos los modelos disponibles."""
    try:
        models = get_all_available_models()
        return jsonify({
            "success": True,
            "models": models
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/providers', methods=['GET'])
def get_providers():
    """Retorna los proveedores disponibles."""
    try:
        providers = get_available_providers()
        return jsonify({
            "success": True,
            "providers": providers
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/default-config', methods=['GET'])
def get_default_config():
    """Retorna la configuración por defecto de modelos."""
    try:
        # Obtener todos los modelos para encontrar el ID correcto
        all_models = get_all_available_models()
        
        participants = []
        for default_m in DEFAULT_PARTICIPANT_MODELS:
            # Buscar el modelo en la lista completa para obtener el ID
            matching_model = next(
                (m for m in all_models if m['provider'] == default_m['provider'] and m['name'] == default_m['name']),
                None
            )
            if matching_model:
                participants.append({
                    "name": matching_model["name"],
                    "model": matching_model["id"],  # Usar 'id' para consistencia con el frontend
                    "provider": matching_model["provider"]
                })
        
        judge = None
        if DEFAULT_JUDGE_MODEL:
            matching_judge = next(
                (m for m in all_models if m['provider'] == DEFAULT_JUDGE_MODEL['provider'] and m['name'] == DEFAULT_JUDGE_MODEL['name']),
                None
            )
            if matching_judge:
                judge = {
                    "name": matching_judge["name"],
                    "model": matching_judge["id"],
                    "provider": matching_judge["provider"]
                }
        
        return jsonify({
            "success": True,
            "participants": participants,
            "judge": judge
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/run-judgement', methods=['POST'])
def run_judgement():
    """
    Ejecuta el sistema de juicio multi-modelo con streaming de progreso.
    
    Espera JSON con:
    - question: str (requerido)
    - participant_models: list (opcional)
    - judge_model: dict (opcional)
    - max_debate_rounds: int (opcional, default 2)
    """
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({
                "success": False,
                "error": "Se requiere el parámetro 'question'"
            }), 400
        
        question = data['question']
        participant_models = data.get('participant_models', None)
        judge_model = data.get('judge_model', None)
        max_debate_rounds = data.get('max_debate_rounds', 2)
        
        # Parsear modelos personalizados si se proporcionan
        if participant_models:
            # Asegurar que cada modelo tiene el formato correcto
            parsed_models = []
            for m in participant_models:
                if isinstance(m, dict) and all(k in m for k in ['provider', 'model', 'name']):
                    parsed_models.append(m)
            participant_models = parsed_models if parsed_models else None
        
        if judge_model:
            if not all(k in judge_model for k in ['provider', 'model', 'name']):
                judge_model = None
        
        # Ejecutar el juicio
        result = agents_judgement(
            question=question,
            participant_models=participant_models,
            judge_model=judge_model,
            max_debate_rounds=max_debate_rounds
        )
        
        return jsonify({
            "success": True,
            "result": result
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/run-judgement-stream', methods=['POST'])
def run_judgement_stream():
    """
    Ejecuta el sistema de juicio con streaming de progreso en tiempo real.
    
    Usa Server-Sent Events (SSE) para enviar actualizaciones del progreso.
    """
    def generate():
        try:
            data = request.get_json()
            
            if not data or 'question' not in data:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Se requiere el parámetro question'})}\n\n"
                return
            
            question = data['question']
            participant_models = data.get('participant_models', None)
            judge_model = data.get('judge_model', None)
            max_debate_rounds = data.get('max_debate_rounds', 2)
            
            # Parsear modelos personalizados si se proporcionan
            if participant_models:
                parsed_models = []
                for m in participant_models:
                    if isinstance(m, dict) and all(k in m for k in ['provider', 'model', 'name']):
                        parsed_models.append(m)
                participant_models = parsed_models if parsed_models else None
            
            if judge_model:
                if not all(k in judge_model for k in ['provider', 'model', 'name']):
                    judge_model = None
            
            # Crear instancia del juez con callback de progreso
            class StreamingJudge(MultiModelJudge):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    self.event_queue = queue.Queue()
                
                def _log(self, message: str, level: str = "INFO"):
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    entry = f"[{timestamp}] [{level}] {message}"
                    self.log_entries.append(entry)
                    print(entry)
                    # Enviar evento de log
                    self.event_queue.put({
                        'type': 'log',
                        'message': entry
                    })
            
            # Crear el juez
            judge = StreamingJudge(
                participant_models=participant_models,
                judge_model=judge_model,
                max_debate_rounds=max_debate_rounds
            )
            
            # Enviar evento de inicio
            yield f"data: {json.dumps({'type': 'start', 'message': 'Iniciando juicio multi-modelo...', 'question': question[:100]})}\n\n"
            
            # Fase 1: Respuestas iniciales
            yield f"data: {json.dumps({'type': 'phase', 'phase': 'initial_responses', 'message': 'Obteniendo respuestas iniciales de todos los modelos...'})}\n\n"
            
            initial_responses = judge.get_initial_responses(question)
            
            # Enviar cada respuesta inicial
            for model_name, response in initial_responses.items():
                yield f"data: {json.dumps({'type': 'initial_response', 'model': model_name, 'response': response})}\n\n"
            
            # Fase 2: Primera evaluación del juez
            yield f"data: {json.dumps({'type': 'phase', 'phase': 'judge_evaluation', 'message': 'El juez está evaluando las respuestas...'})}\n\n"
            
            first_objections = judge.get_judge_evaluation(question, initial_responses)
            yield f"data: {json.dumps({'type': 'judge_evaluation', 'evaluation': first_objections})}\n\n"
            
            # Fase 3: Rondas de debate
            debate_history = []
            all_objections = [first_objections]
            current_responses = initial_responses
            
            for round_num in range(max_debate_rounds):
                yield f"data: {json.dumps({'type': 'phase', 'phase': 'debate_round', 'round': round_num + 1, 'total_rounds': max_debate_rounds, 'message': f'Ronda de debate {round_num + 1}/{max_debate_rounds}...'})}\n\n"
                
                new_responses = judge.conduct_debate_round(question, current_responses, all_objections[-1])
                debate_history.append(new_responses)
                
                # Enviar respuestas de esta ronda
                for model_name, response in new_responses.items():
                    yield f"data: {json.dumps({'type': 'debate_response', 'round': round_num + 1, 'model': model_name, 'response': response})}\n\n"
                
                new_objections = judge.get_judge_evaluation(question, new_responses)
                all_objections.append(new_objections)
                yield f"data: {json.dumps({'type': 'round_evaluation', 'round': round_num + 1, 'evaluation': new_objections})}\n\n"
                
                current_responses = new_responses
            
            # Fase 4: Consenso final
            yield f"data: {json.dumps({'type': 'phase', 'phase': 'consensus', 'message': 'El juez está emitiendo el consenso final...'})}\n\n"
            
            final_consensus = judge.get_final_consensus(question, debate_history, all_objections)
            yield f"data: {json.dumps({'type': 'consensus', 'consensus': final_consensus})}\n\n"
            
            # Generar reporte
            report = judge._generate_markdown_report(
                question, initial_responses, first_objections, 
                debate_history, final_consensus
            )
            
            # Evento de completado
            yield f"data: {json.dumps({'type': 'complete', 'report': report})}\n\n"
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


# ============================================================================
# INICIO DE LA APLICACIÓN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🏛️  SERVIDOR DE JUICIO MULTI-MODELO")
    print("="*60)
    print("\nEndpoints disponibles:")
    print("  GET  /                      - Página principal")
    print("  GET  /api/models            - Modelos disponibles")
    print("  GET  /api/providers         - Proveedores disponibles")
    print("  GET  /api/default-config    - Configuración por defecto")
    print("  POST /api/run-judgement     - Ejecutar juicio (JSON)")
    print("  POST /api/run-judgement-stream - Ejecutar con streaming (SSE)")
    print("\n" + "-"*60 + "\n")
    
    app.run(debug=True, port=5000, threaded=True)