# Proyecto: Chat Client-Server con Pruebas de Software (Testing)

Este proyecto implementa un sistema básico de chat (Cliente-Servidor) en Python, diseñado para demostrar prácticas de **Testing** (Pruebas Unitarias e Integración) y **Análisis de Cobertura**.

## 📁 Estructura del Proyecto

*   `server.py`: Servidor de chat que gestiona múltiples conexiones mediante `selectors`.
*   `client.py`: Cliente de chat con interfaz de terminal y manejo de hilos para recepción.
*   `test_server.py`: Pruebas unitarias para el servidor (Mocks).
*   `test_client.py`: Pruebas unitarias para el cliente (Mocks y manejo de errores de red).
*   `test_integracion.py`: Pruebas de integración reales que levantan servidor y clientes en paralelo.

---

## 🚀 Requisitos e Instalación

1.  **Asegúrate de tener Python 3.10+** instalado.
2.  **Activa tu entorno virtual** (opcional pero recomendado):
    ```powershell
    .\.venv\Scripts\activate
    ```
3.  **Instala las dependencias de testing**:
    ```powershell
    pip install pytest pytest-cov coverage
    ```

---

## 📡 Ejecución de la Aplicación

Para probar el chat manualmente:

1.  **Lanzar el Servidor**:
    ```powershell
    python server.py
    ```
2.  **Lanzar uno o más Clientes** (en terminales separadas):
    ```powershell
    python client.py
    ```

---

## 🧪 Ejecución de Tests

Este proyecto utiliza `pytest` para la automatización de pruebas.

### 1. Ejecutar todos los tests
```powershell
pytest
```

### 2. Ejecutar de forma detallada (Verbose)
```powershell
pytest -v
```

### 3. Ejecutar un archivo específico
```powershell
pytest test_client.py
pytest test_server.py
pytest test_integracion.py
```

---

## 📊 Análisis de Cobertura (Coverage)

Para saber qué porcentaje de tu código está siendo probado por los tests:

### 1. Generar reporte en terminal
```powershell
pytest --cov=server --cov=client
```

### 2. Generar reporte interactivo (HTML)
```powershell
pytest --cov=server --cov=client --cov-report=html
```
Esto creará una carpeta `htmlcov/`. Abre el archivo `htmlcov/index.html` en tu navegador para ver un detalle línea por línea del código no cubierto.

---

## 🛠️ Casos de Prueba Incluidos

*   **Happy Paths**: Conexión exitosa, envío y recepción de mensajes, desconexión limpia.
*   **Casos Negativos (Errores)**: Fallo de conexión tras reintentos, envío mientras se está desconectado, manejo de mensajes vacíos.
*   **Robustez de Red**: Manejo de desconexiones inesperadas del servidor/cliente y protección contra **Datos Corruptos** (`UnicodeDecodeError`).
*   **Pruebas de Estrés**: Envío concurrente masivo de mensajes verificando el orden de llegada (FIFO).

---
*Desarrollado como parte de prácticas profesionales de Software Testing.*
