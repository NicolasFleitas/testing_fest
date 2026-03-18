import pytest
import selectors
from unittest.mock import MagicMock
from server import ChatServer

# 1. Preparación (Fixtures)
@pytest.fixture
def servidor():
    """ Fixture para crear un servidor con un socket mock """
    servidor = ChatServer()
    servidor.sel = MagicMock()
    return servidor

# 2. Gestión de Conexiones
def test_aceptar_nuevo_cliente(servidor):
    # 1. Preparacion (Arrange)
    socket_puerta_servidor = MagicMock()
    nuevo_socket_cliente = MagicMock()
    direccion_nuevo_cliente = ('127.0.0.1', 55555)
    # Simular que el socket de la puerta acepta una nueva conexion
    socket_puerta_servidor.accept.return_value = (nuevo_socket_cliente, direccion_nuevo_cliente)

    # 2. Ejecucion (Act)
    servidor.aceptar_cliente(socket_puerta_servidor)

    # 3. Verificacion (Assert)
    assert nuevo_socket_cliente in servidor.client_sockets, "El nuevo socket debe agregarse a la lista de clientes"    
    nuevo_socket_cliente.send.assert_called_once_with("Bienvenido al chat !".encode('utf-8'))
    nuevo_socket_cliente.setblocking.assert_called_once_with(False)    
    servidor.sel.register.assert_called_once_with(nuevo_socket_cliente, selectors.EVENT_READ, data=direccion_nuevo_cliente)

# 3. Comunicación (Broadcast)
def test_broadcast_exitoso(servidor):
    # 1. Preparacion: (Arrange)
    mock_socket_remitente = MagicMock()
    mock_socket_receptor_1 = MagicMock()
    mock_socket_receptor_2 = MagicMock()

    servidor.client_sockets = [mock_socket_remitente, mock_socket_receptor_1, mock_socket_receptor_2]

    mensaje = b"Hola a todos"

    # 2. Ejecucion (Act)
    servidor.broadcast(mock_socket_remitente, mensaje)

    # 3. Verificacion (Assert): 
    # Validamos que el servidor ejecutó el método "sendall()" (enviar datos) 
    # en los sockets de los receptores, pero NO en el socket del remitente.
    mock_socket_remitente.sendall.assert_not_called() 
    mock_socket_receptor_1.sendall.assert_called_once_with(mensaje)
    mock_socket_receptor_2.sendall.assert_called_once_with(mensaje)

def test_broadcast_manejo_error_cliente_caido(servidor):
    # Arrange
    remitente = MagicMock()
    receptor_caido = MagicMock()
    servidor.client_sockets = [remitente, receptor_caido]

    # Simulamos que al intentar enviarle un mensaje al receptor caido, lanza una excepcion
    receptor_caido.sendall.side_effect = Exception("Conexion rota")

    # Act
    servidor.broadcast(remitente, b"Mensaje de prueba")

    # Assert
    assert receptor_caido not in servidor.client_sockets, "El servidor debe eliminar al cliente"
    receptor_caido.close.assert_called_once()