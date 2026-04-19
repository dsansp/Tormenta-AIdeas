# Tormenta AIdeas

Aplicación web para interactuar con modelos de IA a través de Ollama.

## Descripción

Tormenta AIdeas es una aplicación web construida con Flask que proporciona una interfaz de chat para interactuar con modelos de lenguaje ejecutados localmente a través de Ollama. La aplicación permite enviar mensajes y recibir respuestas del modelo configurado.

## Requisitos Previos

- Python 3.8+
- [Ollama](https://ollama.ai/) instalado y ejecutándose en `localhost:11434`
- Modelos:
    - `gemma4:e4b` descargado en Ollama (o modificar en el código) * Modelo local

## Instalación

1. Clona el repositorio:
   ```bash
   git clone <url-del-repositorio>
   cd "Tormenta AIdeas"
   ```

2. Crea un entorno virtual (opcional pero recomendado):
   ```bash
   python -m venv venv

   ```

3. Activa el entorno virtual:
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

4. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

5. Asegúrate de que Ollama está ejecutándose:
   ```bash
   ollama serve
   ```

6. Descarga el modelo necesario (si no lo tienes):
   ```bash
   ollama pull gemma4:e4b
   ollama run phi3:mini  

   ```

## Uso

### Ejecutar la aplicación web

```bash
python app.py
```

La aplicación estará disponible en: `http://localhost:5000`

### Ejecutar prueba de conexión

```bash
python agents_judegement.py
```

Este script realiza una prueba simple de conexión con el modelo para verificar que todo funciona correctamente.

## Estructura del Proyecto

```
Tormenta AIdeas/
├── app.py                 # Servidor Flask principal
├── agents_judegement.py   # Script de prueba de conexión
├── requirements.txt       # Dependencias Python
├── readme.MD              # Este archivo
├── templates/
│   └── index.html         # Plantilla HTML de la interfaz
└── static/
    ├── app.js             # JavaScript del frontend
    └── styles.css         # Estilos CSS
```

## API Endpoints

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/` | GET | Página principal de la aplicación |
| `/api/chat` | POST | Envía un mensaje al modelo y recibe la respuesta |

### Ejemplo de uso de la API

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"content": "¿Cuál es la capital de España?"}'
```

## Configuración

El modelo de IA se puede cambiar modificando la variable `MODEL` en `app.py` y `agents_judegement.py`:

```python
MODEL = "gemma4:e4b"  # Cambiar por otro modelo de Ollama
```

## Dependencias

- `flask>=2.0.0` - Framework web
- `openai` - Cliente OpenAI (compatible con Ollama)
- `requests` - Peticiones HTTP
- `python-dotenv` - Gestión de variables de entorno
- `gradio` - Interfaz de usuario (disponible si se necesita)
- `pypdf` - Procesamiento de PDFs
- `openai-agents` - Agentes de OpenAI

## Licencia

Este proyecto es de uso libre para fines educativos y de desarrollo.