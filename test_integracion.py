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

def test_desconexion_inesperada_y_estabilidad(servidor_integracion):
    # Arrange
    clienteA = ChatClient(host=TEST_HOST, port=TEST_PORT)
    clienteB = ChatClient(host=TEST_HOST, port=TEST_PORT)

    clienteA.conectar()
    clienteB.conectar()
    
    clienteA.client_socket.recv(1024)
    clienteB.client_socket.recv(1024)

    # Act
    clienteA.client_socket.close()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES) 

    clienteB.enviar_mensaje("Hay alguien ahi?")
    time.sleep(ESPERA_BROADCAST)

    # Assert
    assert servidor_integracion.running is True, "El servidor se bloqueo tras la desconexion"
    assert len(servidor_integracion.client_sockets) == 1, "El servidor no limpio la conexion caida"

    # Limpieza
    clienteB.desconectar()

def test_envio_concurrente_y_orden(servidor_integracion):
    """
    PRUEBA DE ESTRÉS Y ORDEN:
    Verifica que múltiples clientes enviando mensajes al mismo tiempo no causen 
    pérdida de datos y que los mensajes de cada cliente lleguen en el orden correcto (FIFO).
    """
    # --- 1. Preparación (Arrange) ---
    num_clientes = 3
    mensajes_por_cliente = 5
    clientes = [ChatClient(host=TEST_HOST, port=TEST_PORT) for _ in range(num_clientes)]

    for i, c in enumerate(clientes):
        c.conectar()
        c.client_socket.recv(1024) # Limpiar bienvenida

    def enviar_secuencia(cliente, id_cliente):
        for i in range(mensajes_por_cliente):
            # Formato: "ID:<id> MSG:<n>" para facilitar el filtrado
            cliente.enviar_mensaje(f"ID:{id_cliente} MSG:{i}")
            time.sleep(0.01) # Pausa pequeña para no saturar el buffer local

    # --- 2. Ejecución (Act) ---
    # Lanzamos los hilos de envío concurrente de forma paralela
    hilos = []
    for idx, c in enumerate(clientes):
        h = threading.Thread(target=enviar_secuencia, args=(c, idx))
        hilos.append(h)
        h.start()

    # Esperamos a que TODOS los hilos de envío terminen antes de verificar nada
    for h in hilos:
        h.join()

    # Tiempo de gracia para que el servidor termine de procesar todos los mensajes por red
    time.sleep(1.0)

    # --- 3. Verificación (Assert) ---
    def obtener_mensajes_de_socket(socket_cliente):
        """ Extrae de forma no bloqueante todo lo que haya en el buffer del socket """
        socket_cliente.setblocking(False)
        buffer_acumulado = ""
        while True:
            try:
                data = socket_cliente.recv(4096)
                if not data: break
                buffer_acumulado += data.decode('utf-8')
            except (BlockingIOError, OSError):
                break
        return buffer_acumulado

    print("\n--- INICIO DE VERIFICACIÓN DE DATOS CONCURRENTES ---")
    
    for i, c in enumerate(clientes):
        print(f"\n[ANALIZANDO CLIENTE {i}]")
        contenido_recibido = obtener_mensajes_de_socket(c.client_socket)
        
        # 1. VERIFICACIÓN DE CANTIDAD: Cada cliente debe recibir mensajes de los OTROS 2 clientes
        total_esperado = (num_clientes - 1) * mensajes_por_cliente
        conteo_mensajes = contenido_recibido.count("MSG:")
        print(f" > Recibió {conteo_mensajes}/{total_esperado} mensajes totales esperados.")
        
        assert conteo_mensajes == total_esperado, f"Error: Cliente {i} perdió o duplicó mensajes"

        # 2. VERIFICACIÓN DE ORDEN FIFO: Comprobamos que los mensajes de cada autor lleguen en orden
        for j in range(num_clientes):
            if i == j: continue # Un cliente no se recibe a sí mismo
            
            print(f" > Comprobando orden de mensajes enviados por Cliente {j}...")
            ultimo_encontrado_pos = -1 # Rastreamos la posición del último mensaje verificado
            
            for m_idx in range(mensajes_por_cliente):
                token_busqueda = f"ID:{j} MSG:{m_idx}"
                pos = contenido_recibido.find(token_busqueda)
                
                # 'pos != -1' significa que el mensaje FUE ENCONTRADO en el texto recibido
                assert pos != -1, f"¡ERROR! Cliente {i} NO recibió el mensaje '{token_busqueda}'"
                
                # 'pos > ultimo_encontrado_pos' asegura que el mensaje 1 llegó DESPUÉS que el mensaje 0
                assert pos > ultimo_encontrado_pos, f"¡ERROR! Mensaje {token_busqueda} llegó fuera de orden"
                
                ultimo_encontrado_pos = pos
                print(f"   [OK] {token_busqueda} encontrado en posición {pos}")

    print("\n--- TODO CORRECTO: INTEGRIDAD Y ORDEN VERIFICADOS ---")

    # --- 4. Limpieza (Cleanup) ---
    for c in clientes:
        c.desconectar()
    time.sleep(ESPERA_LIMPIEZA_CLIENTES)
