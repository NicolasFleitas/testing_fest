from unittest.mock import patch, MagicMock
import pytest
from client import ChatClient

# 1. Preparacion (Fixtures)
@pytest.fixture
def cliente():
    """ Crea una instancia base del cliente para cada test """
    return ChatClient()

# 2. Ciclo de Vida Básico (Happy Paths)
def test_inicializacion(cliente):
    assert cliente.host == '127.0.0.1'
    assert cliente.port == 12345
    assert cliente.conectado is False

def test_conectar_exitoso(cliente):
    # Mockeamos socket.socket para que no intente abrir una conexion real
    with patch('socket.socket') as mock_socket: 
        # El metodo conectar devuelve True si todo sale bien
        resultado = cliente.conectar(max_intentos=1)
        assert resultado is True
        assert cliente.conectado is True
        mock_socket.return_value.connect.assert_called()

def test_desconectar(cliente):
    cliente.client_socket = MagicMock()
    cliente.conectado = True
    
    cliente.desconectar()
    
    assert cliente.conectado is False
    cliente.client_socket.close.assert_called_once()

# 3. El Mundo Real: Errores de Conexión
def test_conectar_fallo_reintentos(cliente):
    # Simulamos que socket.connect siempre lanza error
    with patch('socket.socket') as mock_socket:
        mock_socket.return_value.connect.side_effect = ConnectionRefusedError
    
        # Reducimos los tiempos para que el test no tarde
        resultado = cliente.conectar(max_intentos=2, tiempo_espera=0.1)

        assert resultado is False
        assert cliente.conectado is False

        # Verificamos que lo intento 2 veces antes de rendirse
        assert mock_socket.return_value.connect.call_count == 2

# 4. Responsabilidad: Enviar Mensajes (enviar_mensaje)
def test_evitar_mensaje_vacio():
    # Preparacion (Setup)
    cliente = ChatClient()
    cliente.conectado = True
    cliente.client_socket = MagicMock() 

    # Ejecucion (Accion): Intentamos enviar mensaje vacio y uno con solo espacios
    resultado_vacio = cliente.enviar_mensaje("")
    resultado_espacios = cliente.enviar_mensaje("     ")

    # Verificacion (Assert)
    assert resultado_vacio is False, "El cliente no deberia enviar mensajes vacios"
    assert resultado_espacios is False, "El cliente no deberia enviar mensajes de solo espacios"

    # Asegurarnos de que el metodo 'sendall' del socket NUNCA fue llamado
    cliente.client_socket.sendall.assert_not_called()

def test_enviar_mensaje_no_conectado(cliente):    
    cliente.conectado = False
    assert cliente.enviar_mensaje("Hola") is False

def test_enviar_mensaje_error_red(cliente):
    cliente.conectado = True
    cliente.client_socket = MagicMock()

    # Simulamos que al enviar, el servidor "explota" (BrokenPipeError)
    cliente.client_socket.sendall.side_effect = BrokenPipeError

    resultado = cliente.enviar_mensaje("Hola")

    assert resultado is False
    assert cliente.conectado is False # Deberia marcarse como desconectado

# 5. Responsabilidad: Recibir Mensajes (recibir_mensajes)
def test_recibir_mensajes_desconexion_servidor(cliente):
    cliente.conectado = True
    cliente.client_socket = MagicMock()
    
    # Simulamos que el servidor envia un mensaje y luego corta (vacio)
    cliente.client_socket.recv.side_effect = [b"Hola del server", b""]

    # Ejecutamos el bucle. Deberia cortarse solo al recibir el b""
    cliente.recibir_mensajes()

    assert cliente.conectado is False
    assert cliente.client_socket.recv.call_count == 2

def test_recibir_mensajes_error_inesperado(cliente):
    cliente.conectado = True
    cliente.client_socket = MagicMock()
    # Simulamos un error de red brusco (ej: el servidor se reinicio)
    cliente.client_socket.recv.side_effect = ConnectionResetError

    cliente.recibir_mensajes()

    assert cliente.conectado == False

def test_recibir_mensajes_datos_corruptos(cliente):
    cliente.conectado = True
    cliente.client_socket = MagicMock()
    # Enviamos bytes que NO son UTF-8 valido
    cliente.client_socket.recv.side_effect = [b"\xff\xff", b""]

    try:
        cliente.recibir_mensajes()
    except UnicodeDecodeError:
        pytest.fail("El cliente no deberia crashear con datos corruptos, deberia manejarlos")

def test_recibir_mensajes_error_os_generico(cliente):
    cliente.conectado = True
    cliente.client_socket = MagicMock()
    # Forzamos un error de sistema operativo (ej: socket cerrado por fuera)
    cliente.client_socket.recv.side_effect = OSError("Error critico del sistema")

    cliente.recibir_mensajes()

    assert cliente.conectado is False
