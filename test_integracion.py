import threading
import pytest
import time
from server import ChatServer
from client import ChatClient

# 1. Configuración de Red y Tiempos para los Tests
TEST_HOST = '127.0.0.1'
TEST_PORT = 12347 

# Tiempos de espera para sincronización de hilos (Ajustados para Windows)
ESPERA_INICIO_SERVIDOR = 0.5
ESPERA_BROADCAST = 0.2
ESPERA_LIMPIEZA_CLIENTES = 0.2

# 2. Fixtures
@pytest.fixture(scope='module')
def servidor_integracion():
    """ Levanta el servidor en un hilo secundario para las pruebas reales """ 
    server = ChatServer(host=TEST_HOST, port=TEST_PORT)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    time.sleep(ESPERA_INICIO_SERVIDOR) 
    yield server

    server.stop()
    thread.join(timeout=1) # Espera a que el hilo termine antes de continuar

# 3. Flujos de Integración Básica
def test_multiples_conexiones_y_broadcast(servidor_integracion):
    # --- 1. Preparacion (Arrange) ---
    clientes = [ChatClient(host=TEST_HOST, port=TEST_PORT) for _ in range(10)]

    for c in clientes:
        assert c.conectar() is True
        c.client_socket.recv(1024)

    cliente_remitente = clientes[0]
    otros_clientes = clientes[1:]

    # --- 2. Ejecucion (Act) ---
    mensaje_prueba = "Hola a todos"
    cliente_remitente.enviar_mensaje(mensaje_prueba)
    time.sleep(ESPERA_BROADCAST) 

    # --- 3. Verificacion (Assert) ---
    for c_receptor in otros_clientes:
        recv_data = c_receptor.client_socket.recv(1024).decode('utf-8')
        assert mensaje_prueba in recv_data, "Un receptor no recibio el mensaje de broadcast"

    # --- 4. Limpieza (Cleanup) ---
    for c in clientes:
        c.desconectar()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES) 

# 4. Escenarios de Robustez
def test_desconexion_inesperada_y_estabilidad(servidor_integracion):
    # Arrange
    clienteA = ChatClient(host=TEST_HOST, port=TEST_PORT)
    clienteB = ChatClient(host=TEST_HOST, port=TEST_PORT)

    clienteA.conectar()
    clienteB.conectar()
    
    clienteA.client_socket.recv(1024)
    clienteB.client_socket.recv(1024)

    # Act: Forzar cierre a nivel de red (desconexión inesperada)
    clienteA.client_socket.close()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES) 

    clienteB.enviar_mensaje("Hay alguien ahi?")
    time.sleep(ESPERA_BROADCAST)

    # Assert
    assert servidor_integracion.running is True, "El servidor se bloqueo tras la desconexion"
    assert len(servidor_integracion.client_sockets) == 1, "El servidor no limpio la conexion caida"

    # Limpieza
    clienteB.desconectar()

# 5. Pruebas de Estrés
def test_envio_concurrente_y_orden(servidor_integracion):
    """ Verifica que los mensajes de múltiples clientes lleguen en orden FIFO """
    # --- 1. Preparación (Arrange) ---
    num_clientes = 3
    mensajes_por_cliente = 5
    clientes = [ChatClient(host=TEST_HOST, port=TEST_PORT) for _ in range(num_clientes)]

    for i, c in enumerate(clientes):
        c.conectar()
        c.client_socket.recv(1024) # Limpiar bienvenida

    def enviar_secuencia(cliente, id_cliente):
        for i in range(mensajes_por_cliente):
            cliente.enviar_mensaje(f"ID:{id_cliente} MSG:{i}")
            time.sleep(0.01)

    # --- 2. Ejecución (Act) ---
    hilos = []
    for idx, c in enumerate(clientes):
        h = threading.Thread(target=enviar_secuencia, args=(c, idx))
        hilos.append(h)
        h.start()

    for h in hilos:
        h.join()

    time.sleep(1.0) # Esperar a que el servidor procese todo

    # --- 3. Verificación (Assert) ---
    def obtener_mensajes_de_socket(socket_cliente):
        socket_cliente.setblocking(False)
        buffer_acumulado = ""
        while True:
            try:
                data = socket_cliente.recv(4096)
                if not data: break
                buffer_acumulado += data.decode('utf-8')
            except:
                break
        return buffer_acumulado

    for i, c in enumerate(clientes):
        contenido_recibido = obtener_mensajes_de_socket(c.client_socket)
        total_esperado = (num_clientes - 1) * mensajes_por_cliente
        conteo_mensajes = contenido_recibido.count("MSG:")
        
        assert conteo_mensajes == total_esperado, f"Error: Cliente {i} perdió o duplicó mensajes"

        for j in range(num_clientes):
            if i == j: continue 
            ultimo_encontrado_pos = -1 
            for m_idx in range(mensajes_por_cliente):
                token_busqueda = f"ID:{j} MSG:{m_idx}"
                pos = contenido_recibido.find(token_busqueda)
                assert pos != -1, f"Error: Cliente {i} NO recibió {token_busqueda}"
                assert pos > ultimo_encontrado_pos, f"Error: Orden FIFO violado para Cliente {j}"
                ultimo_encontrado_pos = pos

    # --- 4. Limpieza (Cleanup) ---
    for c in clientes:
        c.desconectar()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES)
