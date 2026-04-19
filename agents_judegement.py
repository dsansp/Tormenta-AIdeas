"""
Sistema de Juicio Multi-Modelo
==============================
Permite usar varios modelos de distintos proveedores para responder una pregunta,
un modelo juez evalúa las respuestas, emite objeciones, y se llega a un consenso.
"""

import os
from openai import OpenAI
from datetime import datetime
from typing import List, Dict, Optional
import json
import argparse
from dotenv import load_dotenv
from ollama_models import omodels
from openrouter_models import rmodels


# ============================================================================
# CONFIGURACIÓN DE PROVEEDORES Y MODELOS
# ============================================================================


load_dotenv(override=True)


# Configuración de proveedores disponibles
PROVIDERS = {
    "ollama": {
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        "api_key": os.getenv("OLLAMA_API_KEY", "ollama"),
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key": os.getenv("OPENROUTER_API_KEY", ""),
    },
    "huggingface": {
        "base_url": "https://api-inference.huggingface.co/models/",
        "api_key": os.getenv("HUGGINGFACE_API_KEY", ""),
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key": os.getenv("OPENAI_API_KEY", ""),
    }
}

# Modelos participantes por defecto (pueden ser de diferentes proveedores)
DEFAULT_PARTICIPANT_MODELS = [
    omodels.glm5,
    omodels.gemma4,
    omodels.deepseek,
    omodels.cogito,
    omodels.devstral,
    omodels.qwen3_coder,
    # rmodels.openrouterfree,
   
]

# Modelo juez por defecto
DEFAULT_JUDGE_MODEL = omodels.gpt_oss


# ============================================================================
# FUNCIONES DE CLIENTE PARA CADA PROVEEDOR
# ============================================================================

def get_client(provider: str) -> OpenAI:
    """Obtiene el cliente OpenAI configurado para el proveedor especificado."""
    config = PROVIDERS.get(provider)
    if not config:
        raise ValueError(f"Proveedor no soportado: {provider}")
    return OpenAI(base_url=config["base_url"], api_key=config["api_key"])


