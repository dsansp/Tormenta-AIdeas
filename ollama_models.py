"""
Modelos Ollama Instalados
========================
Listado de modelos disponibles localmente para reutilizar en el proyecto.

Uso:
    from ollama_models import omodels
    
    # Usar un modelo específico
    modelo = omodels.glm5
    
    # Usar como juez
    judge_model = omodels.gemma4
    
    # Iterar todos los modelos
    for modelo in omodels.ALL:
        print(modelo["name"])
"""


class omodels:
    """Modelos Ollama instalados y disponibles."""
    
    # Modelos instalados
    glm5 = {"provider": "ollama", "model": "glm-5:cloud", "name": "GLM-5 Cloud (Ollama)"}
    gemma4 = {"provider": "ollama", "model": "gemma4:e4b", "name": "Gemma4 E4B (Ollama)"}
    llama3 = {"provider": "ollama", "model": "llama3.1:8b", "name": "Llama3 8B (Ollama)"}
    phi3mini = {"provider": "ollama", "model": "phi3:mini", "name": "Phi3 mini 14B (Ollama)"}
    gpt_oss = {"provider": "ollama", "model": "gpt-oss:120b-cloud", "name": "GPT-OSS 120 cloud (Ollama)"}
    deepseek = {"provider": "ollama", "model": "deepseek-v3.1:671b-cloud", "name": "DeepSeek cloud(Ollama)"}   
    qwen3_coder = {"provider": "ollama", "model": "qwen3-coder:480b-cloud ", "name": "Qwen3 Coder cloud (Ollama)"} 
    devstral = {"provider": "ollama", "model": "devstral-2:123b-cloud", "name": "DevStral cloud (Ollama)"}
    cogito = {"provider": "ollama", "model": "cogito-2.1:671b-cloud", "name": "Cogito cloud (Ollama)"}
    
    # Lista de todos los modelos disponibles
    ALL = [glm5, gemma4, llama3, phi3mini, gpt_oss, deepseek, qwen3_coder, devstral, cogito]