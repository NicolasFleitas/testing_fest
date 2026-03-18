import threading
import pytest
import time
from server import ChatServer
from client import ChatClient

# Configuración de red para los tests
TEST_HOST = '127.0.0.1'
TEST_PORT = 12347 

# Tiempos de espera para sincronización de hilos (evita WinError 10038)
# Estos sleeps permiten que el hilo del servidor termine de procesar eventos 
# antes de que el test cierre los recursos.
ESPERA_INICIO_SERVIDOR = 0.5
ESPERA_BROADCAST = 0.2
ESPERA_LIMPIEZA_CLIENTES = 0.2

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

def test_multiples_conexiones_y_broadcast(servidor_integracion):
    # --- 1. Preparacion (Arrange) ---
    # Creamos una lista de 10 clientes (suficiente para probar concurrencia)
    clientes = [ChatClient(host=TEST_HOST, port=TEST_PORT) for _ in range(10)]

    for c in clientes:
        assert c.conectar() is True
        # Consumir el mensaje de Bienvenida inicial del buffer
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
    # Desconectamos a todos los clientes reales
    for c in clientes:
        c.desconectar()
    
    # Esperamos a que el servidor procese las desconexiones antes de apagarlo
    time.sleep(ESPERA_LIMPIEZA_CLIENTES) 

# --- PRUEBA DE INTEGRACION: Tolerancia a Fallos y Caidas abruptas ---
def test_desconexion_inesperada_y_estabilidad(servidor_integracion):
    # Arrange
    clienteA = ChatClient(host=TEST_HOST, port=TEST_PORT)
    clienteB = ChatClient(host=TEST_HOST, port=TEST_PORT)

    clienteA.conectar()
    clienteB.conectar()
    
    # Limpiamos los buffers de bienvenida para que no interfieran
    clienteA.client_socket.recv(1024)
    clienteB.client_socket.recv(1024)

    # Act. - Simulamos una caida brusca (cerramos el socket sin avisar)
    clienteA.client_socket.close()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES) # Damos tiempo al servidor para que el select() detecte el error

    # El cliente B sigue vivo y envia un mensaje despues del incidente
    clienteB.enviar_mensaje("Hay alguien ahi?")
    time.sleep(ESPERA_BROADCAST)

    # Assert. El servidor no debe haber colapsado
    assert servidor_integracion.running is True, "El servidor se bloqueo tras la desconexion"

    # El servidor debe haber eliminado el cliente A de su lista (solo queda el B)
    assert len(servidor_integracion.client_sockets) == 1, "El servidor no limpio la conexion caida"

    # Limpieza
    clienteB.desconectar()