def call_model(client: OpenAI, model: str, messages: List[Dict], temperature: float = 0.7) -> str:
    """Llama a un modelo con los mensajes dados y retorna la respuesta."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"ERROR al llamar al modelo: {str(e)}"


# ============================================================================
# SISTEMA DE JUICIO MULTI-MODELO
# ============================================================================

class MultiModelJudge:
    """Sistema de juicio con múltiples modelos que debate hasta llegar a consenso."""
    
    def __init__(
        self, 
        participant_models: List[Dict] = None,
        judge_model: Dict = None,
        max_debate_rounds: int = 3
    ):
        self.participant_models = participant_models or DEFAULT_PARTICIPANT_MODELS
        self.judge_model = judge_model or DEFAULT_JUDGE_MODEL
        self.max_debate_rounds = max_debate_rounds
        self.log_entries: List[str] = []
        
        # Crear clientes para cada proveedor usado
        self.clients = {}
        for model_config in self.participant_models + [self.judge_model]:
            provider = model_config["provider"]
            if provider not in self.clients:
                self.clients[provider] = get_client(provider)
    
    def _log(self, message: str, level: str = "INFO"):
        """Añade una entrada al log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] [{level}] {message}"
        self.log_entries.append(entry)
        print(entry)
    
    def _generate_markdown_report(self, question: str, responses: Dict, 
                                   objections: str, debate_history: List[Dict],
                                   final_consensus: str) -> str:
        """Genera un reporte detallado en formato Markdown."""
        report = []
        report.append("# 📋 REPORTE DE JUICIO MULTI-MODELO\n")
        report.append(f"**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append(f"**Pregunta:** {question}\n")
        
        report.append("\n---\n")
        report.append("\n## 🤖 Modelos Participantes\n")
        for model in self.participant_models:
            report.append(f"- **{model['name']}** ({model['model']})\n")
        report.append(f"\n**Juez:** {self.judge_model['name']} ({self.judge_model['model']})\n")
        
        report.append("\n---\n")
        report.append("\n## 📝 Respuestas Iniciales\n")
        for model_name, response in responses.items():
            report.append(f"\n### {model_name}\n")
            report.append(f"> {response}\n")
        
        report.append("\n---\n")
        report.append("\n## ⚖️ Evaluación del Juez (Objeciones)\n")
        report.append(f"{objections}\n")
        
        if debate_history:
            report.append("\n---\n")
            report.append("\n## 💬 Rondas de Debate\n")
            for i, round_data in enumerate(debate_history, 1):
                report.append(f"\n### Ronda {i}\n")
                for model_name, response in round_data.items():
                    report.append(f"\n**{model_name}:**\n{response}\n")
        
        report.append("\n---\n")
        report.append("\n## ✅ CONSENSO FINAL\n")
        report.append(f"{final_consensus}\n")
        
        report.append("\n---\n")
        report.append("\n## 📊 Log de Ejecución\n")
        report.append("```\n")
        report.append("\n".join(self.log_entries))
        report.append("\n```\n")
        
        return "".join(report)
    
    def get_initial_responses(self, question: str) -> Dict[str, str]:
        """Obtiene respuestas iniciales de todos los modelos participantes."""
        self._log("Obteniendo respuestas iniciales de todos los modelos...")
        responses = {}
        
        for model_config in self.participant_models:
            client = self.clients[model_config["provider"]]
            model_name = model_config["name"]
            
            self._log(f"Preguntando a {model_name}...")
            
            messages = [
                {"role": "system", "content": "Eres un asistente experto que responde de manera clara y concisa. Proporciona respuestas bien fundamentadas y razonadas."},
                {"role": "user", "content": question}
            ]
            
            response = call_model(client, model_config["model"], messages)
            responses[model_name] = response
            self._log(f"Respuesta recibida de {model_name} ({len(response)} caracteres)")
        
        return responses
    
    def get_judge_evaluation(self, question: str, responses: Dict[str, str]) -> str:
        """El juez evalúa todas las respuestas y emite objeciones/críticas."""
        self._log("El juez está evaluando las respuestas...")
        
        client = self.clients[self.judge_model["provider"]]
        
        # Construir prompt para el juez
        responses_text = "\n\n".join([
            f"**{name}:**\n{response}" 
            for name, response in responses.items()
        ])
        
        judge_prompt = f"""Eres un juez experto que evalúa respuestas de diferentes modelos de IA.

**Pregunta original:** {question}

**Respuestas de los modelos participantes:**
{responses_text}

**Tu tarea:**
1. Analiza cada respuesta individualmente
2. Identifica fortalezas y debilidades de cada una
3. Señala objeciones, errores, imprecisiones o puntos faltantes
4. Sugiere mejoras o aspectos que deberían considerarse
5. Indica qué modelo(s) dio la mejor respuesta y por qué

Proporciona una evaluación detallada y constructiva. Sé crítico pero justo."""

        messages = [
            {"role": "system", "content": "Eres un juez experto y justo que evalúa respuestas de IA con criterios rigurosos pero constructivos."},
            {"role": "user", "content": judge_prompt}
        ]
        
        evaluation = call_model(client, self.judge_model["model"], messages, temperature=0.5)
        self._log(f"Evaluación completada ({len(evaluation)} caracteres)")
        
        return evaluation
    
    def conduct_debate_round(self, question: str, responses: Dict[str, str], 
                             objections: str) -> Dict[str, str]:
        """Conduce una ronda de debate donde los modelos responden a las objeciones."""
        self._log("Iniciando ronda de debate...")
        new_responses = {}
        
        for model_config in self.participant_models:
            client = self.clients[model_config["provider"]]
            model_name = model_config["name"]
            
            self._log(f"Solicitando contra-respuesta a {model_name}...")
            
            # Mostrar respuestas de otros modelos
            other_responses = "\n\n".join([
                f"**{name}:** {resp}" 
                for name, resp in responses.items() 
                if name != model_name
            ])
            
            debate_prompt = f"""Eres un modelo de IA participando en un debate estructurado.

**Pregunta original:** {question}

**Tu respuesta anterior:**
{responses[model_name]}

**Respuestas de otros modelos:**
{other_responses}

**Evaluación y objeciones del juez:**
{objections}

**Tu tarea:**
1. Considera las objeciones del juez sobre tu respuesta
2. Revisa tu posición basándote en puntos válidos de otros modelos
3. Defiende tu postura si consideras que las objeciones son incorrectas
4. Proporciona una respuesta mejorada y refinada
5. Indica si has cambiado de opinión o mantienes tu posición y por qué

Proporciona tu nueva respuesta razonada."""

            messages = [
                {"role": "system", "content": "Eres un asistente que participa en debates de manera constructiva, estás dispuesto a reconsiderar tu posición ante argumentos válidos."},
                {"role": "user", "content": debate_prompt}
            ]
            
            new_response = call_model(client, model_config["model"], messages, temperature=0.6)
            new_responses[model_name] = new_response
            self._log(f"Contra-respuesta recibida de {model_name}")
        
        return new_responses
    
    def get_final_consensus(self, question: str, debate_history: List[Dict], 
                            all_objections: List[str]) -> str:
        """El juez emite el consenso final basándose en todo el debate."""
        self._log("El juez está emitiendo el consenso final...")
        
        client = self.clients[self.judge_model["provider"]]
        
        # Construir historial de debate
        debate_text = ""
        for i, round_responses in enumerate(debate_history, 1):
            debate_text += f"\n### Ronda {i}:\n"
            for name, response in round_responses.items():
                debate_text += f"\n**{name}:** {response}\n"
        
        all_objections_text = "\n\n".join([
            f"**Evaluación Ronda {i+1}:**\n{obj}" 
            for i, obj in enumerate(all_objections)
        ])
        
        consensus_prompt = f"""Eres el juez final de un debate entre modelos de IA.

**Pregunta original:** {question}

**Historial del debate:**
{debate_text}

**Todas las evaluaciones previas:**
{all_objections_text}

**Tu tarea final:**
1. Sintetiza los puntos de acuerdo entre todos los modelos
2. Resume las conclusiones más sólidas y bien fundamentadas
3. Redacta una respuesta de consenso que incorpore los mejores elementos
4. Indica si hubo puntos de desacuerdo irreconciliables
5. Proporciona la mejor respuesta posible a la pregunta original

Emite tu VEREDICTO FINAL DE CONSENSO de manera clara y estructurada."""

        messages = [
            {"role": "system", "content": "Eres un juez sabio que sintetiza debates para llegar a las mejores conclusiones posibles."},
            {"role": "user", "content": consensus_prompt}
        ]
        
        consensus = call_model(client, self.judge_model["model"], messages, temperature=0.4)
        self._log(f"Consenso final emitido ({len(consensus)} caracteres)")
        
        return consensus
    
    def run_judgement(self, question: str, save_report: bool = True) -> Dict:
        """
        Ejecuta el proceso completo de juicio multi-modelo.
        
        Args:
            question: La pregunta o petición a procesar
            save_report: Si guardar el reporte en archivo markdown
            
        Returns:
            Diccionario con todo el proceso y resultado final
        """
        self._log(f"=== INICIANDO JUICIO MULTI-MODELO ===")
        self._log(f"Pregunta: {question[:100]}...")
        
        # Fase 1: Respuestas iniciales
        initial_responses = self.get_initial_responses(question)
        
        # Fase 2: Primera evaluación del juez
        first_objections = self.get_judge_evaluation(question, initial_responses)
        
        # Fase 3: Rondas de debate
        debate_history = []
        all_objections = [first_objections]
        current_responses = initial_responses
        
        for round_num in range(self.max_debate_rounds):
            self._log(f"--- Ronda de debate {round_num + 1}/{self.max_debate_rounds} ---")
            
            # Nuevas respuestas considerando objeciones
            new_responses = self.conduct_debate_round(
                question, current_responses, all_objections[-1]
            )
            debate_history.append(new_responses)
            
            # Nueva evaluación del juez
            new_objections = self.get_judge_evaluation(question, new_responses)
            all_objections.append(new_objections)
            
            current_responses = new_responses
            
            # Verificar si el juez indica consenso (opcional, por ahora seguimos todas las rondas)
        
        # Fase 4: Consenso final
        final_consensus = self.get_final_consensus(question, debate_history, all_objections)
        
        # Generar reporte
        report = self._generate_markdown_report(
            question, initial_responses, first_objections, 
            debate_history, final_consensus
        )
        
        # Guardar reporte si se solicita
        if save_report:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"judgement_report_{timestamp}.md"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(report)
            self._log(f"Reporte guardado en: {filename}")
        
        self._log("=== JUICIO MULTI-MODELO COMPLETADO ===")
        
        return {
            "question": question,
            "initial_responses": initial_responses,
            "first_objections": first_objections,
            "debate_history": debate_history,
            "all_objections": all_objections,
            "final_consensus": final_consensus,
            "report_markdown": report
        }


# ============================================================================
# FUNCIÓN PRINCIPAL
# ============================================================================

def agents_judgement(
    question: str = "What is 2 + 2?",
    participant_models: List[Dict] = None,
    judge_model: Dict = None,
    max_debate_rounds: int = 2
) -> Dict:
    """
    Función principal para ejecutar el sistema de juicio multi-modelo.
    
    Args:
        question: La pregunta o petición a procesar
        participant_models: Lista de modelos participantes (opcional)
        judge_model: Configuración del modelo juez (opcional)
        max_debate_rounds: Número máximo de rondas de debate
        
    Returns:
        Diccionario con todo el proceso y resultado
    """
    judge_system = MultiModelJudge(
        participant_models=participant_models,
        judge_model=judge_model,
        max_debate_rounds=max_debate_rounds
    )
    
    return judge_system.run_judgement(question)


# ============================================================================
# FUNCIONES PARA ARGUMENTOS DE LÍNEA DE COMANDOS
# ============================================================================

def parse_model_string(model_str: str) -> Dict:
    """
    Convierte un string de modelo en diccionario de configuración.
    Formato: 'provider:model:name' o 'provider:model'
    """
    parts = model_str.split(":")
    if len(parts) < 2:
        raise ValueError(f"Formato de modelo inválido: {model_str}. Use 'provider:model' o 'provider:model:name'")
    
    provider = parts[0].lower()
    model = parts[1]
    name = parts[2] if len(parts) > 2 else f"{model} ({provider})"
    
    if provider not in PROVIDERS:
        raise ValueError(f"Proveedor no soportado: {provider}. Proveedores disponibles: {list(PROVIDERS.keys())}")
    
    return {"provider": provider, "model": model, "name": name}


def parse_arguments():
    """Parsea los argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Sistema de Juicio Multi-Modelo: Múltiples IAs debaten hasta llegar a consenso.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python agents_judegement.py -q "¿Qué es la computación cuántica?"
  python agents_judegement.py -q "¿Es ética la IA?" -m "ollama:llama3.2:3b:Llama,ollama:gemma3:4b:Gemma"
  python agents_judegement.py -q "¿El universo es infinito?" -j "openrouter:claude-3:Claude3" -r 3
  python agents_judegement.py -l
        """
    )
    
    parser.add_argument(
        "-q", "--question",
        type=str,
        default="¿Cuáles son los principales desafíos éticos de la inteligencia artificial y cómo deberíamos abordarlos?",
        help="La pregunta o petición a procesar (default: pregunta sobre ética de IA)"
    )
    
    parser.add_argument(
        "-m", "--models",
        type=str,
        default=None,
        help="Modelos participantes en formato 'provider:model:name,provider:model:name' (default: modelos Ollama)"
    )
    
    parser.add_argument(
        "-j", "--judge",
        type=str,
        default=None,
        help="Modelo juez en formato 'provider:model:name' (default: gemma4:e4b de Ollama)"
    )
    
    parser.add_argument(
        "-r", "--rounds",
        type=int,
        default=2,
        help="Número de rondas de debate (default: 2)"
    )
    
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="No guardar el reporte en archivo markdown"
    )
    
    parser.add_argument(
        "-l", "--list-providers",
        action="store_true",
        help="Lista los proveedores disponibles y sale"
    )
    
    return parser.parse_args()


