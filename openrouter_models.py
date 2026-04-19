"""
Modelos OpenRouter Instalados
========================
Listado de modelos disponibles localmente para reutilizar en el proyecto.

Uso:
    from openrouter_models import rmodels
    
    # Usar un modelo específico
    modelo = rmodels.glm5
    
    # Usar como juez
    judge_model = rmodels.gemma4
    
    # Iterar todos los modelos
    for modelo in rmodels.ALL:
        print(modelo["name"])
"""


class rmodels:
    """Modelos OpenRouter instalados y disponibles."""
    
    # Modelos instalados
    elephant_alpha = {"provider": "openrouter", "model": "openrouter/elephant-alpha", "name": "Elephant-alpha (OpenRouter)"}
    gemma431 = {"provider": "openrouter", "model": "google/gemma-4-31b-it:free", "name": "Gemma4 31B (OpenRouter)"}
    gptoss = {"provider": "openrouter", "model": "openai/gpt-oss-120b:free", "name": "GPT-OSS 4B (OpenRouter)"}
    minimax5= {"provider": "openrouter", "model": "minimax/minimax-m2.5:free", "name": "Minimax5 (OpenRouter)"}
    venice = {"provider": "openrouter", "model": "cognitivecomputations/dolphin-mistral-24b-venice-edition:free", "name": "Venice dolphin uncensored (OpenRouter)"}
    openrouterfree = {"provider": "openrouter", "model": "openrouter/free", "name": "OpenRouter Free (OpenRouter)"}
    mythomax = {"provider": "openrouter", "model": "gryphe/mythomax-l2-13b:free", "name": "Mythomax 13b uncensored (OpenRouter)"}
    
    # Lista de todos los modelos disponibles
    ALL = [elephant_alpha, gemma431, gptoss, minimax5, venice, openrouterfree, mythomax]