def list_providers():
    """Muestra información de los proveedores disponibles."""
    print("\n" + "="*60)
    print("PROVEEDORES DISPONIBLES")
    print("="*60)
    
    for provider, config in PROVIDERS.items():
        print(f"\n📦 {provider.upper()}")
        print(f"   Base URL: {config['base_url']}")
        print(f"   API Key: {'✓ Configurada' if config['api_key'] else '✗ No configurada'}")
    
    print("\n" + "-"*60)
    print("\n📝 FORMATO PARA ESPECIFICAR MODELOS:")
    print("   provider:model:name")
    print("   Ejemplo: ollama:llama3.2:3b:MiLlama")
    print("\n   O sin nombre personalizado:")
    print("   provider:model")
    print("   Ejemplo: ollama:gemma3:4b")
    print("\n" + "="*60 + "\n")


# ============================================================================
# EJEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    args = parse_arguments()
    
    # Listar proveedores y salir si se solicita
    if args.list_providers:
        list_providers()
        exit(0)
    
    # Parsear modelos participantes si se especificaron
    participant_models = None
    if args.models:
        model_strings = args.models.split(",")
        participant_models = [parse_model_string(m.strip()) for m in model_strings]
    
    # Parsear modelo juez si se especificó
    judge_model = None
    if args.judge:
        judge_model = parse_model_string(args.judge)
    
    # Mostrar configuración
    print("\n" + "="*60)
    print("🏛️  SISTEMA DE JUICIO MULTI-MODELO")
    print("="*60)
    print(f"\nPregunta: {args.question}")
    print(f"Rondas de debate: {args.rounds}")
    print(f"Guardar reporte: {'No' if args.no_save else 'Sí'}")
    
    if participant_models:
        print(f"\nModelos participantes:")
        for m in participant_models:
            print(f"  • {m['name']} ({m['provider']}: {m['model']})")
    else:
        print(f"\nModelos participantes: (por defecto)")
        for m in DEFAULT_PARTICIPANT_MODELS:
            print(f"  • {m['name']} ({m['provider']}: {m['model']})")
    
    if judge_model:
        print(f"\nJuez: {judge_model['name']} ({judge_model['provider']}: {judge_model['model']})")
    else:
        print(f"\nJuez: {DEFAULT_JUDGE_MODEL['name']} (por defecto)")
    
    print("\n" + "-"*60 + "\n")
    
    # Ejecutar el juicio
    result = agents_judgement(
        question=args.question,
        participant_models=participant_models,
        judge_model=judge_model,
        max_debate_rounds=args.rounds
    )
    
    # Mostrar resultado final
    print("\n" + "="*80)
    print("CONSENSO FINAL:")
    print("="*80)
    print(result["final_consensus"])
    
    if not args.no_save:
        print("\n📄 Reporte guardado en archivo markdown.")
